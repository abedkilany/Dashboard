"""SQL Server adversarial synthetic regressions; authored only, NOT_RUN."""

import asyncio
from collections.abc import Mapping, Sequence
from typing import Any
from uuid import uuid4

import pytest
from pydantic import ValidationError

from dashboard_api.connectors import (
    ConnectorError,
    ConnectorErrorCode,
    ConnectorLimits,
    DriverFailure,
    FailureKind,
    SourceAuditEvent,
    SourceConfiguration,
    SourceIdentity,
    SourceLifecycle,
    SourceNotFound,
    SqlServerAdapter,
    SqlServerSelect,
    SqlServerSession,
    require_capabilities,
)
from dashboard_api.security.tenant_authorization import CredentialAction, TenantScope


TENANT_A = uuid4()
TENANT_B = uuid4()
SUBJECT = "synthetic-user-a"
SCOPE_A = TenantScope(tenant_id=TENANT_A, subject=SUBJECT)
SOURCE_REVISION = 1


def run(coro: Any) -> Any:
    return asyncio.run(coro)


class ProbeSession:
    def __init__(self, rows: Sequence[Mapping[str, Any]] = ()) -> None:
        self.rows = rows
        self.statement: str | None = None
        self.parameters: tuple[Any, ...] = ()
        self.cancelled = False
        self.closed = False
        self.block = False
        self.failure: FailureKind | None = None

    async def fetch(
        self,
        statement: str,
        parameters: Sequence[Any],
        *,
        timeout_seconds: float,
        max_result_bytes: int,
    ) -> Sequence[Mapping[str, Any]]:
        self.statement = statement
        self.parameters = tuple(parameters)
        if self.block:
            await asyncio.Event().wait()
        if self.failure is not None:
            raise DriverFailure(self.failure)
        return self.rows

    async def cancel(self, *, timeout_seconds: float) -> None:
        self.cancelled = True

    async def close(self, *, timeout_seconds: float) -> None:
        self.closed = True


class ProbeProvider:
    def __init__(self, session: ProbeSession) -> None:
        self.session = session
        self.opened_sources: list[str] = []

    async def open(
        self, source: SourceIdentity, *, scope: TenantScope, source_revision: int,
        pool, acquire_timeout_seconds: float,
    ) -> SqlServerSession:
        assert scope.tenant_id == TENANT_A
        assert source_revision == SOURCE_REVISION
        self.opened_sources.append(source.source_id)
        return self.session


def make_adapter(session: ProbeSession, *, provider: ProbeProvider | None = None) -> SqlServerAdapter:
    return SqlServerAdapter(
        sessions=provider or ProbeProvider(session),
        allowed_objects={
            ("synthetic_fixture", "orders"): frozenset({"order_id", "account_id", "order_total"}),
        },
        primary_keys={("synthetic_fixture", "orders"): "order_id"},
    )


def source(source_id: str = "synthetic-source-a") -> SourceIdentity:
    return SourceIdentity(
        source_id=source_id,
        engine="sqlserver",
        secret_ref="secret://synthetic/sqlserver/a",
    )


def query(*, schema: str = "synthetic_fixture", table: str = "orders", **extra: Any) -> SqlServerSelect:
    request = {
        "schema_name": schema,
        "table_name": table,
        "columns": ["order_id", "order_total"],
        "filters": [],
        "order_by": ["order_total"],
        **extra,
    }
    return SqlServerSelect(**request)


def test_permission_denial_is_sanitized_and_write_sql_is_never_sent() -> None:
    denied = ProbeSession()
    denied.failure = FailureKind.PERMISSION
    adapter = make_adapter(denied)

    with pytest.raises(ConnectorError) as permission:
        run(adapter.read_page(source(), scope=SCOPE_A, source_revision=SOURCE_REVISION,
                              query=query(), page_token=None, limits=ConnectorLimits()))
    assert permission.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert "secret://" not in str(permission.value)
    assert denied.closed

    write_attempt = ProbeSession()
    with pytest.raises(ConnectorError):
        run(
            make_adapter(write_attempt).read_page(
                source(), scope=SCOPE_A, source_revision=SOURCE_REVISION,
                query="DELETE FROM synthetic_fixture.orders", page_token=None, limits=ConnectorLimits()
            )
        )
    assert write_attempt.statement is None


