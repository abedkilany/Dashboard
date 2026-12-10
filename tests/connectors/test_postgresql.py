"""Synthetic PostgreSQL adapter regression cases; authored only, NOT_RUN."""

import asyncio
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from pydantic import ValidationError

from dashboard_api.connectors import (
    ConnectorError,
    ConnectorErrorCode,
    ConnectorLimits,
    MetadataDiscoveryRequest,
    PoolConfig,
    SourceIdentity,
)
from dashboard_api.security.tenant_authorization import (
    AuthorizationDenied,
    CredentialAction,
    TenantScope,
)
from dashboard_api.connectors.postgresql import (
    FilterOperator,
    MetadataRequest,
    PostgresConnector,
    RowFilter,
    RowReadRequest,
    TableReadPolicy,
)
from dashboard_api.discovery.catalog import CatalogDiscovery, CatalogRequest, DiscoveryState


SECRET_REF = "secret://synthetic/postgres"
RAW_CONNINFO = "host=synthetic.invalid user=reader password=synthetic-only"
SOURCE = SourceIdentity(source_id="warehouse", engine="postgresql", secret_ref=SECRET_REF)
SCOPE = TenantScope(tenant_id=UUID("00000000-0000-0000-0000-000000000001"), subject="synthetic-user")
COLUMN_NAMES = (
    "schema_name", "object_name", "object_type", "column_name",
    "ordinal_position", "native_type", "nullable",
)


class FakeCredentialAuthorizer:
    def __init__(self, *, allowed: bool = True) -> None:
        self.allowed = allowed
        self.calls: list[tuple[TenantScope, str, str, CredentialAction]] = []

    async def is_authorized(self, *, scope, source_id, secret_ref, action) -> bool:
        self.calls.append((scope, source_id, secret_ref, action))
        return self.allowed


def run(coroutine):
    return asyncio.run(coroutine)


class FakeResolver:
    def __init__(self) -> None:
        self.references: list[tuple[TenantScope, str, int, str]] = []

    async def resolve_for_source(self, *, scope, source_id, source_revision, secret_ref: str) -> str:
        self.references.append((scope, source_id, source_revision, secret_ref))
        return RAW_CONNINFO


class FakeCursor:
    def __init__(self, *, description=(), rows=()) -> None:
        self.description = tuple(SimpleNamespace(name=name) for name in description)
        self.rows = list(rows)
        self.position = 0

    async def fetchmany(self, size: int):
        batch = self.rows[self.position : self.position + size]
        self.position += len(batch)
        return batch


class FakeConnection:
    def __init__(self, rows=(), *, description=COLUMN_NAMES) -> None:
        self.rows = rows
        self.description = description
        self.calls: list[tuple[str, tuple[Any, ...]]] = []
        self.closed = False
        self.cancelled = False

    async def execute(self, query: str, params=()):
        self.calls.append((query, tuple(params)))
        if "FROM pg_catalog.pg_class" in query:
            return FakeCursor(description=self.description, rows=self.rows)
        return FakeCursor()

    async def close(self) -> None:
        self.closed = True

    async def cancel_safe(self, *, timeout: float = 1.0) -> None:
        self.cancelled = True


def make_connector(
    connection: FakeConnection,
    *,
    pool: PoolConfig = PoolConfig(),
    authorizer: FakeCredentialAuthorizer | None = None,
    discovery_schema_grants: frozenset[str] = frozenset({"public"}),
    discovery_objects: frozenset[tuple[str, str]] = frozenset(),
    allowed_tables: dict[tuple[str, str], TableReadPolicy] | None = None,
):
    resolver = FakeResolver()
    connections: list[str] = []

    async def connect(conninfo: str) -> FakeConnection:
        connections.append(conninfo)
        return connection

    authorizer = authorizer or FakeCredentialAuthorizer()
    connector = PostgresConnector(
        secrets=resolver, credential_authorizer=authorizer,
        discovery_schema_grants=discovery_schema_grants,
        discovery_objects=discovery_objects, pool=pool, connect=connect,
        allowed_tables=allowed_tables,
    )
    return connector, resolver, connections


