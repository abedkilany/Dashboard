"""Synthetic SQL Server adapter behavior coverage; all tests remain NOT_RUN."""

import asyncio
from collections.abc import Mapping, Sequence
from typing import Any
from uuid import UUID

import pytest

from dashboard_api.connectors import (
    ConnectorCapabilities,
    ConnectorError,
    ConnectorErrorCode,
    ConnectorLimits,
    DriverFailure,
    FailureKind,
    PoolConfig,
    MetadataDiscoveryRequest,
    SourceIdentity,
    SqlServerAdapter,
    SqlServerSession,
    SqlServerSelect,
    require_capabilities,
)
from dashboard_api.security.tenant_authorization import TenantScope
from dashboard_api.discovery.catalog import CatalogRequest


def run(coroutine: Any) -> Any:
    """Drive async adapter calls without adding an async pytest dependency."""
    return asyncio.run(coroutine)


class FakeSession:
    def __init__(self, rows: Sequence[Mapping[str, Any]] = ()) -> None:
        self.rows = rows
        self.statement: str | None = None
        self.parameters: tuple[Any, ...] = ()
        self.timeout_seconds: float | None = None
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
        self.timeout_seconds = timeout_seconds
        self.max_result_bytes = max_result_bytes
        if self.block:
            await asyncio.Event().wait()
        if self.failure is not None:
            raise DriverFailure(self.failure)
        return self.rows

    async def cancel(self, *, timeout_seconds: float) -> None:
        self.cancelled = True

    async def close(self, *, timeout_seconds: float) -> None:
        self.closed = True


class FakeSessions:
    def __init__(self, session: FakeSession) -> None:
        self.session = session
        self.pool: PoolConfig | None = None
        self.acquire_timeout: float | None = None

    async def open(
        self,
        source: SourceIdentity,
        *,
        scope: TenantScope,
        source_revision: int,
        pool: PoolConfig,
        acquire_timeout_seconds: float,
    ) -> SqlServerSession:
        assert source.engine == "sqlserver"
        self.pool = pool
        self.acquire_timeout = acquire_timeout_seconds
        return self.session


def make_adapter(
    session: FakeSession,
    *,
    pool: PoolConfig | None = None,
    allowed_discovery_schemas: frozenset[str] = frozenset(),
    allowed_discovery_objects: frozenset[tuple[str, str]] = frozenset(),
) -> SqlServerAdapter:
    return SqlServerAdapter(
        sessions=FakeSessions(session),
        allowed_objects={("sales", "orders"): frozenset({"order_id", "amount", "region"})},
        primary_keys={("sales", "orders"): "order_id"},
        allowed_discovery_schemas=allowed_discovery_schemas,
        allowed_discovery_objects=allowed_discovery_objects,
        pool=pool,
    )


def source() -> SourceIdentity:
    return SourceIdentity(
        source_id="synthetic-sqlserver",
        engine="sqlserver",
        secret_ref="secret://synthetic/sqlserver",
    )


SCOPE = TenantScope(tenant_id=UUID("11111111-1111-4111-8111-111111111111"), subject="synthetic-user")
SOURCE_REVISION = 1


def query_request(**overrides: Any) -> SqlServerSelect:
    request = {
        "schema_name": "sales",
        "table_name": "orders",
        "columns": ["order_id", "amount"],
        "filters": [{"column": "region", "operator": "eq", "value": "north"}],
        "order_by": ["amount"],
    }
    request.update(overrides)
    return SqlServerSelect(**request)


def test_adapter_declares_only_implemented_read_and_discovery_capabilities() -> None:
    session = FakeSession()
    adapter = make_adapter(session)

    assert adapter.capabilities == ConnectorCapabilities(
        read_only=True,
        query=True,
        pagination=True,
        cancellation=True,
        discovery=True,
    )
    require_capabilities(adapter.capabilities, ["read_only", "query", "pagination", "discovery"])


def test_query_values_are_bound_and_identifiers_are_allowlisted() -> None:
    malicious_value = "north' OR 1=1; DROP TABLE orders;--"
    session = FakeSession([{"order_id": 3, "amount": 12}])
    adapter = make_adapter(session)
    query = query_request(filters=[{"column": "region", "operator": "eq", "value": malicious_value}])

    result = run(adapter.read_page(source(), scope=SCOPE, source_revision=SOURCE_REVISION,
                                   query=query, page_token=None, limits=ConnectorLimits()))

    assert result.rows == ({"order_id": 3, "amount": 12},)
    assert malicious_value not in session.statement
    assert session.parameters == (malicious_value, 0, 1001)
    assert session.max_result_bytes == 10 * 1024 * 1024
    assert "[sales].[orders]" in session.statement
    assert session.closed


