"""Synthetic provider policy regressions; execution status remains NOT_RUN."""

import asyncio
import threading
from collections.abc import Sequence
from typing import Any
from uuid import UUID

import pytest

from dashboard_api.connectors import (
    ConnectorError,
    ConnectorErrorCode,
    DriverFailure,
    FailureKind,
    PoolConfig,
    SourceIdentity,
)
from dashboard_api.connectors.sqlserver_provider import (
    OdbcSqlServerSessionProvider,
    SqlServerCredentials,
    SqlServerEndpoint,
)
from dashboard_api.security.tenant_authorization import AuthorizationDenied, CredentialAction, TenantScope


def run(coroutine: Any) -> Any:
    return asyncio.run(coroutine)


TENANT = UUID("11111111-1111-4111-8111-111111111111")
OTHER_TENANT = UUID("22222222-2222-4222-8222-222222222222")
SCOPE = TenantScope(tenant_id=TENANT, subject="synthetic-user")
SOURCE = SourceIdentity(
    source_id="orders-source",
    engine="sqlserver",
    secret_ref="secret://tenant/orders-source",
)


class FakeAuthorizer:
    def __init__(self, allowed: bool = True) -> None:
        self.allowed = allowed
        self.calls: list[tuple[Any, ...]] = []

    async def is_authorized(self, *, scope, source_id, secret_ref, action):
        self.calls.append((scope, source_id, secret_ref, action))
        return self.allowed


class FakeSecrets:
    def __init__(self) -> None:
        self.calls: list[tuple[Any, ...]] = []

    async def resolve_for_source(self, *, scope, source_id, source_revision, secret_ref):
        self.calls.append((scope, source_id, source_revision, secret_ref))
        return "synthetic-secret-payload"