def make_row_connector(
    connection: FakeConnection,
    *,
    authorizer: FakeCredentialAuthorizer | None = None,
):
    resolver = FakeResolver()
    connections: list[str] = []

    async def connect(conninfo: str) -> FakeConnection:
        connections.append(conninfo)
        return connection

    connector = PostgresConnector(
        secrets=resolver,
        credential_authorizer=authorizer or FakeCredentialAuthorizer(),
        allowed_tables={
            ("public", "orders"): TableReadPolicy(
                columns=frozenset({"id", "status", "label"}),
                unique_key=("id",),
            )
        },
        connect=connect,
    )
    return connector, resolver, connections


def test_catalog_discovery_enumerates_only_grants_and_qualifies_revision():
    connection = FakeConnection(
        rows=[("public", "orders", "table", [
            {"name": "order_id", "native_type": "bigint", "nullable": False},
            {"name": "amount", "native_type": "numeric", "nullable": True},
        ])],
        description=("schema_name", "object_name", "object_type", "fields"),
    )
    connector, resolver, _ = make_connector(connection, discovery_schema_grants=frozenset({"public"}))
    result = run(connector.discover_catalog(
        SOURCE, scope=SCOPE, source_revision=9, request=CatalogRequest(schema_name="public"),
        page_token=None, limits=ConnectorLimits(),
    ))
    assert result.rows[0]["object_name"] == "orders"
    assert result.rows[0]["object_id"].startswith("cat2_")
    assert result.rows[0]["fields"][0]["name"] == "order_id"
    assert result.rows[0]["fields"][0]["native_type"] == "bigint"
    assert resolver.references[0][2] == 9
    assert any("ORDER BY n.nspname,c.relname" in sql for sql, _ in connection.calls)


def test_catalog_discovery_denies_ungranted_scope_before_connection():
    connection = FakeConnection(description=("schema_name", "object_name", "object_type", "fields"))
    connector, _, connections = make_connector(connection, discovery_schema_grants=frozenset())
    with pytest.raises(ConnectorError) as failure:
        run(connector.discover_catalog(
            SOURCE, scope=SCOPE, source_revision=1, request=CatalogRequest(schema_name="secret"),
            page_token=None, limits=ConnectorLimits(),
        ))
    assert failure.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert connections == []


def test_row_allowlist_does_not_imply_metadata_discovery_grant():
    connection = FakeConnection(description=("schema_name", "object_name", "object_type", "fields"))
    connector, _, connections = make_connector(
        connection, discovery_schema_grants=frozenset(),
        allowed_tables={("public", "orders"): TableReadPolicy(columns=frozenset({"id"}), unique_key=("id",))},
    )
    with pytest.raises(ConnectorError) as failure:
        run(connector.discover_catalog(
            SOURCE, scope=SCOPE, source_revision=1,
            request=CatalogRequest(schema_name="public", object_name="orders"),
            page_token=None, limits=ConnectorLimits(),
        ))
    assert failure.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert connections == []


def test_catalog_exact_object_lookup_narrows_a_schema_wide_grant():
    connection = FakeConnection(description=("schema_name", "object_name", "object_type", "fields"))
    connector, _, _ = make_connector(connection, discovery_schema_grants=frozenset({"public"}))
    run(connector.discover_catalog(
        SOURCE, scope=SCOPE, source_revision=1,
        request=CatalogRequest(schema_name="public", object_name="orders"),
        page_token=None, limits=ConnectorLimits(),
    ))
    query = next(sql for sql, _ in connection.calls if "FROM pg_catalog.pg_class" in sql)
    assert "n.nspname = ANY" not in query
    assert "c.relname" in query


def test_exact_granted_sequence_is_reported_as_unsupported_not_absent():
    connection = FakeConnection(
        rows=[("public", "orders_seq", "unsupported", [])],
        description=("schema_name", "object_name", "object_type", "fields"),
    )
    connector, _, _ = make_connector(
        connection, discovery_schema_grants=frozenset(),
        discovery_objects=frozenset({("public", "orders_seq")}),
    )
    page = run(CatalogDiscovery(connector).page(
        SOURCE, scope=SCOPE, source_revision=1,
        request=CatalogRequest(schema_name="public", object_name="orders_seq"),
    ))
    assert page.state is DiscoveryState.UNSUPPORTED
    assert page.items[0].object_type.value == "unsupported"
    query = next(sql for sql, _ in connection.calls if "FROM pg_catalog.pg_class" in sql)
    assert "'S'" in query