def test_query_context_and_forged_resource_limits_fail_before_provider_access() -> None:
    session = ProbeSession()
    provider = ProbeProvider(session)
    adapter = make_adapter(session, provider=provider)

    for scope, revision in ((None, SOURCE_REVISION), (SCOPE_A, True), (SCOPE_A, 0)):
        with pytest.raises(ConnectorError):
            run(
                adapter.read_page(
                    source(), scope=scope, source_revision=revision,
                    query=query(), page_token=None, limits=ConnectorLimits(),
                )
            )

    forged_source = SourceIdentity.model_construct(
        source_id="synthetic-source-a",
        engine="sqlserver",
        secret_ref="raw-password-not-a-secret-reference",
        read_only=False,
    )
    with pytest.raises(ConnectorError):
        run(
            adapter.read_page(
                forged_source, scope=SCOPE_A, source_revision=SOURCE_REVISION,
                query=query(), page_token=None, limits=ConnectorLimits(),
            )
        )

    for override in (
        {"deadline_seconds": 10.01},
        {"max_rows": 10_001},
        {"max_result_bytes": 10 * 1024 * 1024 + 1},
        {"page_size": 1_001},
    ):
        forged_fields = {
            "deadline_seconds": 10.0,
            "max_rows": 10_000,
            "max_result_bytes": 10 * 1024 * 1024,
            "page_size": 1_000,
        }
        forged_fields.update(override)
        forged = ConnectorLimits.model_construct(**forged_fields)
        with pytest.raises(ConnectorError) as over_limit:
            run(
                adapter.read_page(
                    source(), scope=SCOPE_A, source_revision=SOURCE_REVISION,
                    query=query(), page_token=None, limits=forged,
                )
            )
        assert over_limit.value.code is ConnectorErrorCode.INVALID_REQUEST
    assert provider.opened_sources == []
    assert session.statement is None


def test_filter_values_have_a_proposed_size_cap_and_reject_non_finite_numbers() -> None:
    assert len(
        query(filters=[{"column": "order_id", "operator": "eq", "value": "x" * 4_096}]).filters[0].value
    ) == 4_096
    with pytest.raises(ValidationError):
        query(filters=[{"column": "order_id", "operator": "eq", "value": "x" * 4_097}])
    with pytest.raises(ValidationError):
        query(filters=[{"column": "order_id", "operator": "eq", "value": float("nan")}])


def test_source_lifecycle_blocks_cross_tenant_configuration_use() -> None:
    source_config = SourceConfiguration(
        tenant_id=TENANT_A,
        identity=source(),
    )

    class Store:
        def __init__(self) -> None:
            self.events: list[SourceAuditEvent] = []
            self.saved: list[SourceConfiguration] = []

        async def get(self, *, tenant_id, source_id: str) -> SourceConfiguration | None:
            if tenant_id == source_config.tenant_id and source_id == source_config.identity.source_id:
                return source_config
            return None

        async def create_with_audit(self, *, configuration: SourceConfiguration, event: SourceAuditEvent) -> bool:
            self.saved.append(configuration)
            self.events.append(event)
            return True

        async def mutate_with_audit(self, **kwargs: Any) -> bool:
            raise AssertionError("cross-tenant mutation must not reach persistence")

    class Credentials:
        async def is_authorized(self, *, scope, source_id, secret_ref, action: CredentialAction) -> bool:
            return True

    store = Store()
    lifecycle = SourceLifecycle(repository=store, credential_authorizer=Credentials())
    denied_identity = SourceIdentity(
        source_id=source_config.identity.source_id,
        engine="sqlserver",
        secret_ref="secret://synthetic/sqlserver/rotated",
    )

    with pytest.raises(SourceNotFound):
        run(
            lifecycle.rotate_secret(
                scope=TenantScope(tenant_id=TENANT_B, subject="synthetic-user-b"),
                source_id=source_config.identity.source_id,
                secret_ref=denied_identity.secret_ref,
            )
        )

    assert store.saved == []
    assert store.events == []