class FakeCursor:
    def __init__(
        self,
        *,
        roles=(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        permissions: Sequence[tuple[str]] = (("SELECT",),),
        select_allowed: bool = True,
        unapproved_select: bool = False,
        server_permission: bool = False,
        database_metadata_permission: str | None = None,
        unapproved_schema_metadata: bool = False,
        schema_view_definition: bool = False,
        object_view_definition: bool = False,
        block_verification: bool = False,
        verification_release: threading.Event | None = None,
        release_fetch_on_cancel: bool = True,
    ) -> None:
        self.roles = roles
        self.permissions = permissions
        self.select_allowed = select_allowed
        self.unapproved_select = unapproved_select
        self.server_permission = server_permission
        self.database_metadata_permission = database_metadata_permission
        self.unapproved_schema_metadata = unapproved_schema_metadata
        self.schema_view_definition = schema_view_definition
        self.object_view_definition = object_view_definition
        self.schema_grant_allowed = True
        self.object_metadata_grant_allowed = False
        self.query = ""
        self.closed = False
        self.executions = 0
        self.description = (("order_id",), ("label",))
        self.rows: list[tuple[Any, ...]] = []
        self.row_index = 0
        self.fetch_started = threading.Event()
        self.cancelled = threading.Event()
        self.block_fetch = False
        self.block_verification = block_verification
        self.verification_started = threading.Event()
        self.verification_release = verification_release or threading.Event()
        self.release_fetch_on_cancel = release_fetch_on_cancel
        self.fetch_release = threading.Event()

    def execute(self, statement: str, *parameters: Any) -> None:
        self.query = statement
        self.executions += 1

    def fetchone(self):
        if "IS_ROLEMEMBER" in self.query:
            if self.block_verification:
                self.verification_started.set()
                self.verification_release.wait()
            return self.roles
        if "sys.fn_my_permissions" in self.query:
            if "NULL, 'SERVER'" in self.query and self.server_permission:
                return ("CONTROL SERVER",)
            if "NULL, 'DATABASE'" in self.query and self.database_metadata_permission:
                return (self.database_metadata_permission,)
            if "'SCHEMA')" in self.query and (
                self.unapproved_schema_metadata
                or (self.schema_view_definition and not self.schema_grant_allowed)
            ):
                return ("VIEW DEFINITION",)
            if "'SCHEMA')" in self.query and self.schema_view_definition:
                return None
            if "object permission" in self.query and self.object_view_definition:
                return None if self.schema_grant_allowed or self.object_metadata_grant_allowed else ("VIEW DEFINITION",)
            if self.unapproved_select and "SELECT outside approved objects" in self.query:
                return ("SELECT",)
            allowed = {"CONNECT", "SELECT"}
            return next((permission for permission in self.permissions if permission[0].upper() not in allowed), None)
        if "HAS_PERMS_BY_NAME" in self.query:
            return None if self.select_allowed else (1,)
        if self.block_fetch:
            self.fetch_started.set()
            self.fetch_release.wait()
            return None
        if self.row_index < len(self.rows):
            row = self.rows[self.row_index]
            self.row_index += 1
            return row
        return None

    def fetchall(self):
        return self.permissions

    def cancel(self) -> None:
        self.cancelled.set()
        if self.release_fetch_on_cancel:
            self.fetch_release.set()

    def close(self) -> None:
        self.closed = True


class FakeConnection:
    def __init__(
        self,
        *,
        roles=(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        permissions: Sequence[tuple[str]] = (("SELECT",),),
        select_allowed: bool = True,
        unapproved_select: bool = False,
        server_permission: bool = False,
        database_metadata_permission: str | None = None,
        unapproved_schema_metadata: bool = False,
        schema_view_definition: bool = False,
        object_view_definition: bool = False,
        block_verification: bool = False,
        verification_release: threading.Event | None = None,
        close_gate: threading.Event | None = None,
    ) -> None:
        self.cursor_value = FakeCursor(
            roles=roles, permissions=permissions, select_allowed=select_allowed,
            unapproved_select=unapproved_select,
            server_permission=server_permission,
            database_metadata_permission=database_metadata_permission,
            unapproved_schema_metadata=unapproved_schema_metadata,
            schema_view_definition=schema_view_definition,
            object_view_definition=object_view_definition,
            block_verification=block_verification,
            verification_release=verification_release,
        )
        self.closed = False
        self.close_started = threading.Event()
        self.close_gate = close_gate

    def cursor(self) -> FakeCursor:
        return self.cursor_value

    def close(self) -> None:
        self.close_started.set()
        if self.close_gate is not None:
            self.close_gate.wait()
        self.closed = True


def make_provider(
    *,
    tenant: UUID = TENANT,
    authorizer: FakeAuthorizer | None = None,
    secrets: FakeSecrets | None = None,
    connection: FakeConnection | None = None,
    connect=None,
    readable_objects: frozenset[tuple[str, str]] | None = None,
    discoverable_schemas: frozenset[str] | None = None,
    discoverable_objects: frozenset[tuple[str, str]] | None = None,
    close_gate: threading.Event | None = None,
) -> tuple[OdbcSqlServerSessionProvider, FakeAuthorizer, FakeSecrets, FakeConnection, list[str]]:
    selected_authorizer = authorizer or FakeAuthorizer()
    selected_secrets = secrets or FakeSecrets()
    selected_connection = connection or FakeConnection(close_gate=close_gate)
    configured_schemas = (
        frozenset({"sales"}) if discoverable_schemas is None else discoverable_schemas
    )
    configured_objects = frozenset() if discoverable_objects is None else discoverable_objects
    selected_connection.cursor_value.schema_grant_allowed = "sales" in configured_schemas
    selected_connection.cursor_value.object_metadata_grant_allowed = (
        ("sales", "order_history") in configured_objects
    )
    connection_strings: list[str] = []

    def dbapi_connect(connection_string: str, **kwargs: Any) -> FakeConnection:
        connection_strings.append(connection_string)
        assert kwargs["autocommit"] is False
        assert kwargs["timeout"] >= 1
        return selected_connection

    provider = OdbcSqlServerSessionProvider(
        endpoints={(tenant, SOURCE.source_id): SqlServerEndpoint(
            server="sql.example.test", database="analytics",
            readable_objects=(
                frozenset({("sales", "orders")})
                if readable_objects is None
                else readable_objects
            ),
            discoverable_schemas=configured_schemas,
            discoverable_objects=configured_objects,
        )},
        secret_resolver=selected_secrets,
        credential_authorizer=selected_authorizer,
        credential_decoder=lambda payload: SqlServerCredentials(
            username="read-user", password="synthetic;password", read_only_identity=True
        ),
        connect=connect or dbapi_connect,
    )
    return provider, selected_authorizer, selected_secrets, selected_connection, connection_strings


def test_provider_uses_tenant_revision_secret_authorization_and_validated_tls() -> None:
    provider, authorizer, secrets, connection, connection_strings = make_provider()

    async def open_close() -> None:
        session = await provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        )
        await session.close(timeout_seconds=1)

    run(open_close())

    assert authorizer.calls == [(SCOPE, SOURCE.source_id, SOURCE.secret_ref, CredentialAction.RESOLVE)]
    assert secrets.calls == [(SCOPE, SOURCE.source_id, 7, SOURCE.secret_ref)]
    assert len(connection_strings) == 1
    assert "Encrypt={yes}" in connection_strings[0]
    assert "TrustServerCertificate={no}" in connection_strings[0]
    assert "ApplicationIntent={ReadOnly}" in connection_strings[0]
    assert "PWD={synthetic;password}" in connection_strings[0]
    assert "HAS_PERMS_BY_NAME" in connection.cursor_value.query
    assert connection.closed


def test_same_source_id_in_another_tenant_fails_before_auth_resolution_or_connect() -> None:
    provider, authorizer, secrets, _, connection_strings = make_provider(tenant=OTHER_TENANT)

    with pytest.raises(ConnectorError) as denied:
        run(
            provider.open(
                SOURCE,
                scope=SCOPE,
                source_revision=7,
                pool=PoolConfig(max_concurrency=1),
                acquire_timeout_seconds=1,
            )
        )

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert authorizer.calls == []
    assert secrets.calls == []
    assert connection_strings == []


def test_foreign_credential_is_denied_before_secret_resolution_or_connection() -> None:
    provider, authorizer, secrets, _, connection_strings = make_provider(authorizer=FakeAuthorizer(False))
    foreign_source = SourceIdentity(
        source_id=SOURCE.source_id,
        engine="sqlserver",
        secret_ref="secret://other/foreign-credential",
    )

    with pytest.raises(ConnectorError) as denied:
        run(
            provider.open(
                foreign_source,
                scope=SCOPE,
                source_revision=7,
                pool=PoolConfig(max_concurrency=1),
                acquire_timeout_seconds=1,
            )
        )

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert len(authorizer.calls) == 1
    assert secrets.calls == []
    assert connection_strings == []


@pytest.mark.parametrize("roles,permissions", [
    ((1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), (("SELECT",),)),
    ((0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), (("SELECT",),)),
    ((0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0), (("SELECT",), ("UPDATE",))),
    ((0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0), (("SELECT",),)),
    ((0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0), (("SELECT",),)),
    ((0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0), (("SELECT",),)),
])
def test_provider_rejects_non_read_only_effective_sql_permissions(roles, permissions) -> None:
    connection = FakeConnection(roles=roles, permissions=permissions)
    provider, _, secrets, _, _ = make_provider(connection=connection)

    with pytest.raises(ConnectorError) as denied:
        run(
            provider.open(
                SOURCE,
                scope=SCOPE,
                source_revision=7,
                pool=PoolConfig(max_concurrency=1),
                acquire_timeout_seconds=1,
            )
        )

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert len(secrets.calls) == 1
    assert connection.closed


def test_scoped_select_without_broad_db_datareader_role_is_accepted() -> None:
    connection = FakeConnection(
        roles=(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
        permissions=(("CONNECT",),),
    )
    provider, _, _, _, _ = make_provider(connection=connection)

    async def open_close() -> None:
        session = await provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        )
        await session.close(timeout_seconds=1)

    run(open_close())
    assert connection.closed


def test_scoped_read_without_select_grant_is_rejected() -> None:
    connection = FakeConnection(select_allowed=False)
    provider, _, _, _, _ = make_provider(connection=connection)

    with pytest.raises(ConnectorError) as denied:
        run(
            provider.open(
                SOURCE,
                scope=SCOPE,
                source_revision=7,
                pool=PoolConfig(max_concurrency=1),
                acquire_timeout_seconds=1,
            )
        )

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert connection.closed


def test_custom_role_select_on_unapproved_object_is_rejected() -> None:
    connection = FakeConnection(unapproved_select=True)
    provider, _, _, _, _ = make_provider(connection=connection)

    with pytest.raises(ConnectorError) as denied:
        run(provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        ))

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert connection.closed