def test_catalog_discovery_continuation_is_strictly_bounded():
    connection = FakeConnection(description=("schema_name", "object_name", "object_type", "fields"))
    connector, _, _ = make_connector(connection)
    with pytest.raises(ConnectorError):
        run(connector.discover_catalog(
            SOURCE, scope=SCOPE, source_revision=1, request=CatalogRequest(schema_name="public"),
            page_token="999999999999999999999999999", limits=ConnectorLimits(),
        ))


def read_page(connector, source=SOURCE, *, scope=SCOPE, source_revision=1, **kwargs):
    return connector.read_page(
        source, scope=scope, source_revision=source_revision, **kwargs
    )


def test_read_context_and_forged_limits_fail_before_authorization_or_connect() -> None:
    connector, resolver, connections = make_connector(FakeConnection())

    with pytest.raises(ConnectorError) as missing_scope:
        run(
            read_page(
                connector, scope=None, query=MetadataRequest(), page_token=None,
                limits=ConnectorLimits(),
            )
        )
    assert missing_scope.value.code is ConnectorErrorCode.PERMISSION_DENIED

    forged = ConnectorLimits.model_construct(
        deadline_seconds=10.0,
        max_rows=10_001,
        max_result_bytes=10 * 1024 * 1024,
        page_size=1_000,
    )
    with pytest.raises(ConnectorError) as over_limit:
        run(
            read_page(
                connector, query=MetadataRequest(), page_token=None, limits=forged,
            )
        )
    assert over_limit.value.code is ConnectorErrorCode.INVALID_REQUEST
    assert resolver.references == []
    assert connections == []


def test_postgres_metadata_read_is_read_only_parameterized_and_capped() -> None:
    connection = FakeConnection(rows=[("public", "orders", "table", "id", 1, "integer", False)])
    connector, resolver, connections = make_connector(connection)

    result = run(
        read_page(connector,
            SOURCE,
            query=MetadataDiscoveryRequest(schema_name="public", object_name="orders"),
            page_token=None,
            limits=ConnectorLimits(page_size=25),
        )
    )

    assert result.row_count == 1
    assert result.rows[0]["object_name"] == "orders"
    assert result.rows[0]["column_name"] == "id"
    assert result.rows[0]["ordinal_position"] == 1
    assert result.rows[0]["native_type"] == "integer"
    assert result.rows[0]["logical_type"] == "integer"
    assert result.rows[0]["nullable"] is False
    assert result.rows[0]["object_type"] == "table"
    assert result.rows[0]["row_query_supported"] is False
    assert result.next_page_token is None
    assert resolver.references == [(SCOPE, "warehouse", 1, SECRET_REF)]
    assert connections == [RAW_CONNINFO]
    assert connection.calls[0][0] == "SET TRANSACTION READ ONLY"
    metadata_sql, values = connection.calls[-1]
    assert "pg_catalog.pg_attribute" in metadata_sql
    assert "orders" not in metadata_sql
    assert "%s IS NULL" not in metadata_sql
    assert values == ("public", "orders", 26, 0)
    assert connection.closed


def test_structured_row_read_binds_filter_values_and_orders_by_unique_key() -> None:
    selected_rows = [(7, "synthetic result")]

    class RowConnection(FakeConnection):
        async def execute(self, query: str, params=()):
            self.calls.append((query, tuple(params)))
            if query.startswith('SELECT "id", "label"'):
                return FakeCursor(description=("id", "label"), rows=selected_rows)
            return FakeCursor()

    connection = RowConnection()
    connector, _, _ = make_row_connector(connection)
    malicious_literal = "x' OR TRUE; DROP TABLE orders; --"
    result = run(
        read_page(connector, 
            SOURCE,
            query=RowReadRequest(
                schema_name="public",
                table_name="orders",
                columns=("id", "label"),
                filters=(RowFilter(column="status", operator=FilterOperator.EQ, value=malicious_literal),),
            ),
            page_token=None,
            limits=ConnectorLimits(page_size=2),
        )
    )

    sql, params = connection.calls[-1]
    assert result.rows == ({"id": 7, "label": "synthetic result"},)
    assert connection.calls[0][0] == "SET TRANSACTION READ ONLY"
    assert 'FROM "public"."orders"' in sql
    assert 'ORDER BY "id" LIMIT %s OFFSET %s' in sql
    assert malicious_literal not in sql
    assert params == (malicious_literal, 3, 0)


