"""Read-only PostgreSQL metadata and bounded row adapter."""

from __future__ import annotations

import asyncio
import json
import math
import re
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .capabilities import ConnectorCapabilities
from .contract import (
    CONNECTOR_CONTRACT_VERSION,
    ConnectorRequest,
    ConnectorError,
    ConnectorErrorCode,
    ConnectorOperation,
    MetadataColumn,
    MetadataDiscoveryRequest,
    MetadataLogicalType,
    OperationResult,
    SourceIdentity,
    validate_result,
    validate_read_context,
)
from .limits import ConnectorLimits, PoolConfig, validate_connector_limits
from dashboard_api.security.tenant_authorization import (
    AuthorizationDenied,
    AuthorizedSecretResolver,
    CredentialAction,
    CredentialReferenceAuthorizer,
    TenantScope,
)
from dashboard_api.discovery.catalog_contract import CatalogRequest, catalog_identity, decode_catalog_token, encode_catalog_token, field_identity

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]{0,62}$")
_METADATA_COLUMNS = """\
SELECT n.nspname AS schema_name, c.relname AS object_name,
       CASE c.relkind
         WHEN 'r' THEN 'table'
         WHEN 'p' THEN 'table'
         WHEN 'v' THEN 'view'
         WHEN 'm' THEN 'materialized_view'
         WHEN 'f' THEN 'foreign_table'
         ELSE 'unsupported'
       END AS object_type,
       a.attname AS column_name, a.attnum AS ordinal_position,
       pg_catalog.format_type(a.atttypid, a.atttypmod) AS native_type,
       NOT a.attnotnull AS nullable
FROM pg_catalog.pg_class AS c
JOIN pg_catalog.pg_namespace AS n ON n.oid = c.relnamespace
JOIN pg_catalog.pg_attribute AS a ON a.attrelid = c.oid
WHERE n.nspname = %s
  AND c.relkind IN ('r', 'p', 'v', 'm', 'f')
  AND a.attnum > 0 AND NOT a.attisdropped
"""
_METADATA_SCHEMA_SQL = (
    _METADATA_COLUMNS + "ORDER BY n.nspname, c.relname, a.attnum LIMIT %s OFFSET %s"
)
_METADATA_OBJECT_SQL = (
    _METADATA_COLUMNS
    + "AND c.relname = %s ORDER BY n.nspname, c.relname, a.attnum LIMIT %s OFFSET %s"
)


def _normalize_postgres_type(native_type: str) -> MetadataLogicalType:
    """Map a native PostgreSQL type spelling to a stable logical type family."""

    normalized = native_type.strip().lower()
    if normalized.endswith("[]"):
        return MetadataLogicalType.ARRAY
    base_type = normalized.split("(", maxsplit=1)[0].strip()
    if base_type in {"bool", "boolean"}:
        return MetadataLogicalType.BOOLEAN
    if base_type in {"smallint", "integer", "bigint", "int2", "int4", "int8", "serial", "bigserial"}:
        return MetadataLogicalType.INTEGER
    if base_type in {"numeric", "decimal", "money"}:
        return MetadataLogicalType.DECIMAL
    if base_type in {"real", "double precision", "float", "float4", "float8"}:
        return MetadataLogicalType.FLOAT
    if base_type in {"text", "character varying", "varchar", "character", "char", "name", "citext"}:
        return MetadataLogicalType.STRING
    if base_type == "bytea":
        return MetadataLogicalType.BINARY
    if base_type == "date":
        return MetadataLogicalType.DATE
    if base_type.startswith("time"):
        return MetadataLogicalType.TIME
    if base_type.startswith("timestamp"):
        return MetadataLogicalType.TIMESTAMP
    if base_type in {"json", "jsonb"}:
        return MetadataLogicalType.JSON
    if base_type == "uuid":
        return MetadataLogicalType.UUID
    return MetadataLogicalType.OTHER


# Preserve the adapter import name while using the exact shared contract model.
MetadataRequest = MetadataDiscoveryRequest