def test_empty_object_allowlist_rejects_any_object_select_grant() -> None:
    connection = FakeConnection(unapproved_select=True)
    provider, _, _, _, _ = make_provider(
        connection=connection,
        readable_objects=frozenset(),
    )

    with pytest.raises(ConnectorError) as denied:
        run(provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        ))

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert connection.closed


def test_provider_rejects_explicit_server_level_escalation_permission() -> None:
    connection = FakeConnection(server_permission=True)
    provider, _, _, _, _ = make_provider(connection=connection)

    with pytest.raises(ConnectorError) as denied:
        run(provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        ))

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert connection.closed


@pytest.mark.parametrize("permission", ["VIEW DEFINITION", "VIEW DATABASE STATE"])
def test_database_wide_metadata_and_state_permissions_are_rejected(permission: str) -> None:
    connection = FakeConnection(database_metadata_permission=permission)
    provider, _, _, _, _ = make_provider(connection=connection)

    with pytest.raises(ConnectorError) as denied:
        run(provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        ))

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert connection.closed


def test_view_definition_is_permitted_only_for_discoverable_schemas() -> None:
    connection = FakeConnection(schema_view_definition=True)
    provider, _, _, _, _ = make_provider(
        connection=connection,
        readable_objects=frozenset(),
        discoverable_schemas=frozenset(),
    )

    with pytest.raises(ConnectorError) as denied:
        run(provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        ))

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert connection.closed