@pytest.mark.parametrize(
    "query",
    [
        "SELECT * FROM orders; DROP TABLE orders",
        RowReadRequest(table_name="unlisted", columns=("id",)),
        RowReadRequest(table_name="orders", columns=("unlisted",)),
        RowReadRequest(
            table_name="orders",
            columns=("id",),
            filters=(RowFilter(column="secret_field", operator=FilterOperator.EQ, value="open"),),
        ),
    ],
)
def test_row_reads_reject_raw_sql_unlisted_objects_columns_and_filters(query) -> None:
    connection = FakeConnection()
    connector, resolver, connections = make_row_connector(connection)

    with pytest.raises(ConnectorError) as failure:
        run(read_page(connector, SOURCE, query=query, page_token=None, limits=ConnectorLimits()))

    assert failure.value.code in {
        ConnectorErrorCode.INVALID_REQUEST,
        ConnectorErrorCode.UNSUPPORTED_CAPABILITY,
    }
    assert resolver.references == []
    assert connections == []


def test_row_query_builder_rejects_unlisted_or_injected_operator() -> None:
    with pytest.raises(ValidationError):
        RowFilter(column="status", operator="= %s OR 1=1 --", value="open")
    connection = FakeConnection()
    connector, resolver, connections = make_row_connector(connection)
    injected = RowReadRequest(table_name="orders; DROP TABLE x", columns=("id",))
    with pytest.raises(ConnectorError) as failure:
        run(read_page(
            connector,
            SOURCE,
            query=injected,
            page_token=None,
            limits=ConnectorLimits(),
        ))

    assert failure.value.code is ConnectorErrorCode.INVALID_REQUEST
    assert resolver.references == []
    assert connections == []


def test_reserved_and_mixed_case_identifiers_are_quoted_after_allowlist() -> None:
    class QuotedIdentifierConnection(FakeConnection):
        async def execute(self, query: str, params=()):
            self.calls.append((query, tuple(params)))
            if query.startswith('SELECT "row_id", "MixedCase"'):
                return FakeCursor(description=("row_id", "MixedCase"), rows=[(1, "synthetic")])
            return FakeCursor()

    connection = QuotedIdentifierConnection()
    resolver = FakeResolver()

    async def connect(conninfo: str) -> QuotedIdentifierConnection:
        return connection

    connector = PostgresConnector(
        secrets=resolver,
        credential_authorizer=FakeCredentialAuthorizer(),
        allowed_tables={
            ("public", "select"): TableReadPolicy(
                columns=frozenset({"row_id", "MixedCase"}),
                unique_key=("row_id",),
            )
        },
        connect=connect,
    )
    result = run(
        read_page(connector, 
            SOURCE,
            query=RowReadRequest(table_name="select", columns=("row_id", "MixedCase")),
            page_token=None,
            limits=ConnectorLimits(),
        )
    )

    statement = connection.calls[-1][0]
    assert result.row_count == 1
    assert 'FROM "public"."select"' in statement
    assert 'ORDER BY "row_id"' in statement


def test_row_result_pagination_respects_page_and_total_row_caps() -> None:
    rows = [(1, "a"), (2, "b"), (3, "c")]

    class RowConnection(FakeConnection):
        async def execute(self, query: str, params=()):
            self.calls.append((query, tuple(params)))
            if query.startswith('SELECT "id", "label"'):
                fetch_count, offset = params
                return FakeCursor(
                    description=("id", "label"),
                    rows=rows[offset : offset + fetch_count],
                )
            return FakeCursor()

    connection = RowConnection()
    connector, _, _ = make_row_connector(connection)
    request = RowReadRequest(table_name="orders", columns=("id", "label"))

    first = run(
        read_page(connector, 
            SOURCE,
            query=request,
            page_token=None,
            limits=ConnectorLimits(page_size=2, max_rows=3),
        )
    )
    assert first.row_count == 2
    assert first.next_page_token == "2"
    assert connection.calls[-1][1] == (3, 0)

    second = run(
        read_page(connector, 
            SOURCE,
            query=request,
            page_token=first.next_page_token,
            limits=ConnectorLimits(page_size=2, max_rows=3),
        )
    )
    assert second.row_count == 1
    assert second.next_page_token is None
    assert connection.calls[-1][1] == (2, 2)