class FilterOperator(StrEnum):
    EQ = "eq"
    NE = "ne"
    LT = "lt"
    LTE = "lte"
    GT = "gt"
    GTE = "gte"
    LIKE = "like"
    IS_NULL = "is_null"
    IS_NOT_NULL = "is_not_null"


_FILTER_SQL = {
    FilterOperator.EQ: "=",
    FilterOperator.NE: "<>",
    FilterOperator.LT: "<",
    FilterOperator.LTE: "<=",
    FilterOperator.GT: ">",
    FilterOperator.GTE: ">=",
    FilterOperator.LIKE: "LIKE",
}


class RowFilter(BaseModel):
    """One allowlisted comparison with a bound parameter value."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    column: str = Field(min_length=1, max_length=63)
    operator: FilterOperator
    value: str | int | float | bool | None = None


class RowReadRequest(ConnectorRequest):
    """Structured SELECT shape. SQL text is never accepted from the caller."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_name: str = Field(default="public", min_length=1, max_length=63)
    table_name: str = Field(min_length=1, max_length=63)
    columns: tuple[str, ...] = Field(min_length=1, max_length=128)
    filters: tuple[RowFilter, ...] = Field(default=(), max_length=32)


@dataclass(frozen=True)
class TableReadPolicy:
    """Server-owned object, column and unique-key allowlist for row reads."""

    columns: frozenset[str]
    unique_key: tuple[str, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "columns", frozenset(self.columns))
        object.__setattr__(self, "unique_key", tuple(self.unique_key))


class AsyncCursor(Protocol):
    description: Sequence[Any] | None

    async def fetchmany(self, size: int) -> Sequence[Sequence[Any]]: ...


class AsyncConnection(Protocol):
    async def execute(self, query: str, params: Sequence[Any] = ()) -> AsyncCursor: ...

    async def close(self) -> None: ...

    async def cancel_safe(self, *, timeout: float = 1.0) -> None: ...


Connect = Callable[[str], Awaitable[AsyncConnection]]


async def _psycopg_connect(conninfo: str) -> AsyncConnection:
    """Load the already-declared psycopg dependency only when a read is requested."""

    from psycopg import AsyncConnection as PsycopgAsyncConnection

    return await PsycopgAsyncConnection.connect(conninfo, autocommit=False)