def test_server_generated_filter_values_remain_parameters() -> None:
    injected = "x'); DROP TABLE synthetic_fixture.orders;--"
    session = ProbeSession([{"order_id": 1001, "order_total": 12.5}])
    malicious_query = query(
        filters=[{"column": "order_id", "operator": "eq", "value": injected}]
    )

    result = run(
        make_adapter(session).read_page(
            source(), scope=SCOPE_A, source_revision=SOURCE_REVISION,
            query=malicious_query, page_token=None, limits=ConnectorLimits()
        )
    )

    assert injected not in session.statement
    assert session.parameters[0] == injected
    assert result.row_count == 1


def test_bad_schema_or_table_and_unsupported_capability_fail_closed() -> None:
    session = ProbeSession()
    adapter = make_adapter(session)
    for bad in (query(schema="dbo"), query(table="accounts")):
        with pytest.raises(ConnectorError):
            run(adapter.read_page(source(), scope=SCOPE_A, source_revision=SOURCE_REVISION,
                                  query=bad, page_token=None, limits=ConnectorLimits()))
    assert session.statement is None

    with pytest.raises(ConnectorError) as unsupported:
        require_capabilities(adapter.capabilities, ["incremental_sync"])
    assert unsupported.value.code is ConnectorErrorCode.UNSUPPORTED_CAPABILITY


def test_one_over_row_and_byte_limits_are_denied_without_silent_partial_result() -> None:
    rows = ProbeSession([{"order_id": 1}, {"order_id": 2}, {"order_id": 3}])
    with pytest.raises(ConnectorError) as too_many:
        run(
            make_adapter(rows).read_page(
                source(), scope=SCOPE_A, source_revision=SOURCE_REVISION,
                query=query(), page_token="1", limits=ConnectorLimits(max_rows=2, page_size=1)
            )
        )
    assert too_many.value.code is ConnectorErrorCode.RESULT_LIMIT_EXCEEDED

    large = ProbeSession([{"order_id": 1, "order_total": "x" * 128}])
    with pytest.raises(ConnectorError) as too_large:
        run(
            make_adapter(large).read_page(
                source(), scope=SCOPE_A, source_revision=SOURCE_REVISION,
                query=query(), page_token=None, limits=ConnectorLimits(max_result_bytes=16)
            )
        )
    assert too_large.value.code is ConnectorErrorCode.RESULT_LIMIT_EXCEEDED


def test_timeout_and_cancellation_cancel_and_close_sessions() -> None:
    timed = ProbeSession()
    timed.block = True
    with pytest.raises(ConnectorError) as timeout:
        run(
            make_adapter(timed).read_page(
                source(), scope=SCOPE_A, source_revision=SOURCE_REVISION,
                query=query(), page_token=None, limits=ConnectorLimits(deadline_seconds=0.01)
            )
        )
    assert timeout.value.code is ConnectorErrorCode.DEADLINE_EXCEEDED
    assert timed.cancelled and timed.closed

    cancelled = ProbeSession()
    cancelled.block = True
    adapter = make_adapter(cancelled)

    async def cancel_read() -> None:
        task = asyncio.create_task(
            adapter.read_page(source(), scope=SCOPE_A, source_revision=SOURCE_REVISION,
                              query=query(), page_token=None, limits=ConnectorLimits())
        )
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    run(cancel_read())
    assert cancelled.cancelled and cancelled.closed