def test_global_row_ceiling_detects_one_extra_row_without_silent_truncation() -> None:
    rows = [(1, "a"), (2, "b"), (3, "c")]

    class RowConnection(FakeConnection):
        async def execute(self, query: str, params=()):
            self.calls.append((query, tuple(params)))
            if query.startswith('SELECT "id", "label"'):
                return FakeCursor(description=("id", "label"), rows=rows)
            return FakeCursor()

    connector, _, _ = make_row_connector(RowConnection())
    request = RowReadRequest(table_name="orders", columns=("id", "label"))

    with pytest.raises(ConnectorError) as too_many:
        run(
            read_page(connector, 
                SOURCE,
                query=request,
                page_token=None,
                limits=ConnectorLimits(page_size=2, max_rows=2),
            )
        )

    assert too_many.value.code is ConnectorErrorCode.RESULT_LIMIT_EXCEEDED


def test_pagination_is_bounded_to_global_row_ceiling() -> None:
    rows = [("public", "t", "table", f"c{i}", i + 1, "text", True) for i in range(4)]

    class PaginatedMetadataConnection(FakeConnection):
        async def execute(self, query: str, params=()):
            self.calls.append((query, tuple(params)))
            if "FROM pg_catalog.pg_class" in query:
                schema_grant, fetch_count, offset = params
                assert schema_grant == "public"
                return FakeCursor(
                    description=COLUMN_NAMES,
                    rows=rows[offset : offset + fetch_count],
                )
            return FakeCursor()

    connection = PaginatedMetadataConnection(rows=rows)
    connector, _, _ = make_connector(connection)

    result = run(
        read_page(connector, 
            SOURCE,
            query=MetadataRequest(),
            page_token="2",
            limits=ConnectorLimits(max_rows=4, page_size=2),
        )
    )

    assert result.row_count == 2
    assert result.next_page_token is None
    assert connection.calls[-1][1][-2:] == (3, 2)


@pytest.mark.parametrize(
    ("query", "page_token", "code"),
    [
        ("select * from users", None, ConnectorErrorCode.INVALID_REQUEST),
        ({"schema_name": "public; DROP TABLE x"}, None, ConnectorErrorCode.INVALID_REQUEST),
        (MetadataRequest(), "-1", ConnectorErrorCode.INVALID_REQUEST),
        (MetadataRequest(), "10000", ConnectorErrorCode.RESULT_LIMIT_EXCEEDED),
        (MetadataRequest(schema_name="private"), None, ConnectorErrorCode.UNSUPPORTED_CAPABILITY),
    ],
)
def test_invalid_or_disallowed_metadata_requests_fail_before_connection(
    query, page_token, code
) -> None:
    connection = FakeConnection()
    connector, resolver, connections = make_connector(connection)

    with pytest.raises(ConnectorError) as failure:
        run(
            read_page(connector, 
                SOURCE,
                query=query,
                page_token=page_token,
                limits=ConnectorLimits(),
            )
        )

    assert failure.value.code is code
    assert resolver.references == []
    assert connections == []


def test_metadata_schema_discovery_requires_an_explicit_schema_grant() -> None:
    connection = FakeConnection()
    connector, resolver, connections = make_connector(
        connection, discovery_schema_grants=frozenset(),
    )

    with pytest.raises(ConnectorError) as denied:
        run(read_page(connector, query=MetadataRequest(schema_name="public"), page_token=None, limits=ConnectorLimits()))

    assert denied.value.code is ConnectorErrorCode.UNSUPPORTED_CAPABILITY
    assert resolver.references == []
    assert connections == []