@pytest.mark.parametrize(
    "bad_query",
    [
        "SELECT * FROM sales.orders",
        query_request(table_name="unapproved"),
        query_request(columns=["order_id", "password"]),
        query_request(filters=[{"column": "amount; DROP TABLE users", "operator": "eq", "value": 1}]),
    ],
)
def test_raw_sql_or_unapproved_identifiers_fail_before_session_open(bad_query: Any) -> None:
    session = FakeSession()
    sessions = FakeSessions(session)
    adapter = SqlServerAdapter(
        sessions=sessions,
        allowed_objects={("sales", "orders"): frozenset({"order_id", "amount", "region"})},
        primary_keys={("sales", "orders"): "order_id"},
    )

    with pytest.raises(ConnectorError):
        run(adapter.read_page(source(), scope=SCOPE, source_revision=SOURCE_REVISION,
                              query=bad_query, page_token=None, limits=ConnectorLimits()))

    assert session.statement is None
    assert session.closed is False


def test_paging_is_stable_bounded_and_returns_explicit_continuation() -> None:
    session = FakeSession([{"order_id": 1, "amount": 5}, {"order_id": 2, "amount": 8}])
    adapter = make_adapter(session)
    limits = ConnectorLimits(page_size=1, max_rows=2)

    first = run(adapter.read_page(source(), scope=SCOPE, source_revision=SOURCE_REVISION,
                                  query=query_request(), page_token=None, limits=limits))

    assert first.row_count == 1
    assert first.next_page_token == "1"
    assert "ORDER BY [amount] ASC, [order_id] ASC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY" in session.statement
    assert session.parameters[-2:] == (0, 2)

    second_session = FakeSession([{"order_id": 2, "amount": 8}])
    second = run(
        make_adapter(second_session).read_page(
            source(), scope=SCOPE, source_revision=SOURCE_REVISION,
            query=query_request(), page_token=first.next_page_token, limits=limits
        )
    )
    assert second.next_page_token is None
    assert second.rows == ({"order_id": 2, "amount": 8},)
    assert second_session.parameters[-2:] == (1, 2)


def test_over_row_and_byte_ceiling_return_limit_error_without_partial_success() -> None:
    row_session = FakeSession([{"order_id": 1}, {"order_id": 2}, {"order_id": 3}])
    row_adapter = make_adapter(row_session)
    with pytest.raises(ConnectorError) as too_many:
        run(
            row_adapter.read_page(
                source(),
                scope=SCOPE,
                source_revision=SOURCE_REVISION,
                query=query_request(),
                page_token="1",
                limits=ConnectorLimits(page_size=1, max_rows=2),
            )
        )
    assert too_many.value.code is ConnectorErrorCode.RESULT_LIMIT_EXCEEDED

    byte_session = FakeSession([{"order_id": 1, "amount": "x" * 100}])
    with pytest.raises(ConnectorError) as too_large:
        run(
            make_adapter(byte_session).read_page(
                source(),
                scope=SCOPE,
                source_revision=SOURCE_REVISION,
                query=query_request(),
                page_token=None,
                limits=ConnectorLimits(max_result_bytes=20),
            )
        )
    assert too_large.value.code is ConnectorErrorCode.RESULT_LIMIT_EXCEEDED


def test_invalid_page_tokens_and_wrong_engine_fail_closed() -> None:
    adapter = make_adapter(FakeSession())
    with pytest.raises(ConnectorError):
        run(adapter.read_page(source(), scope=SCOPE, source_revision=SOURCE_REVISION,
                              query=query_request(), page_token="0;DROP", limits=ConnectorLimits()))

    wrong_source = SourceIdentity(
        source_id="synthetic-postgres",
        engine="postgresql",
        secret_ref="secret://synthetic/postgres",
    )
    with pytest.raises(ConnectorError) as wrong_engine:
        run(adapter.read_page(wrong_source, scope=SCOPE, source_revision=SOURCE_REVISION,
                              query=query_request(), page_token=None, limits=ConnectorLimits()))
    assert wrong_engine.value.code is ConnectorErrorCode.INVALID_REQUEST


def test_driver_errors_map_to_sanitized_stable_codes() -> None:
    session = FakeSession()
    session.failure = FailureKind.PERMISSION
    with pytest.raises(ConnectorError) as failure:
        run(make_adapter(session).read_page(source(), scope=SCOPE, source_revision=SOURCE_REVISION,
                                            query=query_request(), page_token=None, limits=ConnectorLimits()))

    assert failure.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert "synthetic" not in str(failure.value)
    assert session.closed