def test_metadata_only_identity_can_have_schema_scoped_discovery() -> None:
    connection = FakeConnection(
        permissions=(("CONNECT",),),
        schema_view_definition=True,
        object_view_definition=True,
    )
    provider, _, _, _, _ = make_provider(
        connection=connection,
        readable_objects=frozenset(),
        discoverable_schemas=frozenset({"sales"}),
    )

    async def open_close() -> None:
        session = await provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        )
        await session.close(timeout_seconds=1)

    run(open_close())
    assert connection.closed


def test_object_metadata_permission_outside_discovery_schema_is_rejected() -> None:
    connection = FakeConnection(object_view_definition=True)
    provider, _, _, _, _ = make_provider(
        connection=connection,
        readable_objects=frozenset(),
        discoverable_schemas=frozenset(),
    )

    with pytest.raises(ConnectorError) as denied:
        run(provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        ))

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert connection.closed


def test_inherited_object_metadata_permission_is_allowed_inside_discovery_schema() -> None:
    connection = FakeConnection(object_view_definition=True)
    provider, _, _, _, _ = make_provider(
        connection=connection,
        readable_objects=frozenset(),
        discoverable_schemas=frozenset({"sales"}),
    )

    async def open_close() -> None:
        session = await provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        )
        await session.close(timeout_seconds=1)

    run(open_close())
    assert connection.closed


def test_exact_object_metadata_grant_allows_discovery_without_schema_wide_access() -> None:
    connection = FakeConnection(object_view_definition=True)
    provider, _, _, _, _ = make_provider(
        connection=connection,
        readable_objects=frozenset(),
        discoverable_schemas=frozenset(),
        discoverable_objects=frozenset({("sales", "order_history")}),
    )

    async def open_close() -> None:
        session = await provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        )
        await session.close(timeout_seconds=1)

    run(open_close())
    assert connection.closed


def test_object_metadata_grant_is_denied_for_an_unlisted_object() -> None:
    connection = FakeConnection(object_view_definition=True)
    provider, _, _, _, _ = make_provider(
        connection=connection,
        readable_objects=frozenset(),
        discoverable_schemas=frozenset(),
        discoverable_objects=frozenset(),
    )

    with pytest.raises(ConnectorError) as denied:
        run(provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        ))

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert connection.closed


def test_stale_revision_secret_resolution_fails_before_connect() -> None:
    class StaleSecrets(FakeSecrets):
        async def resolve_for_source(self, **kwargs):
            await super().resolve_for_source(**kwargs)
            raise AuthorizationDenied("stale or revoked source revision")

    secrets = StaleSecrets()
    provider, _, _, _, connection_strings = make_provider(secrets=secrets)

    with pytest.raises(ConnectorError) as denied:
        run(
            provider.open(
                SOURCE,
                scope=SCOPE,
                source_revision=6,
                pool=PoolConfig(max_concurrency=1),
                acquire_timeout_seconds=1,
            )
        )

    assert secrets.calls == [(SCOPE, SOURCE.source_id, 6, SOURCE.secret_ref)]
    assert connection_strings == []
    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED


def test_provider_fetch_is_incremental_and_enforces_byte_budget() -> None:
    connection = FakeConnection()
    connection.cursor_value.rows = [(1, "first"), (2, "x" * 200)]
    provider, _, _, _, _ = make_provider(connection=connection)

    async def fetch() -> None:
        session = await provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        )
        try:
            await session.fetch(
                "SELECT [order_id], [label] FROM [sales].[orders] WHERE [order_id] = ?",
                (1,),
                timeout_seconds=1,
                max_result_bytes=40,
            )
        finally:
            await session.close(timeout_seconds=1)

    with pytest.raises(DriverFailure) as too_large:
        run(fetch())
    assert too_large.value.kind is FailureKind.RESULT_LIMIT
    assert connection.closed