def test_metadata_object_allowlist_permits_only_exact_discovery_objects() -> None:
    connection = FakeConnection(rows=[("public", "orders", "view", "id", 1, "integer", True)])
    connector, resolver, connections = make_connector(
        connection,
        discovery_schema_grants=frozenset(),
        discovery_objects=frozenset({("public", "orders")}),
    )

    result = run(read_page(
        connector, query=MetadataRequest(schema_name="public", object_name="orders"),
        page_token=None, limits=ConnectorLimits(),
    ))
    assert result.rows[0]["object_type"] == "view"
    assert result.rows[0]["row_query_supported"] is False

    denied_connection = FakeConnection()
    denied_connector, denied_resolver, denied_opens = make_connector(
        denied_connection,
        discovery_schema_grants=frozenset(),
        discovery_objects=frozenset({("public", "orders")}),
    )
    with pytest.raises(ConnectorError) as denied:
        run(read_page(
            denied_connector, query=MetadataRequest(schema_name="public", object_name="payroll"),
            page_token=None, limits=ConnectorLimits(),
        ))
    assert denied.value.code is ConnectorErrorCode.UNSUPPORTED_CAPABILITY
    assert denied_resolver.references == []
    assert denied_opens == []
    assert resolver.references == [(SCOPE, "warehouse", 1, SECRET_REF)]
    assert connections == [RAW_CONNINFO]


def test_wrong_engine_is_unsupported_and_no_connection_is_opened() -> None:
    connection = FakeConnection()
    connector, resolver, connections = make_connector(connection)
    other_source = SourceIdentity(source_id="warehouse", engine="sqlserver", secret_ref=SECRET_REF)

    with pytest.raises(ConnectorError) as failure:
        run(read_page(connector, other_source, query=MetadataRequest(), page_token=None, limits=ConnectorLimits()))

    assert failure.value.code is ConnectorErrorCode.UNSUPPORTED_CAPABILITY
    assert resolver.references == []
    assert connections == []


def test_secret_references_are_resolved_per_source_without_cross_source_reuse() -> None:
    first = SourceIdentity(
        source_id="synthetic-source-a",
        engine="postgresql",
        secret_ref="secret://synthetic/source-a",
    )
    second = SourceIdentity(
        source_id="synthetic-source-b",
        engine="postgresql",
        secret_ref="secret://synthetic/source-b",
    )

    class MappedResolver:
        references: list[tuple[TenantScope, str, int, str]] = []

        async def resolve_for_source(self, *, scope, source_id, source_revision, secret_ref: str) -> str:
            self.references.append((scope, source_id, source_revision, secret_ref))
            return {
                first.secret_ref: "host=synthetic-a password=fixture-a",
                second.secret_ref: "host=synthetic-b password=fixture-b",
            }[secret_ref]

    resolver = MappedResolver()
    opened: list[str] = []
    connections: dict[str, FakeConnection] = {}

    async def connect(conninfo: str) -> FakeConnection:
        opened.append(conninfo)
        connection = FakeConnection()
        connections[conninfo] = connection
        return connection

    connector = PostgresConnector(
        secrets=resolver, credential_authorizer=FakeCredentialAuthorizer(),
        discovery_schema_grants=frozenset({"public"}), connect=connect,
    )

    async def read_both() -> None:
        for source in (first, second):
            await read_page(connector, 
                source,
                query=MetadataRequest(),
                page_token=None,
                limits=ConnectorLimits(),
            )

    run(read_both())
    assert resolver.references == [
        (SCOPE, first.source_id, 1, first.secret_ref),
        (SCOPE, second.source_id, 1, second.secret_ref),
    ]
    assert opened == [
        "host=synthetic-a password=fixture-a",
        "host=synthetic-b password=fixture-b",
    ]
    assert all(connection.closed for connection in connections.values())


def test_foreign_or_revoked_tenant_scope_is_denied_before_secret_resolution_and_connect() -> None:
    foreign_scope = TenantScope(
        tenant_id=UUID("00000000-0000-0000-0000-000000000002"),
        subject="synthetic-user",
    )
    authorizer = FakeCredentialAuthorizer(allowed=False)
    connection = FakeConnection()
    connector, resolver, connections = make_connector(connection, authorizer=authorizer)

    with pytest.raises(ConnectorError) as denied:
        run(read_page(
            connector,
            SOURCE,
            scope=foreign_scope,
            query=MetadataRequest(object_name="orders"),
            page_token=None,
            limits=ConnectorLimits(),
        ))

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    # Same source ID/reference in another tenant never establishes ownership.
    assert authorizer.calls == [(foreign_scope, SOURCE.source_id, SECRET_REF, CredentialAction.RESOLVE)]
    assert resolver.references == []
    assert connections == []