def test_timeout_and_caller_cancellation_cancel_and_close_session() -> None:
    timed = FakeSession()
    timed.block = True
    with pytest.raises(ConnectorError) as timeout:
        run(
            make_adapter(timed).read_page(
                source(),
                scope=SCOPE,
                source_revision=SOURCE_REVISION,
                query=query_request(),
                page_token=None,
                limits=ConnectorLimits(deadline_seconds=0.01),
            )
        )
    assert timeout.value.code is ConnectorErrorCode.DEADLINE_EXCEEDED
    assert timed.cancelled and timed.closed

    cancelled = FakeSession()
    cancelled.block = True
    adapter = make_adapter(cancelled)

    async def cancel_request() -> None:
        task = asyncio.create_task(
            adapter.read_page(source(), scope=SCOPE, source_revision=SOURCE_REVISION,
                              query=query_request(), page_token=None, limits=ConnectorLimits())
        )
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    run(cancel_request())
    assert cancelled.cancelled and cancelled.closed


def test_pool_configuration_is_bounded_and_passed_to_provider() -> None:
    pool = PoolConfig(max_concurrency=3, pool_size=2, max_overflow=1, acquire_timeout_seconds=1)
    session = FakeSession([{"order_id": 1, "amount": 5}])
    provider = FakeSessions(session)
    adapter = SqlServerAdapter(
        sessions=provider,
        allowed_objects={("sales", "orders"): frozenset({"order_id", "amount", "region"})},
        primary_keys={("sales", "orders"): "order_id"},
        pool=pool,
    )

    run(adapter.read_page(source(), scope=SCOPE, source_revision=SOURCE_REVISION,
                          query=query_request(), page_token=None, limits=ConnectorLimits()))

    assert provider.pool == pool
    assert provider.acquire_timeout == 1


def test_discovery_reads_metadata_only_for_allowlisted_objects() -> None:
    session = FakeSession(
        [{
            "schema_name": "sales", "object_name": "orders", "object_type": "table",
            "column_name": "order_id", "native_type": "int", "nullable": False,
            "ordinal_position": 1,
        }]
    )
    adapter = make_adapter(
        session,
        allowed_discovery_objects=frozenset({("sales", "orders")}),
    )

    metadata = run(
        adapter.read_page(
            source(), scope=SCOPE, source_revision=SOURCE_REVISION,
            query=MetadataDiscoveryRequest(schema_name="sales", object_name="orders"),
            page_token=None, limits=ConnectorLimits()
        )
    )

    assert metadata.row_count == 1
    assert "sys.columns" in session.statement
    assert "SELECT TOP (?)" in session.statement
    assert session.parameters == (1001, "sales", "orders", 0)
    assert session.max_result_bytes == 10 * 1024 * 1024
    assert metadata.rows[0]["logical_type"] == "integer"
    assert metadata.rows[0]["row_query_supported"] is True

    denied = FakeSession()
    with pytest.raises(ConnectorError):
        run(
            make_adapter(denied).read_page(
                source(), scope=SCOPE, source_revision=SOURCE_REVISION,
                query=MetadataDiscoveryRequest(schema_name="other", object_name="orders"),
                page_token=None, limits=ConnectorLimits()
            )
        )
    assert denied.statement is None


def test_schema_wide_column_discovery_requires_explicit_grant_and_limits_to_tabular_objects() -> None:
    first = FakeSession([{
        "schema_name": "sales", "object_name": "orders_view", "object_type": "view",
        "column_name": "order_id", "native_type": "uniqueidentifier", "nullable": True,
        "ordinal_position": 1,
    }])
    ungranted = make_adapter(first)
    with pytest.raises(ConnectorError) as denied:
        run(ungranted.read_page(
            source(), scope=SCOPE, source_revision=SOURCE_REVISION,
            query=MetadataDiscoveryRequest(schema_name="sales"),
            page_token=None, limits=ConnectorLimits(page_size=1, max_rows=2),
        ))
    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert first.statement is None

    granted = make_adapter(first, allowed_discovery_schemas=frozenset({"sales"}))
    page = run(granted.read_page(
        source(), scope=SCOPE, source_revision=SOURCE_REVISION,
        query=MetadataDiscoveryRequest(schema_name="sales"),
        page_token=None, limits=ConnectorLimits(page_size=1, max_rows=2),
    ))
    assert page.row_count == 1
    assert page.next_page_token is None
    assert page.rows[0]["object_type"] == "view"
    assert page.rows[0]["logical_type"] == "uuid"
    assert page.rows[0]["row_query_supported"] is False
    assert "o.type IN ('U', 'V', 'ET')" in first.statement
    assert "'IF'" not in first.statement


