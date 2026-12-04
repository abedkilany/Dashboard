"""PostgreSQL migration/security tests; authored for disposable synthetic DBs."""

from __future__ import annotations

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
from sqlalchemy.engine import Connection, Engine, URL, make_url
from sqlalchemy.exc import DBAPIError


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
    """Reset only the T05 schema/version table in the already guarded test DB."""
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
        assert version == "0001_tenant_audit"
        assert forced_rls is True
        assert tuple(migration_role_posture) == (False, False, False, False, False)
        assert tuple(migration_login_posture) == (False, False)
        assert migration_login_can_use_app_role is False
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