def test_unauthorized_row_request_is_denied_before_allowlist_details() -> None:
    authorizer = FakeCredentialAuthorizer(allowed=False)
    connection = FakeConnection()
    connector, resolver, connections = make_row_connector(connection, authorizer=authorizer)

    with pytest.raises(ConnectorError) as denied:
        run(read_page(
            connector,
            SOURCE,
            query=RowReadRequest(table_name="private_table", columns=("secret",)),
            page_token=None,
            limits=ConnectorLimits(),
        ))

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert len(authorizer.calls) == 1
    assert resolver.references == []
    assert connections == []


def test_unauthorized_catalog_request_is_denied_before_grant_details() -> None:
    authorizer = FakeCredentialAuthorizer(allowed=False)
    connection = FakeConnection()
    connector, resolver, connections = make_connector(
        connection,
        authorizer=authorizer,
        discovery_schema_grants=frozenset(),
    )

    with pytest.raises(ConnectorError) as denied:
        run(connector.discover_catalog(
            SOURCE,
            scope=SCOPE,
            source_revision=1,
            request=CatalogRequest(schema_name="private_schema"),
            page_token=None,
            limits=ConnectorLimits(),
        ))

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert len(authorizer.calls) == 1
    assert resolver.references == []
    assert connections == []


def test_stale_source_revision_is_rechecked_atomically_before_connect() -> None:
    class StaleRevisionResolver(FakeResolver):
        async def resolve_for_source(self, *, scope, source_id, source_revision, secret_ref: str) -> str:
            self.references.append((scope, source_id, source_revision, secret_ref))
            raise AuthorizationDenied("source revision is stale")

    resolver = StaleRevisionResolver()
    opened: list[str] = []

    async def connect(conninfo: str) -> FakeConnection:
        opened.append(conninfo)
        return FakeConnection()

    connector = PostgresConnector(
        secrets=resolver,
        credential_authorizer=FakeCredentialAuthorizer(),
        discovery_schema_grants=frozenset({"public"}),
        connect=connect,
    )
    with pytest.raises(ConnectorError) as denied:
        run(read_page(
            connector, SOURCE, source_revision=4,
            query=MetadataRequest(object_name="orders"),
            page_token=None, limits=ConnectorLimits(),
        ))

    assert denied.value.code is ConnectorErrorCode.PERMISSION_DENIED
    assert resolver.references == [(SCOPE, SOURCE.source_id, 4, SECRET_REF)]
    assert opened == []


def test_secret_resolution_failure_has_stable_error_without_secret_diagnostics() -> None:
    credential_string = "postgresql://synthetic-user:synthetic-password@fixture.invalid/db"

    class FailingResolver:
        async def resolve_for_source(self, *, scope, source_id, source_revision, secret_ref: str) -> str:
            raise RuntimeError(credential_string)

    opened: list[str] = []

    async def connect(conninfo: str) -> FakeConnection:
        opened.append(conninfo)
        return FakeConnection()

    connector = PostgresConnector(
        secrets=FailingResolver(), credential_authorizer=FakeCredentialAuthorizer(),
        discovery_schema_grants=frozenset({"public"}), connect=connect,
    )
    with pytest.raises(ConnectorError) as failure:
        run(
            read_page(connector, 
                SOURCE,
                query=MetadataRequest(),
                page_token=None,
                limits=ConnectorLimits(),
            )
        )

    assert failure.value.code is ConnectorErrorCode.INTERNAL
    assert credential_string not in str(failure.value)
    assert opened == []


def test_result_byte_limit_fails_closed_and_connection_is_closed() -> None:
    connection = FakeConnection(
        rows=[("public", "t", "table", "column-with-long-name", 1, "text", False)]
    )
    connector, _, _ = make_connector(connection)

    with pytest.raises(ConnectorError) as failure:
        run(
            read_page(connector, 
                SOURCE,
                query=MetadataRequest(),
                page_token=None,
                limits=ConnectorLimits(max_result_bytes=10),
            )
        )

    assert failure.value.code is ConnectorErrorCode.RESULT_LIMIT_EXCEEDED
    assert connection.closed