class PostgresConnector(ConnectorOperation):
    """PostgreSQL metadata/row reader; arbitrary SQL and writes are not exposed."""

    contract_version = CONNECTOR_CONTRACT_VERSION
    capabilities = ConnectorCapabilities(
        read_only=True,
        query=True,
        pagination=True,
        cancellation=True,
        discovery=True,
        incremental_sync=False,
    )

    def __init__(
        self,
        *,
        secrets: AuthorizedSecretResolver,
        credential_authorizer: CredentialReferenceAuthorizer,
        allowed_schemas: frozenset[str] = frozenset({"public"}),
        discovery_schema_grants: frozenset[str] = frozenset(),
        discovery_objects: frozenset[tuple[str, str]] = frozenset(),
        allowed_tables: Mapping[tuple[str, str], TableReadPolicy] | None = None,
        pool: PoolConfig = PoolConfig(),
        connect: Connect = _psycopg_connect,
    ) -> None:
        allowed_schemas = frozenset(allowed_schemas)
        discovery_schema_grants = frozenset(discovery_schema_grants)
        discovery_objects = frozenset(discovery_objects)
        if not allowed_schemas or any(not _IDENTIFIER.fullmatch(item) for item in allowed_schemas):
            raise ValueError("allowed schema names must be non-empty PostgreSQL identifiers")
        table_policies = dict(allowed_tables or {})
        for (schema_name, table_name), policy in table_policies.items():
            if (
                schema_name not in allowed_schemas
                or not _IDENTIFIER.fullmatch(schema_name)
                or not _IDENTIFIER.fullmatch(table_name)
                or not policy.columns
                or any(not _IDENTIFIER.fullmatch(name) for name in policy.columns)
                or not policy.unique_key
                or any(name not in policy.columns for name in policy.unique_key)
            ):
                raise ValueError("table read policies must contain valid allowlisted identifiers")
        if not discovery_schema_grants.issubset(allowed_schemas) or any(
            schema not in allowed_schemas
            or not _IDENTIFIER.fullmatch(schema)
            or not _IDENTIFIER.fullmatch(object_name)
            for schema, object_name in discovery_objects
        ):
            raise ValueError("metadata discovery grants must be valid allowed schemas or objects")
        self._secrets = secrets
        self._credential_authorizer = credential_authorizer
        self._allowed_schemas = allowed_schemas
        self._discovery_schema_grants = discovery_schema_grants
        self._discovery_objects = discovery_objects
        self._allowed_tables = table_policies
        self._connect = connect
        # This adapter opens a connection per operation; the semaphore enforces the
        # configured aggregate connection bound in lieu of a reusable pool.
        effective_limit = min(pool.max_concurrency, pool.pool_size + pool.max_overflow)
        self._concurrency = asyncio.Semaphore(effective_limit)

    async def read_page(
        self,
        source: SourceIdentity,
        *,
        scope: TenantScope,
        source_revision: int,
        query: ConnectorRequest | Mapping[str, Any],
        page_token: str | None,
        limits: ConnectorLimits,
    ) -> OperationResult:
        validate_read_context(source, scope=scope, source_revision=source_revision, engine="postgresql")
        try:
            limits = validate_connector_limits(limits)
        except ValueError:
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
        request = self._parse_request(query)
        table_policy = None
        offset = self._parse_page_token(page_token, limits.max_rows)
        page_rows = min(limits.page_size, limits.max_rows - offset)
        if page_rows <= 0:
            raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)

        deadline = asyncio.get_running_loop().time() + limits.deadline_seconds
        await self._authorize_source(scope=scope, source=source, deadline=deadline)
        # Capability/allowlist checks follow source authorization so they do
        # not reveal which schemas, tables, or columns exist to an ungranted
        # caller. Secret resolution still rechecks the exact source revision.
        if request.schema_name not in self._allowed_schemas:
            raise ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)
        if isinstance(request, MetadataRequest):
            if request.object_name is None:
                if request.schema_name not in self._discovery_schema_grants:
                    raise ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)
            elif (
                request.schema_name not in self._discovery_schema_grants
                and (request.schema_name, request.object_name) not in self._discovery_objects
            ):
                raise ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)
        else:
            table_policy = self._allowed_tables.get((request.schema_name, request.table_name))
            if table_policy is None:
                raise ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)
            self._validate_row_request(request, table_policy)

        try:
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise TimeoutError
            async with asyncio.timeout(remaining):
                async with self._concurrency:
                    try:
                        conninfo = await self._secrets.resolve_for_source(
                            scope=scope,
                            source_id=source.source_id,
                            source_revision=source_revision,
                            secret_ref=source.secret_ref,
                        )
                    except asyncio.CancelledError:
                        raise
                    except AuthorizationDenied:
                        raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED) from None
                    connection = await self._connect(conninfo)
                    try:
                        return await self._read_from_connection(
                            connection,
                            request=request,
                            table_policy=table_policy,
                            offset=offset,
                            page_rows=page_rows,
                            limits=limits,
                        )
                    except asyncio.CancelledError:
                        try:
                            await connection.cancel_safe(timeout=1.0)
                        except Exception:
                            # Preserve cancellation even if the driver's best-effort
                            # cancellation request itself fails; close still follows.
                            pass
                        raise
                    finally:
                        try:
                            await connection.close()
                        except Exception:
                            # Do not replace an active task cancellation with a
                            # cleanup error. Otherwise route it through stable mapping.
                            task = asyncio.current_task()
                            if task is None or task.cancelling() == 0:
                                raise
        except TimeoutError:
            raise ConnectorError(ConnectorErrorCode.DEADLINE_EXCEEDED, retryable=True) from None
        except ConnectorError:
            raise
        except asyncio.CancelledError:
            raise
        except Exception as error:
            raise _map_driver_error(error) from None

    async def discover_catalog(
        self, source: SourceIdentity, *, scope: TenantScope, source_revision: int,
        request: CatalogRequest, page_token: str | None, limits: ConnectorLimits,
    ) -> OperationResult:
        """Enumerate pg_class r/p/v/m/f/S under metadata grants; S is unsupported.

        Indexes, TOAST/internal relations and all other pg_class kinds are
        outside this bounded catalog surface, so absence is relative to it.
        """
        validate_read_context(source, scope=scope, source_revision=source_revision, engine="postgresql")
        try:
            limits = validate_connector_limits(limits)
        except ValueError:
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
        if not isinstance(request, CatalogRequest):
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        schema, name = request.schema_name, request.object_name
        if (schema is None and name is not None) or (schema is not None and not _IDENTIFIER.fullmatch(schema)) or (name is not None and not _IDENTIFIER.fullmatch(name)):
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        deadline = asyncio.get_running_loop().time() + limits.deadline_seconds
        await self._authorize_source(scope=scope, source=source, deadline=deadline)
        object_grants = self._discovery_objects
        if schema is not None:
            schema_granted = schema in self._discovery_schema_grants
            scoped = frozenset((s, o) for s, o in object_grants if s == schema)
            if name is not None:
                if not schema_granted and (schema, name) not in object_grants:
                    raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
                scoped = frozenset({(schema, name)})
                schema_granted = False
            elif not schema_granted and not scoped:
                raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
            schemas = (schema,) if schema_granted else ()
        else:
            schemas, scoped = tuple(sorted(self._discovery_schema_grants)), object_grants
            if not schemas and not scoped:
                raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
        token_context = (str(scope.tenant_id), source.source_id, source_revision, schema, name,
                         tuple(sorted(schemas)), tuple(sorted(scoped)))
        try:
            offset = decode_catalog_token(page_token, max_rows=limits.max_rows, context=token_context)
        except ValueError:
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
        page_rows = min(limits.page_size, limits.max_rows - offset)
        if page_rows <= 0:
            raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
        predicates, params = [], []
        if schemas:
            predicates.append("n.nspname = ANY(%s)")
            params.append(list(schemas))
        if scoped:
            predicates.append("(n.nspname, c.relname) IN (SELECT * FROM unnest(%s::text[], %s::text[]))")
            sorted_grants = sorted(scoped)
            params.extend(([pair[0] for pair in sorted_grants], [pair[1] for pair in sorted_grants]))
        where = " OR ".join(predicates) or "FALSE"
        sql = (
            "SELECT n.nspname AS schema_name,c.relname AS object_name,"
            "CASE c.relkind WHEN 'r' THEN 'table' WHEN 'p' THEN 'table' WHEN 'v' THEN 'view' "
            "WHEN 'm' THEN 'materialized_view' WHEN 'f' THEN 'foreign_table' ELSE 'unsupported' END AS object_type, "
            "COALESCE((SELECT json_agg(json_build_object('name',a.attname,'native_type',"
            "pg_catalog.format_type(a.atttypid,a.atttypmod),'nullable',NOT a.attnotnull) ORDER BY a.attnum) "
            "FROM pg_catalog.pg_attribute a WHERE a.attrelid=c.oid AND a.attnum>0 AND NOT a.attisdropped), '[]'::json) AS fields "
            "FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace "
            f"WHERE ({where}) AND c.relkind IN ('r','p','v','m','f','S') "
            "ORDER BY n.nspname,c.relname LIMIT %s OFFSET %s"
        )
        params.extend((page_rows + 1, offset))
        try:
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                raise TimeoutError
            async with asyncio.timeout(remaining):
                async with self._concurrency:
                    conninfo = await self._secrets.resolve_for_source(
                        scope=scope, source_id=source.source_id, source_revision=source_revision,
                        secret_ref=source.secret_ref)
                    connection = await self._connect(conninfo)
                    try:
                        await connection.execute("SET TRANSACTION READ ONLY")
                        await connection.execute("SELECT set_config('statement_timeout', %s, true)",
                                                 (f"{max(1, int(limits.deadline_seconds * 1000))}ms",))
                        cursor = await connection.execute(sql, params)
                        cols = tuple(item.name for item in (cursor.description or ()))
                        raw = []
                        for _ in range(page_rows + 1):
                            batch = await cursor.fetchmany(1)
                            if not batch:
                                break
                            if len(batch) != 1:
                                raise ConnectorError(ConnectorErrorCode.INTERNAL)
                            raw.append(dict(zip(cols, batch[0], strict=True)))
                        has_more = len(raw) > page_rows
                        values = []
                        for row in raw[:page_rows]:
                            sn, on, ot = str(row["schema_name"]), str(row["object_name"]), str(row["object_type"])
                            field_values = row.get("fields") or ()
                            fields = tuple((str(value["name"]), str(value["native_type"]), bool(value["nullable"]))
                                           for value in field_values)
                            oid, fingerprint = catalog_identity(schema_name=sn, object_name=on, object_type=ot, fields=fields)
                            field_records = tuple({"name": field_name, "native_type": native_type, "nullable": nullable,
                                                   "field_id": field_identity(tenant_id=str(scope.tenant_id), source_id=source.source_id,
                                                                              source_revision=source_revision, object_id=oid, name=field_name)}
                                                  for field_name, native_type, nullable in fields)
                            values.append({"schema_name": sn, "object_name": on, "object_type": ot,
                                           "row_query_supported": (sn, on) in self._allowed_tables,
                                           "object_id": oid, "fingerprint": fingerprint, "fields": field_records})
                        if has_more and offset + len(values) >= limits.max_rows:
                            raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
                        size = len(json.dumps(values, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
                        result = OperationResult(rows=tuple(values), row_count=len(values), result_bytes=size,
                                                 next_page_token=encode_catalog_token(offset=offset + len(values), context=token_context) if has_more else None)
                        validate_result(result, limits)
                        return result
                    except asyncio.CancelledError:
                        try:
                            await connection.cancel_safe(timeout=1.0)
                        except Exception:
                            pass
                        raise
                    finally:
                        await connection.close()
        except TimeoutError:
            raise ConnectorError(ConnectorErrorCode.DEADLINE_EXCEEDED, retryable=True) from None
        except ConnectorError:
            raise
        except asyncio.CancelledError:
            raise
        except Exception as error:
            raise _map_driver_error(error) from None

    async def _read_from_connection(
        self,
        connection: AsyncConnection,
        *,
        request: MetadataRequest | RowReadRequest,
        table_policy: TableReadPolicy | None,
        offset: int,
        page_rows: int,
        limits: ConnectorLimits,
    ) -> OperationResult:
        # A read-only transaction is a defense in depth measure alongside the
        # restricted metadata query shape and the source credential's least privilege.
        await connection.execute("SET TRANSACTION READ ONLY")
        await connection.execute(
            "SELECT set_config('statement_timeout', %s, true)",
            (f"{max(1, int(limits.deadline_seconds * 1000))}ms",),
        )
        # Fetch at most one probe row beyond the global ceiling so the final
        # permitted page can distinguish an exact-size result from a truncated
        # one. The probe row is never returned as successful data.
        fetch_count = page_rows + 1
        if isinstance(request, RowReadRequest):
            assert table_policy is not None
            sql, params = self._build_row_query(
                request=request,
                policy=table_policy,
                fetch_count=fetch_count,
                offset=offset,
            )
            cursor = await connection.execute(sql, params)
            return await self._make_result(
                cursor=cursor,
                fetch_count=fetch_count,
                page_rows=page_rows,
                offset=offset,
                row_ceiling=limits.max_rows,
                limits=limits,
            )
        metadata_sql = _METADATA_SCHEMA_SQL
        metadata_params: tuple[Any, ...] = (request.schema_name, fetch_count, offset)
        if request.object_name is not None:
            metadata_sql = _METADATA_OBJECT_SQL
            metadata_params = (request.schema_name, request.object_name, fetch_count, offset)
        cursor = await connection.execute(metadata_sql, metadata_params)
        return await self._make_result(
            cursor=cursor,
            fetch_count=fetch_count,
            page_rows=page_rows,
            offset=offset,
            row_ceiling=limits.max_rows,
            limits=limits,
            metadata_supported_objects=frozenset(self._allowed_tables),
        )

    async def _authorize_source(
        self, *, scope: TenantScope, source: SourceIdentity, deadline: float
    ) -> None:
        """Bound and check source access before disclosing capability details."""
        remaining = deadline - asyncio.get_running_loop().time()
        if remaining <= 0:
            raise ConnectorError(ConnectorErrorCode.DEADLINE_EXCEEDED, retryable=True)
        try:
            async with asyncio.timeout(remaining):
                async with self._concurrency:
                    authorized = await self._credential_authorizer.is_authorized(
                        scope=scope,
                        source_id=source.source_id,
                        secret_ref=source.secret_ref,
                        action=CredentialAction.RESOLVE,
                    )
        except asyncio.TimeoutError:
            raise ConnectorError(ConnectorErrorCode.DEADLINE_EXCEEDED, retryable=True) from None
        except asyncio.CancelledError:
            raise
        except Exception:
            raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED) from None
        if authorized is not True:
            raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)

    @staticmethod
    async def _make_result(
        *,
        cursor: AsyncCursor,
        fetch_count: int,
        page_rows: int,
        offset: int,
        row_ceiling: int,
        limits: ConnectorLimits,
        metadata_supported_objects: frozenset[tuple[str, str]] | None = None,
    ) -> OperationResult:
        names = tuple(column.name for column in (cursor.description or ()))
        rows: list[dict[str, Any]] = []
        result_bytes = 2  # Empty JSON array delimiters.
        has_more = False
        for _ in range(fetch_count):
            batch = await cursor.fetchmany(1)
            if not batch:
                break
            if len(batch) != 1:
                raise ConnectorError(ConnectorErrorCode.INTERNAL)
            if len(rows) == page_rows:
                has_more = True
                break
            row = dict(zip(names, batch[0], strict=True))
            if metadata_supported_objects is not None:
                row["row_query_supported"] = (
                    row.get("schema_name"), row.get("object_name")
                ) in metadata_supported_objects
                row["logical_type"] = _normalize_postgres_type(str(row.get("native_type", "")))
                row = MetadataColumn.model_validate(row).model_dump()
            serialized_row = json.dumps(row, ensure_ascii=False, separators=(",", ":"), default=str)
            result_bytes += len(serialized_row.encode("utf-8")) + (1 if rows else 0)
            # Stop immediately when the serialized page would cross the byte
            # ceiling instead of buffering the rest of the source result.
            if result_bytes > limits.max_result_bytes:
                raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
            rows.append(row)
        if has_more and offset + len(rows) >= row_ceiling:
            raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
        next_offset = offset + len(rows)
        result = OperationResult(
            rows=tuple(rows),
            row_count=len(rows),
            result_bytes=result_bytes,
            next_page_token=str(next_offset) if has_more and next_offset < limits.max_rows else None,
        )
        validate_result(result, limits)
        return result

    @staticmethod
    def _validate_row_request(request: RowReadRequest, policy: TableReadPolicy) -> None:
        if len(set(request.columns)) != len(request.columns):
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        if any(not _IDENTIFIER.fullmatch(name) or name not in policy.columns for name in request.columns):
            raise ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)
        for predicate in request.filters:
            if not _IDENTIFIER.fullmatch(predicate.column) or predicate.column not in policy.columns:
                raise ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)
            is_null_check = predicate.operator in {FilterOperator.IS_NULL, FilterOperator.IS_NOT_NULL}
            if is_null_check != (predicate.value is None):
                raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
            if isinstance(predicate.value, str) and len(predicate.value) > 4_096:
                raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
            if isinstance(predicate.value, float) and not math.isfinite(predicate.value):
                raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)

    @staticmethod
    def _build_row_query(
        *,
        request: RowReadRequest,
        policy: TableReadPolicy,
        fetch_count: int,
        offset: int,
    ) -> tuple[str, tuple[Any, ...]]:
        selected = ", ".join(_quote_identifier(column) for column in request.columns)
        table = f"{_quote_identifier(request.schema_name)}.{_quote_identifier(request.table_name)}"
        where_clauses: list[str] = []
        params: list[Any] = []
        for predicate in request.filters:
            column = _quote_identifier(predicate.column)
            if predicate.operator in {FilterOperator.IS_NULL, FilterOperator.IS_NOT_NULL}:
                where_clauses.append(
                    f"{column} IS NULL"
                    if predicate.operator is FilterOperator.IS_NULL
                    else f"{column} IS NOT NULL"
                )
            else:
                where_clauses.append(f"{column} {_FILTER_SQL[predicate.operator]} %s")
                params.append(predicate.value)
        where_sql = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        ordering = ", ".join(_quote_identifier(name) for name in policy.unique_key)
        sql = (
            f"SELECT {selected} FROM {table}{where_sql} "
            f"ORDER BY {ordering} LIMIT %s OFFSET %s"
        )
        params.extend((fetch_count, offset))
        return sql, tuple(params)

    @staticmethod
    def _parse_request(
        query: ConnectorRequest | Mapping[str, Any],
    ) -> MetadataRequest | RowReadRequest:
        try:
            if isinstance(query, Mapping):
                request_type = RowReadRequest if "columns" in query else MetadataRequest
                request = request_type.model_validate(query)
            else:
                request = query
            if not isinstance(request, (MetadataRequest, RowReadRequest)):
                raise ValueError
        except (ValidationError, ValueError, TypeError):
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
        if not _IDENTIFIER.fullmatch(request.schema_name):
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        if isinstance(request, MetadataRequest):
            if request.object_name is not None and not _IDENTIFIER.fullmatch(request.object_name):
                raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        elif not _IDENTIFIER.fullmatch(request.table_name):
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        return request

    @staticmethod
    def _parse_page_token(token: str | None, row_ceiling: int) -> int:
        if token is None:
            return 0
        if not token.isascii() or not token.isdecimal() or len(token) > 5:
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        offset = int(token)
        if offset < 0 or offset >= row_ceiling:
            raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
        return offset


