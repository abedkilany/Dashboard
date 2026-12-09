"""PostgreSQL migration/security tests; authored for disposable synthetic DBs."""

from __future__ import annotations

import asyncio
import os
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID, uuid4

from alembic import command
from alembic.config import Config
from pytest import FixtureRequest
import pytest
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.engine import Connection, Engine, URL, make_url
from sqlalchemy.exc import DBAPIError

from dashboard_api.dashboard.layout import (
    DashboardLayout,
    DashboardPlacement,
    DashboardTile,
)
from dashboard_api.dashboard.postgres import PostgresDashboardOperations
from dashboard_api.dashboard.service import (
    DashboardAction,
    DashboardConflict,
    DashboardNotFound,
    DashboardService,
)
from dashboard_api.security.tenant_authorization import TenantScope
from dashboard_api.discovery.mapping import (
    CreateReservationState,
    MappingAction,
    MappingAuditEvent,
    MappingDecision,
    MappingMethod,
    MappingRevision,
    MappingState,
)
from dashboard_api.discovery.postgres_mapping import PostgresMappingRepository


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATABASE_NAME = re.compile(r"dashboard_test_[a-z0-9_]+\Z")
LOCAL_HOSTS = {None, "localhost", "127.0.0.1", "::1"}


@dataclass(frozen=True)
class TestDatabase:
    migration_url: URL
    app_url: URL


def _database_urls() -> TestDatabase:
    """Require two roles and a narrowly named, explicitly resettable test DB."""
    migration_text = os.getenv("DASHBOARD_TEST_MIGRATION_DATABASE_URL")
    app_text = os.getenv("DASHBOARD_TEST_APP_DATABASE_URL")
    if not migration_text or not app_text:
        pytest.skip("provide isolated PostgreSQL migration and app URLs")

    migration_url = make_url(migration_text)
    app_url = make_url(app_text)
    if migration_url.get_backend_name() != "postgresql" or app_url.get_backend_name() != "postgresql":
        pytest.fail("metadata tests require PostgreSQL URLs")
    if not migration_url.database or migration_url.database != app_url.database:
        pytest.fail("both role URLs must name the same dedicated test database")
    if (migration_url.host, migration_url.port) != (app_url.host, app_url.port):
        pytest.fail("both role URLs must point to the same PostgreSQL server")
    if migration_url.host not in LOCAL_HOSTS and not migration_url.host.startswith("/"):
        pytest.fail("metadata tests require a local PostgreSQL instance or Unix socket")
    if not migration_url.username or migration_url.username == app_url.username:
        pytest.fail("migration and runtime URLs must use distinct login principals")
    if not DATABASE_NAME.fullmatch(migration_url.database):
        pytest.fail("refusing to reset a database not named dashboard_test_<name>")
    if os.getenv("DASHBOARD_TEST_ALLOW_SCHEMA_RESET") != "1":
        pytest.fail("set DASHBOARD_TEST_ALLOW_SCHEMA_RESET=1 for this disposable database")
    return TestDatabase(migration_url=migration_url, app_url=app_url)