def test_deadline_expires_while_resolving_secret_with_stable_code() -> None:
    class DelayedResolver(FakeResolver):
        async def resolve_for_source(self, *, scope, source_id, source_revision, secret_ref: str) -> str:
            await asyncio.Event().wait()

    connection = FakeConnection()
    connections: list[str] = []

    async def connect(conninfo: str) -> FakeConnection:
        connections.append(conninfo)
        return connection

    connector = PostgresConnector(
        secrets=DelayedResolver(), credential_authorizer=FakeCredentialAuthorizer(),
        discovery_schema_grants=frozenset({"public"}), connect=connect,
    )

    with pytest.raises(ConnectorError) as failure:
        run(
            read_page(connector, 
                SOURCE,
                query=MetadataRequest(),
                page_token=None,
                limits=ConnectorLimits(deadline_seconds=0.01),
            )
        )

    assert failure.value.code is ConnectorErrorCode.DEADLINE_EXCEEDED
    assert connections == []


@pytest.mark.parametrize(
    ("sqlstate", "expected_code"),
    [
        ("42501", ConnectorErrorCode.PERMISSION_DENIED),
        ("42703", ConnectorErrorCode.SCHEMA_CHANGED),
    ],
)
def test_driver_failures_are_stably_mapped_without_raw_diagnostics(sqlstate, expected_code) -> None:
    class DriverFailure(Exception):
        def __init__(self) -> None:
            self.sqlstate = sqlstate

        def __str__(self) -> str:
            return "synthetic private diagnostic"

    class FailingConnection(FakeConnection):
        async def execute(self, query: str, params=()):
            self.calls.append((query, tuple(params)))
            if query == "SET TRANSACTION READ ONLY":
                raise DriverFailure()
            return FakeCursor()

    connection = FailingConnection()
    connector, _, _ = make_connector(connection)

    with pytest.raises(ConnectorError) as failure:
        run(read_page(connector, SOURCE, query=MetadataRequest(), page_token=None, limits=ConnectorLimits()))

    assert failure.value.code is expected_code
    assert "private diagnostic" not in str(failure.value)
    assert connection.closed


def test_cancellation_cancels_driver_work_and_closes_connection() -> None:
    class BlockingConnection(FakeConnection):
        async def execute(self, query: str, params=()):
            self.calls.append((query, tuple(params)))
            if query == "SET TRANSACTION READ ONLY":
                await asyncio.Event().wait()
            return FakeCursor()

    connection = BlockingConnection()
    connector, _, _ = make_connector(connection)

    async def cancel_read() -> None:
        task = asyncio.create_task(
            read_page(connector, 
                SOURCE,
                query=MetadataRequest(),
                page_token=None,
                limits=ConnectorLimits(),
            )
        )
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    run(cancel_read())
    assert connection.cancelled
    assert connection.closed


def test_effective_connection_concurrency_obeys_pool_bound() -> None:
    async def exercise() -> None:
        started = asyncio.Event()
        release = asyncio.Event()
        opened: list[FakeConnection] = []

        class GatedConnection(FakeConnection):
            async def execute(self, query: str, params=()):
                self.calls.append((query, tuple(params)))
                if query == "SET TRANSACTION READ ONLY":
                    started.set()
                    await release.wait()
                if "FROM pg_catalog.pg_class" in query:
                    return FakeCursor(description=COLUMN_NAMES, rows=[])
                return FakeCursor()

        async def connect(conninfo: str) -> GatedConnection:
            connection = GatedConnection()
            opened.append(connection)
            return connection

        connector = PostgresConnector(
            secrets=FakeResolver(),
            credential_authorizer=FakeCredentialAuthorizer(),
            discovery_schema_grants=frozenset({"public"}),
            pool=PoolConfig(max_concurrency=8, pool_size=1, max_overflow=0),
            connect=connect,
        )
        limits = ConnectorLimits()
        first = asyncio.create_task(
            read_page(connector, SOURCE, query=MetadataRequest(), page_token=None, limits=limits)
        )
        await started.wait()
        second = asyncio.create_task(
            read_page(connector, SOURCE, query=MetadataRequest(), page_token=None, limits=limits)
        )
        await asyncio.sleep(0)
        assert len(opened) == 1
        release.set()
        await asyncio.gather(first, second)
        assert len(opened) == 2
        assert all(connection.closed for connection in opened)

    run(exercise())


def test_capability_declaration_is_explicit_about_supported_operations() -> None:
    connector, _, _ = make_connector(FakeConnection())

    assert connector.capabilities.read_only
    assert connector.capabilities.query
    assert connector.capabilities.pagination
    assert connector.capabilities.cancellation
    assert connector.capabilities.discovery
    assert not connector.capabilities.incremental_sync