def test_exact_object_metadata_grant_is_independent_of_row_read_allowlist() -> None:
    history = FakeSession([{
        "schema_name": "sales", "object_name": "order_history", "object_type": "table",
        "column_name": "event_id", "native_type": "bigint", "nullable": False,
        "ordinal_position": 1,
    }])
    adapter = make_adapter(
        history,
        allowed_discovery_objects=frozenset({("sales", "order_history")}),
    )
    result = run(adapter.read_page(
        source(),
        scope=SCOPE,
        source_revision=SOURCE_REVISION,
        query=MetadataDiscoveryRequest(schema_name="sales", object_name="order_history"),
        page_token=None,
        limits=ConnectorLimits(),
    ))
    assert result.rows[0]["row_query_supported"] is False
    assert result.rows[0]["object_name"] == "order_history"

    denied_session = FakeSession()
    denied = make_adapter(denied_session)
    with pytest.raises(ConnectorError):
        run(denied.read_page(
            source(),
            scope=SCOPE,
            source_revision=SOURCE_REVISION,
            query=MetadataDiscoveryRequest(schema_name="sales", object_name="customer_history"),
            page_token=None,
            limits=ConnectorLimits(),
        ))
    assert denied_session.statement is None


def test_catalog_discovery_enumerates_only_explicit_grants_with_revision_context():
    session = FakeSession([{
        "schema_name": "sales", "object_name": "orders", "object_type": "table",
    }])
    adapter = make_adapter(session, allowed_discovery_schemas=frozenset({"sales"}))
    result = run(adapter.discover_catalog(
        source(), scope=SCOPE, source_revision=8, request=CatalogRequest(schema_name="sales"),
        page_token=None, limits=ConnectorLimits(),
    ))
    assert result.rows[0]["object_name"] == "orders"
    assert result.rows[0]["row_query_supported"] is True
    assert result.rows[0]["object_id"].startswith("cat2_")
    assert "fields_json" in session.statement
    assert "field_names" not in session.statement
    assert "ROW_NUMBER() OVER (ORDER BY s.name, o.name)" in session.statement
    assert session.parameters[0] <= 1001


def test_catalog_discovery_rejects_ungranted_schema_before_opening_session():
    session = FakeSession()
    adapter = make_adapter(session, allowed_discovery_objects=frozenset({("sales", "orders")}))
    with pytest.raises(ConnectorError) as failure:
        run(adapter.discover_catalog(
            source(), scope=SCOPE, source_revision=SOURCE_REVISION,
            request=CatalogRequest(schema_name="hr"), page_token=None, limits=ConnectorLimits(),
        ))
    assert failure.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert session.statement is None


def test_row_allowlist_does_not_imply_metadata_discovery_grant():
    session = FakeSession()
    adapter = make_adapter(session)
    with pytest.raises(ConnectorError) as failure:
        run(adapter.discover_catalog(
            source(), scope=SCOPE, source_revision=SOURCE_REVISION,
            request=CatalogRequest(schema_name="sales", object_name="orders"),
            page_token=None, limits=ConnectorLimits(),
        ))
    assert failure.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert session.statement is None


def test_catalog_exact_object_lookup_narrows_a_schema_wide_grant():
    session = FakeSession([{"schema_name": "sales", "object_name": "orders", "object_type": "table"}])
    adapter = make_adapter(session, allowed_discovery_schemas=frozenset({"sales"}))
    run(adapter.discover_catalog(
        source(), scope=SCOPE, source_revision=1,
        request=CatalogRequest(schema_name="sales", object_name="orders"),
        page_token=None, limits=ConnectorLimits(),
    ))
    assert "s.name IN" not in session.statement
    assert "og.object_name=o.name" in session.statement


def test_explicit_synonym_catalog_grant_is_reported_as_unsupported():
    session = FakeSession([{
        "schema_name": "sales", "object_name": "legacy_orders", "object_type": "unsupported",
        "fields_json": "[]",
    }])
    adapter = make_adapter(session, allowed_discovery_objects=frozenset({("sales", "legacy_orders")}))
    result = run(adapter.discover_catalog(
        source(), scope=SCOPE, source_revision=1,
        request=CatalogRequest(schema_name="sales", object_name="legacy_orders"),
        page_token=None, limits=ConnectorLimits(),
    ))
    assert result.rows[0]["object_type"] == "unsupported"
    assert "'SN'" in session.statement
    assert "'IF'" not in session.statement and "'TF'" not in session.statement and "'FT'" not in session.statement