def _migration_config(database_url: URL) -> Config:
    config = Config(str(PROJECT_ROOT / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url.render_as_string(hide_password=False).replace("%", "%%"))
    return config


def _reset_owned_schema(engine: Engine) -> None:
    """Reset the app-owned metadata schema in the guarded disposable test DB."""
    with engine.begin() as connection:
        connection.execute(text("SET ROLE dashboard_migrator"))
        connection.execute(text("DROP SCHEMA IF EXISTS dashboard_metadata CASCADE"))
        connection.execute(text("DROP TABLE IF EXISTS dashboard_migrations.alembic_version"))


def _set_tenant(connection: Connection, tenant_id: UUID) -> None:
    connection.execute(
        text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
        {"tenant_id": str(tenant_id)},
    )


def _insert_synthetic_tenant(engine: Engine, tenant_id: UUID) -> None:
    with engine.begin() as connection:
        connection.execute(text("SET ROLE dashboard_migrator"))
        _set_tenant(connection, tenant_id)
        connection.execute(
            text("INSERT INTO dashboard_metadata.tenants (tenant_id) VALUES (:tenant_id)"),
            {"tenant_id": str(tenant_id)},
        )


def _insert_synthetic_event(engine: Engine, tenant_id: UUID, event_id: UUID) -> None:
    with engine.begin() as connection:
        connection.execute(text("SET ROLE dashboard_migrator"))
        _set_tenant(connection, tenant_id)
        connection.execute(
            text(
                "INSERT INTO dashboard_metadata.audit_events "
                "(event_id, tenant_id, actor_ref, action, target_ref, outcome, request_id) "
                "VALUES (:event_id, :tenant_id, 'synthetic-actor', 'synthetic-action', "
                "'synthetic-target', 'success', :request_id)"
            ),
            {"event_id": str(event_id), "tenant_id": str(tenant_id), "request_id": str(uuid4())},
        )


def _dashboard_layout(*, title_key: str = "dashboard.synthetic") -> DashboardLayout:
    return DashboardLayout(
        dashboard_id="dashboard.synthetic",
        title_key=title_key,
        schema_version=1,
        grid_columns=12,
        tiles=(
            DashboardTile(
                tile_id="tile.synthetic",
                kpi_id="kpi.synthetic",
                kpi_version=1,
                placement=DashboardPlacement(
                    column=0, row=0, column_span=12, row_span=2
                ),
            ),
        ),
    )


def _async_app_engine(database: TestDatabase):
    async_url = database.app_url.set(drivername="postgresql+psycopg")
    return create_async_engine(async_url, pool_pre_ping=True)


class _AllowDashboardAccess:
    async def is_allowed(
        self, *, scope, resource_type, resource_id, action: DashboardAction
    ) -> bool:
        return (
            isinstance(scope, TenantScope)
            and resource_type == "dashboard"
            and bool(resource_id)
            and action in {DashboardAction.READ, DashboardAction.DEFINE}
        )


@pytest.fixture
def metadata_database(
    request: FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[TestDatabase]:
    database = _database_urls()
    migration_engine = create_engine(database.migration_url)
    request.addfinalizer(migration_engine.dispose)
    _reset_owned_schema(migration_engine)
    monkeypatch.setenv(
        "DASHBOARD_DATABASE_URL",
        database.migration_url.render_as_string(hide_password=False),
    )
    config = _migration_config(database.migration_url)
    command.upgrade(config, "head")
    yield database
    command.downgrade(config, "base")
    _reset_owned_schema(migration_engine)


def test_migration_from_empty_database_creates_versioned_tenant_schema(metadata_database: TestDatabase) -> None:
    engine = create_engine(metadata_database.migration_url)
    try:
        with engine.connect() as connection:
            connection.execute(text("SET ROLE dashboard_migrator"))
            inspector = inspect(connection)
            assert "dashboard_metadata" in inspector.get_schema_names()
            assert set(inspector.get_table_names(schema="dashboard_metadata")) == {
                "tenants",
                "audit_events",
                "dashboard_heads",
                "dashboard_layout_revisions",
                "tenant_memberships",
                "auth_sessions",
                "source_configurations",
                "tenant_roles",
                "subject_role_memberships",
                "source_role_grants",
                "resource_role_grants",
                "dataset_role_grants",
                "semantic_model_heads",
                "semantic_model_revisions",
                "kpi_definitions",
                "mapping_revisions",
                "mapping_decisions",
                "mapping_create_requests",
                "source_catalog_fields",
            }
            version = connection.execute(
                text("SELECT version_num FROM dashboard_migrations.alembic_version")
            ).scalar_one()
            migration_role_posture = connection.execute(
                text(
                    "SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolbypassrls "
                    "FROM pg_catalog.pg_roles WHERE rolname = current_user"
                )
            ).one()
            migration_login_posture = connection.execute(
                text(
                    "SELECT rolsuper, rolbypassrls "
                    "FROM pg_catalog.pg_roles WHERE rolname = session_user"
                )
            ).one()
            migration_login_can_use_app_role = connection.execute(
                text("SELECT pg_has_role(session_user, 'dashboard_app', 'MEMBER')")
            ).scalar_one()
            forced_rls = connection.execute(
                text(
                    "SELECT bool_and(relrowsecurity AND relforcerowsecurity) "
                    "FROM pg_catalog.pg_class c "
                    "JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace "
                    "WHERE n.nspname = 'dashboard_metadata' AND c.relkind = 'r'"
                )
            ).scalar_one()
        assert version == "0004_opaque_sessions"
        assert forced_rls is True
        assert tuple(migration_role_posture) == (False, False, False, False, False)
        assert tuple(migration_login_posture) == (False, False)
        assert migration_login_can_use_app_role is False
    finally:
        engine.dispose()


def test_dashboard_metadata_tables_have_forced_rls_and_append_only_app_grants(
    metadata_database: TestDatabase,
) -> None:
    engine = create_engine(metadata_database.migration_url)
    try:
        with engine.connect() as connection:
            connection.execute(text("SET ROLE dashboard_migrator"))
            rls_tables = connection.execute(
                text(
                    "SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity "
                    "FROM pg_catalog.pg_class c "
                    "JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace "
                    "WHERE n.nspname = 'dashboard_metadata' AND c.relkind = 'r' "
                    "AND c.relname IN ('dashboard_heads', 'dashboard_layout_revisions')"
                )
            ).all()
            revisions_update = connection.execute(
                text(
                    "SELECT has_table_privilege('dashboard_app', "
                    "'dashboard_metadata.dashboard_layout_revisions', 'UPDATE')"
                )
            ).scalar_one()
            revisions_delete = connection.execute(
                text(
                    "SELECT has_table_privilege('dashboard_app', "
                    "'dashboard_metadata.dashboard_layout_revisions', 'DELETE')"
                )
            ).scalar_one()
            head_revision_update = connection.execute(
                text(
                    "SELECT has_column_privilege('dashboard_app', "
                    "'dashboard_metadata.dashboard_heads', 'current_revision', 'UPDATE')"
                )
            ).scalar_one()
        assert {(name, rls, forced) for name, rls, forced in rls_tables} == {
            ("dashboard_heads", True, True),
            ("dashboard_layout_revisions", True, True),
        }
        assert revisions_update is False
        assert revisions_delete is False
        assert head_revision_update is True
    finally:
        engine.dispose()


def test_r20_session_and_runtime_metadata_privileges_are_forced_and_narrow(
    metadata_database: TestDatabase,
) -> None:
    engine = create_engine(metadata_database.migration_url)
    try:
        with engine.connect() as connection:
            connection.execute(text("SET ROLE dashboard_migrator"))
            rls = connection.execute(text(
                "SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity "
                "FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace "
                "WHERE n.nspname='dashboard_metadata' AND c.relname IN "
                "('auth_sessions','source_configurations','source_catalog_fields','mapping_revisions',"
                "'mapping_decisions','resource_role_grants','dataset_role_grants','semantic_model_revisions',"
                "'kpi_definitions')"
            )).all()
            session_insert = connection.execute(text(
                "SELECT has_table_privilege('dashboard_app', 'dashboard_metadata.auth_sessions', 'INSERT')"
            )).scalar_one()
            session_select = connection.execute(text(
                "SELECT has_table_privilege('dashboard_app', 'dashboard_metadata.auth_sessions', 'SELECT')"
            )).scalar_one()
            session_revoke = connection.execute(text(
                "SELECT has_column_privilege('dashboard_app', 'dashboard_metadata.auth_sessions', 'revoked_at', 'UPDATE')"
            )).scalar_one()
            bootstrap_posture = connection.execute(text(
                "SELECT rolsuper, rolcreatedb, rolcreaterole, rolbypassrls "
                "FROM pg_catalog.pg_roles WHERE rolname='dashboard_bootstrap'"
            )).one()
        assert len(rls) == 9
        assert all(enabled and forced for _, enabled, forced in rls)
        assert session_insert is False
        assert session_select is True
        assert session_revoke is True
        assert tuple(bootstrap_posture) == (False, False, False, False)
    finally:
        engine.dispose()


def test_downgrade_removes_only_the_owned_metadata_schema(metadata_database: TestDatabase) -> None:
    config = _migration_config(metadata_database.migration_url)
    migration_engine = create_engine(metadata_database.migration_url)
    try:
        tenant_id = uuid4()
        _insert_synthetic_tenant(migration_engine, tenant_id)
        command.downgrade(config, "base")
        with migration_engine.connect() as connection:
            connection.execute(text("SET ROLE dashboard_migrator"))
            schemas = inspect(connection).get_schema_names()
            version_count = connection.execute(
                text("SELECT count(*) FROM dashboard_migrations.alembic_version")
            ).scalar_one()
        assert "dashboard_metadata" not in schemas
        assert version_count == 0
    finally:
        migration_engine.dispose()


def test_runtime_login_cannot_run_migrations(
    metadata_database: TestDatabase,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app_url = metadata_database.app_url.render_as_string(hide_password=False)
    with monkeypatch.context() as migration_environment:
        migration_environment.setenv("DASHBOARD_DATABASE_URL", app_url)
        with pytest.raises(RuntimeError, match="runtime app login"):
            command.upgrade(_migration_config(metadata_database.app_url), "head")


def test_runtime_role_sees_only_current_tenant_and_fails_closed_without_context(
    metadata_database: TestDatabase,
) -> None:
    migration_engine = create_engine(metadata_database.migration_url)
    app_engine = create_engine(metadata_database.app_url)
    try:
        tenant_a, tenant_b = uuid4(), uuid4()
        event_a, event_b = uuid4(), uuid4()
        for tenant_id, event_id in ((tenant_a, event_a), (tenant_b, event_b)):
            _insert_synthetic_tenant(migration_engine, tenant_id)
            _insert_synthetic_event(migration_engine, tenant_id, event_id)

        with app_engine.begin() as connection:
            connection.execute(text("SET ROLE dashboard_app"))
            no_context = connection.execute(
                text("SELECT event_id FROM dashboard_metadata.audit_events")
            ).scalars().all()
            _set_tenant(connection, tenant_a)
            tenant_events = connection.execute(
                text("SELECT event_id FROM dashboard_metadata.audit_events")
            ).scalars().all()
            tenant_rows = connection.execute(
                text("SELECT tenant_id FROM dashboard_metadata.tenants")
            ).scalars().all()

        assert no_context == []
        assert tenant_events == [event_a]
        assert tenant_rows == [tenant_a]
    finally:
        migration_engine.dispose()
        app_engine.dispose()


def test_runtime_role_cannot_write_across_tenants(metadata_database: TestDatabase) -> None:
    migration_engine = create_engine(metadata_database.migration_url)
    app_engine = create_engine(metadata_database.app_url)
    try:
        tenant_a, tenant_b = uuid4(), uuid4()
        _insert_synthetic_tenant(migration_engine, tenant_a)
        _insert_synthetic_tenant(migration_engine, tenant_b)
        with app_engine.begin() as connection:
            connection.execute(text("SET ROLE dashboard_app"))
            _set_tenant(connection, tenant_a)
            connection.execute(
                text(
                    "INSERT INTO dashboard_metadata.audit_events "
                    "(event_id, tenant_id, actor_ref, action, target_ref, outcome, request_id) "
                    "VALUES (:event_id, :tenant_id, 'synthetic-app', 'append', 'synthetic-target', "
                    "'success', :request_id)"
                ),
                {
                    "event_id": str(uuid4()),
                    "tenant_id": str(tenant_a),
                    "request_id": str(uuid4()),
                },
            )
            with pytest.raises(DBAPIError):
                with connection.begin_nested():
                    connection.execute(
                        text(
                            "INSERT INTO dashboard_metadata.audit_events "
                            "(tenant_id, actor_ref, action, target_ref, outcome, request_id) "
                            "VALUES (:tenant_id, 'synthetic', 'write', 'target', 'success', :request_id)"
                        ),
                        {"tenant_id": str(tenant_b), "request_id": str(uuid4())},
                    )
    finally:
        migration_engine.dispose()
        app_engine.dispose()


def test_postgres_mapping_repository_persists_draft_and_atomically_approves(
    metadata_database: TestDatabase,
) -> None:
    migration_engine = create_engine(metadata_database.migration_url)
    tenant_id = uuid4()
    subject = "synthetic-mapping-reviewer"
    source_id = "synthetic-source"
    try:
        with migration_engine.begin() as connection:
            connection.execute(text("SET ROLE dashboard_migrator"))
            _set_tenant(connection, tenant_id)
            connection.execute(text("SELECT set_config('app.subject_ref', :subject, true)"), {"subject": subject})
            connection.execute(text("INSERT INTO dashboard_metadata.tenants (tenant_id) VALUES (:tenant)"), {"tenant": str(tenant_id)})
            connection.execute(text("INSERT INTO dashboard_metadata.tenant_memberships (tenant_id,subject_ref,active) VALUES (:tenant,:subject,true)"), {"tenant": str(tenant_id), "subject": subject})
            connection.execute(text("INSERT INTO dashboard_metadata.source_configurations (tenant_id,source_id,display_name,engine,secret_ref,read_only,revision) VALUES (:tenant,:source,'Synthetic source','postgresql','secret://synthetic',true,1)"), {"tenant": str(tenant_id), "source": source_id})
            connection.execute(text("INSERT INTO dashboard_metadata.tenant_roles (tenant_id,role_ref) VALUES (:tenant,'mapping-reviewer')"), {"tenant": str(tenant_id)})
            connection.execute(text("INSERT INTO dashboard_metadata.subject_role_memberships (tenant_id,subject_ref,role_ref,active) VALUES (:tenant,:subject,'mapping-reviewer',true)"), {"tenant": str(tenant_id), "subject": subject})
            connection.execute(text("INSERT INTO dashboard_metadata.source_role_grants (tenant_id,role_ref,source_id,action,granted) VALUES (:tenant,'mapping-reviewer',:source,'mapping.approve',true)"), {"tenant": str(tenant_id), "source": source_id})

        async def scenario() -> None:
            engine = _async_app_engine(metadata_database)
            try:
                repository = PostgresMappingRepository(engine)
                request_id = str(uuid4())
                fingerprint = "mcr1_" + "1" * 64
                reservation = await repository.reserve_create_request(
                    tenant_id=tenant_id,
                    source_id=source_id,
                    request_id=request_id,
                    request_fingerprint=fingerprint,
                    lease_seconds=300,
                )
                assert reservation.state is CreateReservationState.ACQUIRED
                revision = MappingRevision(
                    mapping_id="mapping.synthetic",
                    tenant_id=tenant_id,
                    source_id=source_id,
                    source_revision=1,
                    object_id="cat2_" + "a" * 64,
                    field_id="fld1_" + "b" * 64,
                    schema_fingerprint="fp2_" + "c" * 64,
                    target_id="field.synthetic",
                    method=MappingMethod.MANUAL,
                    revision=1,
                    parent_revision=None,
                    created_by=subject,
                    created_at=datetime.now(timezone.utc),
                    initial_state=MappingState.DRAFT,
                )
                event = MappingAuditEvent(
                    tenant_id=tenant_id,
                    source_id=source_id,
                    source_revision=1,
                    mapping_id=revision.mapping_id,
                    revision=1,
                    target_id=revision.target_id,
                    actor_subject=subject,
                    action="created",
                    outcome="draft",
                    request_id=request_id,
                    schema_fingerprint=revision.schema_fingerprint,
                    occurred_at=datetime.now(timezone.utc),
                )
                created = await repository.create_many_with_audit(
                    revisions=(revision,), events=(event,), reservation=reservation
                )
                assert created == (revision,)
                draft = await repository.get_latest(tenant_id=tenant_id, mapping_id=revision.mapping_id)
                assert draft is not None and draft.state is MappingState.DRAFT
                decision_token = draft.decision_token
                decision = MappingDecision(
                    mapping_id=revision.mapping_id,
                    tenant_id=tenant_id,
                    source_id=source_id,
                    source_revision=1,
                    revision=1,
                    target_id=revision.target_id,
                    action=MappingAction.APPROVE,
                    resulting_state=MappingState.APPROVED,
                    expected_token=decision_token,
                    actor_subject=subject,
                    occurred_at=datetime.now(timezone.utc),
                    request_id=str(uuid4()),
                )
                approval_event = MappingAuditEvent(
                    tenant_id=tenant_id,
                    source_id=source_id,
                    source_revision=1,
                    mapping_id=revision.mapping_id,
                    revision=1,
                    target_id=revision.target_id,
                    actor_subject=subject,
                    action=MappingAction.APPROVE.value,
                    outcome=MappingState.APPROVED.value,
                    request_id=decision.request_id,
                    schema_fingerprint=revision.schema_fingerprint,
                    occurred_at=decision.occurred_at,
                    expected_token=decision_token,
                )
                assert await repository.decide_with_audit(
                    tenant_id=tenant_id,
                    mapping_id=revision.mapping_id,
                    expected_revision=1,
                    expected_state=MappingState.DRAFT,
                    expected_token=decision_token,
                    decision=decision,
                    event=approval_event,
                )
                approved = await repository.get_latest(tenant_id=tenant_id, mapping_id=revision.mapping_id)
                assert approved is not None and approved.state is MappingState.APPROVED
                assert await repository.approved_for_source(
                    tenant_id=tenant_id, source_id=source_id, source_revision=1
                ) == (revision,)
            finally:
                await engine.dispose()

        asyncio.run(scenario())
    finally:
        migration_engine.dispose()


def test_runtime_role_cannot_manage_schema_or_mutate_audit_history(metadata_database: TestDatabase) -> None:
    migration_engine = create_engine(metadata_database.migration_url)
    app_engine = create_engine(metadata_database.app_url)
    try:
        tenant_id, event_id = uuid4(), uuid4()
        _insert_synthetic_tenant(migration_engine, tenant_id)
        _insert_synthetic_event(migration_engine, tenant_id, event_id)
        with app_engine.begin() as connection:
            connection.execute(text("SET ROLE dashboard_app"))
            role_posture = connection.execute(
                text(
                    "SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolbypassrls "
                    "FROM pg_catalog.pg_roles WHERE rolname = current_user"
                )
            ).one()
            can_create_in_database = connection.execute(
                text("SELECT has_database_privilege(current_user, current_database(), 'CREATE')")
            ).scalar_one()
            runtime_login_posture = connection.execute(
                text(
                    "SELECT rolsuper, rolbypassrls "
                    "FROM pg_catalog.pg_roles WHERE rolname = session_user"
                )
            ).one()
            runtime_login_can_use_migrator_role = connection.execute(
                text("SELECT pg_has_role(session_user, 'dashboard_migrator', 'MEMBER')")
            ).scalar_one()
            _set_tenant(connection, tenant_id)
            with pytest.raises(DBAPIError):
                with connection.begin_nested():
                    connection.execute(text("CREATE TABLE dashboard_metadata.forbidden (id int)"))
            with pytest.raises(DBAPIError):
                with connection.begin_nested():
                    connection.execute(
                        text("INSERT INTO dashboard_metadata.tenants (tenant_id) VALUES (:tenant_id)"),
                        {"tenant_id": str(uuid4())},
                    )
            with pytest.raises(DBAPIError):
                with connection.begin_nested():
                    connection.execute(
                        text("DELETE FROM dashboard_metadata.audit_events WHERE event_id = :event_id"),
                        {"event_id": str(event_id)},
                    )
        assert tuple(role_posture) == (False, False, False, False, False)
        assert can_create_in_database is False
        assert tuple(runtime_login_posture) == (False, False)
        assert runtime_login_can_use_migrator_role is False
    finally:
        migration_engine.dispose()
        app_engine.dispose()


def test_dashboard_adapter_round_trips_layout_history_in_tenant_metadata(
    metadata_database: TestDatabase,
) -> None:
    tenant_id = uuid4()
    migration_engine = create_engine(metadata_database.migration_url)
    _insert_synthetic_tenant(migration_engine, tenant_id)
    migration_engine.dispose()
    scope = TenantScope(tenant_id=tenant_id, subject="synthetic-dashboard-author")
    engine = _async_app_engine(metadata_database)
    service = DashboardService(
        authorization=_AllowDashboardAccess(),
        operations=PostgresDashboardOperations(engine),
    )

    async def scenario() -> None:
        created = await service.save(
            scope=scope,
            layout=_dashboard_layout(),
            expected_revision=None,
        )
        edited = await service.save(
            scope=scope,
            layout=_dashboard_layout(title_key="dashboard.edited"),
            expected_revision=created.revision,
        )
        loaded = await service.read(scope=scope, dashboard_id="dashboard.synthetic")

        async with engine.connect() as connection:
            await connection.execute(text("SET LOCAL ROLE dashboard_app"))
            await connection.execute(
                text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                {"tenant_id": str(tenant_id)},
            )
            revision_count = (
                await connection.execute(
                    text(
                        "SELECT count(*) FROM dashboard_metadata.dashboard_layout_revisions "
                        "WHERE tenant_id = :tenant_id AND dashboard_id = :dashboard_id"
                    ),
                    {
                        "tenant_id": tenant_id,
                        "dashboard_id": "dashboard.synthetic",
                    },
                )
            ).scalar_one()

        assert created.revision == 1
        assert edited.revision == 2
        assert loaded == edited
        assert revision_count == 2

    try:
        asyncio.run(scenario())
    finally:
        asyncio.run(engine.dispose())


def test_dashboard_adapter_compare_and_swap_allows_exactly_one_concurrent_edit(
    metadata_database: TestDatabase,
) -> None:
    tenant_id = uuid4()
    migration_engine = create_engine(metadata_database.migration_url)
    _insert_synthetic_tenant(migration_engine, tenant_id)
    migration_engine.dispose()
    scope = TenantScope(tenant_id=tenant_id, subject="synthetic-dashboard-author")
    engine = _async_app_engine(metadata_database)
    service = DashboardService(
        authorization=_AllowDashboardAccess(),
        operations=PostgresDashboardOperations(engine),
    )

    async def scenario() -> None:
        await service.save(
            scope=scope,
            layout=_dashboard_layout(),
            expected_revision=None,
        )

        async def edit(title_key: str):
            try:
                return await service.save(
                    scope=scope,
                    layout=_dashboard_layout(title_key=title_key),
                    expected_revision=1,
                )
            except DashboardConflict as conflict:
                return conflict

        outcomes = await asyncio.gather(
            edit("dashboard.concurrentA"),
            edit("dashboard.concurrentB"),
        )
        successes = [item for item in outcomes if not isinstance(item, DashboardConflict)]
        conflicts = [item for item in outcomes if isinstance(item, DashboardConflict)]
        latest = await service.read(scope=scope, dashboard_id="dashboard.synthetic")

        async with engine.connect() as connection:
            await connection.execute(text("SET LOCAL ROLE dashboard_app"))
            await connection.execute(
                text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                {"tenant_id": str(tenant_id)},
            )
            history_count = (
                await connection.execute(
                    text(
                        "SELECT count(*) FROM dashboard_metadata.dashboard_layout_revisions "
                        "WHERE tenant_id = :tenant_id AND dashboard_id = :dashboard_id"
                    ),
                    {
                        "tenant_id": tenant_id,
                        "dashboard_id": "dashboard.synthetic",
                    },
                )
            ).scalar_one()

        assert len(successes) == 1
        assert successes[0].revision == 2
        assert len(conflicts) == 1
        assert latest.revision == 2
        assert latest.layout.title_key in {
            "dashboard.concurrentA",
            "dashboard.concurrentB",
        }
        assert history_count == 2

    try:
        asyncio.run(scenario())
    finally:
        asyncio.run(engine.dispose())


def test_dashboard_adapter_enforces_rls_and_hides_another_tenant_dashboard(
    metadata_database: TestDatabase,
) -> None:
    tenant_a, tenant_b = uuid4(), uuid4()
    migration_engine = create_engine(metadata_database.migration_url)
    _insert_synthetic_tenant(migration_engine, tenant_a)
    _insert_synthetic_tenant(migration_engine, tenant_b)
    migration_engine.dispose()
    scope_a = TenantScope(tenant_id=tenant_a, subject="synthetic-a")
    scope_b = TenantScope(tenant_id=tenant_b, subject="synthetic-b")
    engine = _async_app_engine(metadata_database)
    service = DashboardService(
        authorization=_AllowDashboardAccess(),
        operations=PostgresDashboardOperations(engine),
    )

    async def scenario() -> None:
        await service.save(
            scope=scope_b,
            layout=_dashboard_layout(title_key="dashboard.tenantB"),
            expected_revision=None,
        )
        async with engine.connect() as connection:
            await connection.execute(text("SET LOCAL ROLE dashboard_app"))
            without_tenant = (
                await connection.execute(
                    text(
                        "SELECT dashboard_id "
                        "FROM dashboard_metadata.dashboard_heads"
                    )
                )
            ).scalars().all()
        with pytest.raises(DashboardNotFound):
            await service.read(scope=scope_a, dashboard_id="dashboard.synthetic")
        b_record = await service.read(
            scope=scope_b, dashboard_id="dashboard.synthetic"
        )
        assert without_tenant == []
        assert b_record.layout.title_key == "dashboard.tenantB"

    try:
        asyncio.run(scenario())
    finally:
        asyncio.run(engine.dispose())