def test_provider_cancel_interrupts_an_inflight_driver_fetch() -> None:
    connection = FakeConnection()
    connection.cursor_value.block_fetch = True
    provider, _, _, _, _ = make_provider(connection=connection)

    async def fetch_and_cancel() -> None:
        session = await provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        )
        fetch_task = asyncio.create_task(
            session.fetch(
                "SELECT [order_id], [label] FROM [sales].[orders]",
                (),
                timeout_seconds=2,
                max_result_bytes=1024,
            )
        )
        while not connection.cursor_value.fetch_started.is_set():
            await asyncio.sleep(0)
        await session.cancel(timeout_seconds=0.1)
        assert await fetch_task == ()
        await session.close(timeout_seconds=1)

    run(fetch_and_cancel())
    assert connection.closed


def test_fetch_slot_is_retained_until_cancelled_native_fetch_finishes() -> None:
    connection = FakeConnection()
    connection.cursor_value.block_fetch = True
    connection.cursor_value.release_fetch_on_cancel = False
    provider, _, _, _, _ = make_provider(connection=connection)

    async def fetch_cancel_close() -> None:
        session = await provider.open(
            SOURCE,
            scope=SCOPE,
            source_revision=7,
            pool=PoolConfig(max_concurrency=1),
            acquire_timeout_seconds=1,
        )
        fetch_task = asyncio.create_task(
            session.fetch("SELECT [order_id] FROM [sales].[orders]", (),
                          timeout_seconds=2, max_result_bytes=1024)
        )
        while not connection.cursor_value.fetch_started.is_set():
            await asyncio.sleep(0)
        await session.cancel(timeout_seconds=0.1)
        close_task = asyncio.create_task(session.close(timeout_seconds=0.01))
        await close_task
        assert session._semaphore.locked()
        assert not connection.closed
        connection.cursor_value.fetch_release.set()
        assert await fetch_task == ()
        for _ in range(100):
            if connection.closed and not session._semaphore.locked():
                return
            await asyncio.sleep(0.001)
        assert connection.closed and not session._semaphore.locked()

    run(fetch_cancel_close())


def test_provider_bounds_blocked_connect_and_closes_a_late_connection() -> None:
    gate = threading.Event()
    close_gate = threading.Event()
    started = threading.Event()
    connection = FakeConnection(close_gate=close_gate)

    def blocked_connect(_connection_string: str, **_kwargs: Any) -> FakeConnection:
        started.set()
        gate.wait()
        return connection

    provider, _, _, _, _ = make_provider(connect=blocked_connect)

    async def timed_open() -> None:
        task = asyncio.create_task(
            provider.open(
                SOURCE,
                scope=SCOPE,
                source_revision=7,
                pool=PoolConfig(max_concurrency=1, acquire_timeout_seconds=0.01),
                acquire_timeout_seconds=0.01,
            )
        )
        while not started.is_set():
            await asyncio.sleep(0)
        with pytest.raises(ConnectorError):
            await task
        gate.set()
        for _ in range(100):
            if connection.close_started.is_set():
                break
            await asyncio.sleep(0.001)
        assert connection.close_started.is_set()
        semaphore = await provider._semaphore(1)
        assert semaphore.locked()
        close_gate.set()
        for _ in range(100):
            if connection.closed and not semaphore.locked():
                return
            await asyncio.sleep(0.001)
        assert connection.closed and not semaphore.locked()

    run(timed_open())


def test_verifier_timeout_defers_connection_close_and_slot_release() -> None:
    release = threading.Event()
    connection = FakeConnection(block_verification=True, verification_release=release)
    provider, _, _, _, _ = make_provider(connection=connection)

    async def timed_verification() -> None:
        task = asyncio.create_task(
            provider.open(
                SOURCE,
                scope=SCOPE,
                source_revision=7,
                pool=PoolConfig(max_concurrency=1, acquire_timeout_seconds=0.02),
                acquire_timeout_seconds=0.02,
            )
        )
        while not connection.cursor_value.verification_started.is_set():
            await asyncio.sleep(0)
        with pytest.raises(ConnectorError):
            await task
        semaphore = await provider._semaphore(1)
        assert semaphore.locked()
        assert not connection.closed
        release.set()
        for _ in range(100):
            if connection.closed and not semaphore.locked():
                return
            await asyncio.sleep(0.001)
        assert connection.closed and not semaphore.locked()

    run(timed_verification())