def _map_driver_error(error: Exception) -> ConnectorError:
    """Map common PostgreSQL SQLSTATEs without returning driver diagnostics."""

    sqlstate = getattr(error, "sqlstate", None)
    if isinstance(sqlstate, str):
        if sqlstate.startswith("28"):
            return ConnectorError(ConnectorErrorCode.AUTHENTICATION_FAILED)
        if sqlstate == "42501":
            return ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
        if sqlstate == "57014":
            return ConnectorError(ConnectorErrorCode.DEADLINE_EXCEEDED, retryable=True)
        if sqlstate in {"42P01", "42703", "3F000"}:
            return ConnectorError(ConnectorErrorCode.SCHEMA_CHANGED)
        if sqlstate.startswith("08") or sqlstate == "57P01":
            return ConnectorError(ConnectorErrorCode.SOURCE_UNAVAILABLE, retryable=True)
    if error.__class__.__name__ in {"OperationalError", "InterfaceError"}:
        return ConnectorError(ConnectorErrorCode.SOURCE_UNAVAILABLE, retryable=True)
    return ConnectorError(ConnectorErrorCode.INTERNAL)


def _quote_identifier(identifier: str) -> str:
    """Quote an identifier already checked against a server-owned allowlist."""

    if not _IDENTIFIER.fullmatch(identifier):
        raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
    return f'"{identifier}"'
