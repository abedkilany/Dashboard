"""SQL Server typed query policy behind a bounded session boundary.

The adapter generates SQL only from structured requests and server-owned
allowlists. Values are bound separately; the concrete ODBC provider lives in
``sqlserver_provider`` and is kept free of driver package imports.
"""

from __future__ import annotations

import asyncio
import json
import math
import re
import time
from collections.abc import Mapping, Sequence
from typing import Any, Protocol

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictFloat,
    StrictInt,
    StrictStr,
    field_validator,
)

from .capabilities import ConnectorCapabilities
from .contract import (
    CONNECTOR_CONTRACT_VERSION,
    ConnectorRequest,
    ConnectorError,
    ConnectorErrorCode,
    FailureKind,
    MetadataColumn,
    MetadataDiscoveryRequest,
    MetadataLogicalType,
    MetadataObjectType,
    OperationResult,
    SourceIdentity,
    map_failure,
    validate_result,
    validate_read_context,
)
from .limits import ConnectorLimits, PoolConfig, validate_connector_limits
from dashboard_api.security.tenant_authorization import TenantScope
from dashboard_api.discovery.catalog_contract import CatalogRequest, catalog_identity, decode_catalog_token, encode_catalog_token, field_identity


class SqlServerFilter(BaseModel):
    """A value predicate; no SQL fragments are accepted from its value."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    column: str = Field(min_length=1, max_length=128)
    operator: str = Field(pattern=r"^(eq|ne|lt|le|gt|ge)$")
    value: StrictStr | StrictInt | StrictFloat | StrictBool | None

    @field_validator("value")
    @classmethod
    def value_is_bounded_and_finite(cls, value: Any) -> Any:
        # Candidate per-value input ceiling, aligned with PostgreSQL's current
        # row-filter guard. It is a local abuse bound, not an owner-approved SLO.
        if isinstance(value, str) and len(value) > 4_096:
            raise ValueError("filter value exceeds the proposed input bound")
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("filter value must be finite")
        return value


class SqlServerSelect(ConnectorRequest):
    """Typed, structured select request; no raw SQL string is accepted."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_name: str = Field(min_length=1, max_length=128)
    table_name: str = Field(min_length=1, max_length=128)
    columns: tuple[str, ...] = Field(min_length=1, max_length=128)
    filters: tuple[SqlServerFilter, ...] = Field(default=(), max_length=128)
    order_by: tuple[str, ...] = Field(default=(), max_length=16)


class DriverFailure(Exception):
    """Normalized internal driver failure without public diagnostic details."""

    def __init__(self, kind: FailureKind) -> None:
        self.kind = kind
        super().__init__(kind.value)


class SqlServerSession(Protocol):
    """Minimal async session surface implemented by an optional ODBC adapter."""

    async def fetch(
        self,
        statement: str,
        parameters: Sequence[Any],
        *,
        timeout_seconds: float,
        max_result_bytes: int,
    ) -> Sequence[Mapping[str, Any]]: ...

    async def cancel(self, *, timeout_seconds: float) -> None: ...

    async def close(self, *, timeout_seconds: float) -> None: ...


class SqlServerSessionProvider(Protocol):
    """Trusted secret resolution, pool, and session acquisition boundary."""

    async def open(
        self,
        source: SourceIdentity,
        *,
        scope: TenantScope,
        source_revision: int,
        pool: PoolConfig,
        acquire_timeout_seconds: float,
    ) -> SqlServerSession: ...


class SqlServerAdapter:
    """Read-only SQL Server adapter with explicit object/column allowlists."""

    contract_version = CONNECTOR_CONTRACT_VERSION
    capabilities = ConnectorCapabilities(
        read_only=True,
        query=True,
        pagination=True,
        cancellation=True,
        discovery=True,
    )

    def __init__(
        self,
        *,
        sessions: SqlServerSessionProvider,
        allowed_objects: Mapping[tuple[str, str], frozenset[str]],
        primary_keys: Mapping[tuple[str, str], str],
        allowed_discovery_schemas: frozenset[str] = frozenset(),
        allowed_discovery_objects: frozenset[tuple[str, str]] = frozenset(),
        pool: PoolConfig | None = None,
    ) -> None:
        normalized: dict[tuple[str, str], frozenset[str]] = {}
        for (schema, table), columns in allowed_objects.items():
            _validate_identifier(schema)
            _validate_identifier(table)
            for column in columns:
                _validate_identifier(column)
            normalized[(schema, table)] = frozenset(columns)
        self._allowed_objects = normalized
        for schema in allowed_discovery_schemas:
            _validate_identifier(schema)
        self._allowed_discovery_schemas = frozenset(allowed_discovery_schemas)
        for schema, object_name in allowed_discovery_objects:
            _validate_identifier(schema)
            _validate_identifier(object_name)
        self._allowed_discovery_objects = frozenset(allowed_discovery_objects)
        self._primary_keys = dict(primary_keys)
        for key, primary_key in self._primary_keys.items():
            _validate_identifier(primary_key)
            if key not in normalized or primary_key not in normalized[key]:
                raise ValueError("primary key must be in the object allowlist")
        self._sessions = sessions
        self._pool = pool or PoolConfig()

    async def read_page(
        self,
        source: SourceIdentity,
        *,
        scope: TenantScope,
        source_revision: int,
        query: ConnectorRequest,
        page_token: str | None,
        limits: ConnectorLimits,
    ) -> OperationResult:
        """Run one bounded page from a structured query and bound value set."""

        validate_read_context(
            source,
            scope=scope,
            source_revision=source_revision,
            engine="sqlserver",
            engine_mismatch_code=ConnectorErrorCode.INVALID_REQUEST,
        )
        try:
            limits = validate_connector_limits(limits)
        except ValueError:
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
        if isinstance(query, MetadataDiscoveryRequest):
            return await self.discover_columns(
                source,
                scope=scope,
                source_revision=source_revision,
                request=query,
                page_token=page_token,
                limits=limits,
            )
        request = _parse_query(query)
        key = (request.schema_name, request.table_name)
        allowed_columns = self._allowed_objects.get(key)
        if allowed_columns is None:
            raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
        requested = set(request.columns)
        requested.update(item.column for item in request.filters)
        requested.update(request.order_by)
        primary_key = self._primary_keys.get(key)
        if (
            not requested.issubset(allowed_columns)
            or primary_key is None
            or not set(request.columns).issubset(allowed_columns)
        ):
            raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)

        offset = _decode_page_token(page_token, max_rows=limits.max_rows)
        page_count = min(limits.page_size, limits.max_rows - offset)
        if page_count <= 0:
            raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
        statement, parameters = _build_select(
            request=request,
            primary_key=primary_key,
            offset=offset,
            fetch=page_count + 1,
        )

        deadline, cleanup_reserve = _operation_deadlines(limits)
        work_deadline = deadline - cleanup_reserve
        session = await self._open_session(
            source,
            scope=scope,
            source_revision=source_revision,
            deadline=work_deadline,
        )
        try:
            try:
                remaining = _remaining(work_deadline)
                rows = await asyncio.wait_for(
                    session.fetch(
                        statement,
                        parameters,
                        timeout_seconds=remaining,
                        max_result_bytes=limits.max_result_bytes,
                    ),
                    timeout=remaining,
                )
            except asyncio.TimeoutError:
                await _cancel_session(
                    session, deadline=deadline, max_seconds=cleanup_reserve / 2
                )
                raise map_failure(FailureKind.DEADLINE) from None
            except asyncio.CancelledError:
                await _cancel_session(
                    session, deadline=deadline, max_seconds=cleanup_reserve / 2
                )
                raise
            except DriverFailure as failure:
                raise map_failure(failure.kind) from None
            except ConnectorError:
                raise
            except Exception:
                raise map_failure(FailureKind.INTERNAL) from None

            has_more = len(rows) > page_count
            page_rows = tuple(dict(row) for row in rows[:page_count])
            if has_more and offset + len(page_rows) >= limits.max_rows:
                raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
            result_bytes = _serialized_size(page_rows)
            if result_bytes > limits.max_result_bytes:
                raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
            result = OperationResult(
                rows=page_rows,
                row_count=len(page_rows),
                result_bytes=result_bytes,
                next_page_token=str(offset + len(page_rows)) if has_more else None,
            )
            validate_result(result, limits)
            return result
        finally:
            await _close_session(session, deadline=deadline)

    async def discover_columns(
        self,
        source: SourceIdentity,
        *,
        scope: TenantScope,
        source_revision: int,
        request: MetadataDiscoveryRequest,
        page_token: str | None,
        limits: ConnectorLimits,
    ) -> OperationResult:
        """Return normalized catalog columns under an explicit server-owned scope."""

        validate_read_context(
            source,
            scope=scope,
            source_revision=source_revision,
            engine="sqlserver",
            engine_mismatch_code=ConnectorErrorCode.INVALID_REQUEST,
        )
        try:
            limits = validate_connector_limits(limits)
        except ValueError:
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
        if not isinstance(request, MetadataDiscoveryRequest):
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        schema_name = request.schema_name
        object_name = request.object_name
        _validate_identifier_or_error(schema_name)
        if object_name is not None:
            _validate_identifier_or_error(object_name)
        schema_grant = schema_name in self._allowed_discovery_schemas
        object_grant = object_name is not None and (schema_name, object_name) in self._allowed_discovery_objects
        if not schema_grant and not object_grant:
            raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
        offset = _decode_page_token(page_token, max_rows=limits.max_rows)
        page_count = min(limits.page_size, limits.max_rows - offset)
        if page_count <= 0:
            raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
        object_predicate = " AND o.name = ?" if object_name is not None else ""
        statement = (
            "SELECT TOP (?) schema_name, object_name, object_type, column_name, "
            "ordinal_position, native_type, nullable FROM ("
            "SELECT s.name AS schema_name, o.name AS object_name, "
            "CASE WHEN o.type = 'U' THEN 'table' WHEN o.type = 'V' THEN 'view' "
            "WHEN o.type = 'ET' THEN 'foreign_table' ELSE 'unsupported' END AS object_type, "
            "c.name AS column_name, c.column_id AS ordinal_position, "
            "TYPE_NAME(c.user_type_id) AS native_type, c.is_nullable AS nullable, "
            "ROW_NUMBER() OVER (ORDER BY s.name, o.name, c.column_id) AS rn "
            "FROM sys.objects AS o "
            "JOIN sys.schemas AS s ON s.schema_id = o.schema_id "
            "JOIN sys.columns AS c ON c.object_id = o.object_id "
            "WHERE s.name = ? AND o.type IN ('U', 'V', 'ET')"
            f"{object_predicate}"
            ") AS catalog_rows WHERE rn > ? ORDER BY rn"
        )
        parameters: tuple[Any, ...] = (page_count + 1, schema_name)
        if object_name is not None:
            parameters += (object_name,)
        parameters += (offset,)
        deadline, cleanup_reserve = _operation_deadlines(limits)
        work_deadline = deadline - cleanup_reserve
        session = await self._open_session(
            source,
            scope=scope,
            source_revision=source_revision,
            deadline=work_deadline,
        )
        try:
            rows = await self._fetch_with_limits(
                session,
                statement,
                parameters,
                limits,
                work_deadline,
                deadline,
                cleanup_reserve / 2,
            )
            has_more = len(rows) > page_count
            raw_page = rows[:page_count]
            if has_more and offset + len(raw_page) >= limits.max_rows:
                raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
            page_rows = tuple(
                _normalize_metadata_row(row, self._allowed_objects, self._primary_keys)
                for row in raw_page
            )
            result_bytes = _serialized_size(page_rows)
            result = OperationResult(
                rows=page_rows,
                row_count=len(page_rows),
                result_bytes=result_bytes,
                next_page_token=str(offset + len(page_rows)) if has_more else None,
            )
            validate_result(result, limits)
            return result
        finally:
            await _close_session(session, deadline=deadline)

    async def discover_catalog(
        self, source: SourceIdentity, *, scope: TenantScope, source_revision: int,
        request: CatalogRequest, page_token: str | None, limits: ConnectorLimits,
    ) -> OperationResult:
        """Enumerate the explicit catalog surface (U/V/ET/SO/SN) under metadata grants.

        SO sequences and SN synonyms are returned as unsupported; routine types
        and other sys.objects kinds are outside this catalog contract.
        """
        validate_read_context(
            source,
            scope=scope,
            source_revision=source_revision,
            engine="sqlserver",
            engine_mismatch_code=ConnectorErrorCode.INVALID_REQUEST,
        )
        try:
            limits = validate_connector_limits(limits)
        except ValueError:
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
        if not isinstance(request, CatalogRequest):
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        if request.schema_name is not None:
            _validate_identifier_or_error(request.schema_name)
        if request.object_name is not None:
            _validate_identifier_or_error(request.object_name)
        schema_grants = self._allowed_discovery_schemas
        object_grants = self._allowed_discovery_objects
        if request.schema_name is not None:
            scoped_objects = frozenset((s, o) for s, o in object_grants if s == request.schema_name)
            has_schema_grant = request.schema_name in schema_grants
            if request.object_name is not None:
                if not has_schema_grant and (request.schema_name, request.object_name) not in object_grants:
                    raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
                scoped_objects = frozenset({(request.schema_name, request.object_name)})
            elif not has_schema_grant and not scoped_objects:
                raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
            schema_values = (request.schema_name,) if has_schema_grant and request.object_name is None else ()
        else:
            if request.object_name is not None:
                raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
            schema_values = tuple(sorted(schema_grants))
            scoped_objects = object_grants
            if not schema_values and not scoped_objects:
                raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
        token_context = (str(scope.tenant_id), source.source_id, source_revision, request.schema_name,
                         request.object_name, tuple(sorted(schema_values)), tuple(sorted(scoped_objects)))
        try:
            offset = decode_catalog_token(page_token, max_rows=limits.max_rows, context=token_context)
        except ValueError:
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
        page_count = min(limits.page_size, limits.max_rows - offset)
        if page_count <= 0:
            raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
        schema_values_clause = ", ".join("(?)" for _ in schema_values)
        object_values_clause = ", ".join("(?, ?)" for _ in scoped_objects)
        params: tuple[Any, ...] = (page_count + 1,)
        if schema_values:
            params += tuple(schema_values)
        if scoped_objects:
            params += tuple(v for pair in sorted(scoped_objects) for v in pair)
        params += (offset,)
        grant_predicate = "1 = 0"
        if schema_values:
            grant_predicate = f"s.name IN (SELECT schema_name FROM (VALUES {schema_values_clause}) AS sg(schema_name))"
        if scoped_objects:
            object_pred = f"EXISTS (SELECT 1 FROM (VALUES {object_values_clause}) AS og(schema_name, object_name) WHERE og.schema_name=s.name AND og.object_name=o.name)"
            grant_predicate = f"({grant_predicate} OR {object_pred})"
        statement = (
            "SELECT TOP (?) schema_name, object_name, object_type, fields_json FROM ("
            "SELECT s.name AS schema_name, o.name AS object_name, "
            "CASE WHEN o.type='U' THEN 'table' WHEN o.type='V' THEN 'view' "
            "WHEN o.type='ET' THEN 'foreign_table' ELSE 'unsupported' END AS object_type, "
            "(SELECT c.name AS name, TYPE_NAME(c.user_type_id) AS native_type, "
            "c.is_nullable AS nullable FROM sys.columns AS c WHERE c.object_id=o.object_id "
            "ORDER BY c.column_id FOR JSON PATH) AS fields_json, "
            "ROW_NUMBER() OVER (ORDER BY s.name, o.name) AS rn "
            "FROM sys.objects AS o JOIN sys.schemas AS s ON s.schema_id=o.schema_id "
            f"WHERE o.type IN ('U','V','ET','SO','SN') AND {grant_predicate}"
            ") AS catalog_rows WHERE rn > ? ORDER BY rn"
        )
        deadline, cleanup_reserve = _operation_deadlines(limits)
        work_deadline = deadline - cleanup_reserve
        session = await self._open_session(source, scope=scope, source_revision=source_revision, deadline=work_deadline)
        try:
            rows = await self._fetch_with_limits(session, statement, params, limits, work_deadline, deadline, cleanup_reserve / 2)
            has_more = len(rows) > page_count
            page = []
            for raw in rows[:page_count]:
                row = {str(k).lower(): v for k, v in raw.items()}
                schema, name, kind = str(row["schema_name"]), str(row["object_name"]), str(row["object_type"])
                field_values = json.loads(str(row.get("fields_json") or "[]"))
                fields = tuple((str(f["name"]), str(f["native_type"]), bool(f["nullable"])) for f in field_values)
                object_id, fingerprint = catalog_identity(schema_name=schema, object_name=name, object_type=kind, fields=fields)
                field_records = tuple({"name": field_name, "native_type": native_type, "nullable": nullable,
                                       "field_id": field_identity(tenant_id=str(scope.tenant_id), source_id=source.source_id,
                                                                  source_revision=source_revision, object_id=object_id, name=field_name)}
                                      for field_name, native_type, nullable in fields)
                page.append({"schema_name": schema, "object_name": name, "object_type": kind,
                             "row_query_supported": (schema, name) in self._allowed_objects,
                             "object_id": object_id, "fingerprint": fingerprint, "fields": field_records})
            if has_more and offset + len(page) >= limits.max_rows:
                raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
            result = OperationResult(rows=tuple(page), row_count=len(page), result_bytes=_serialized_size(page),
                                     next_page_token=encode_catalog_token(offset=offset + len(page), context=token_context) if has_more else None)
            validate_result(result, limits)
            return result
        finally:
            await _close_session(session, deadline=deadline)

    async def _open_session(
        self,
        source: SourceIdentity,
        *,
        scope: TenantScope,
        source_revision: int,
        deadline: float,
    ) -> SqlServerSession:
        remaining = _remaining(deadline)
        deadline_is_limit = remaining <= self._pool.acquire_timeout_seconds
        acquire_timeout = min(self._pool.acquire_timeout_seconds, remaining)
        try:
            return await asyncio.wait_for(
                self._sessions.open(
                    source,
                    scope=scope,
                    source_revision=source_revision,
                    pool=self._pool,
                    acquire_timeout_seconds=acquire_timeout,
                ),
                timeout=acquire_timeout,
            )
        except asyncio.TimeoutError:
            kind = FailureKind.DEADLINE if deadline_is_limit else FailureKind.POOL_EXHAUSTED
            raise map_failure(kind) from None
        except ConnectorError as failure:
            if deadline_is_limit and time.monotonic() >= deadline:
                raise map_failure(FailureKind.DEADLINE) from None
            raise failure
        except asyncio.CancelledError:
            raise
        except DriverFailure as failure:
            raise map_failure(failure.kind) from None
        except Exception:
            raise map_failure(FailureKind.SOURCE_UNAVAILABLE) from None

    async def _fetch_with_limits(
        self,
        session: SqlServerSession,
        statement: str,
        parameters: Sequence[Any],
        limits: ConnectorLimits,
        deadline: float,
        cleanup_deadline: float,
        cancel_timeout: float,
    ) -> Sequence[Mapping[str, Any]]:
        try:
            remaining = _remaining(deadline)
            return await asyncio.wait_for(
                session.fetch(
                    statement,
                    parameters,
                    timeout_seconds=remaining,
                    max_result_bytes=limits.max_result_bytes,
                ),
                timeout=remaining,
            )
        except asyncio.TimeoutError:
            await _cancel_session(
                session, deadline=cleanup_deadline, max_seconds=cancel_timeout
            )
            raise map_failure(FailureKind.DEADLINE) from None
        except asyncio.CancelledError:
            await _cancel_session(
                session, deadline=cleanup_deadline, max_seconds=cancel_timeout
            )
            raise
        except DriverFailure as failure:
            raise map_failure(failure.kind) from None
        except Exception:
            raise map_failure(FailureKind.INTERNAL) from None


def _parse_query(query: SqlServerSelect) -> SqlServerSelect:
    if not isinstance(query, SqlServerSelect):
        raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
    for identifier in (query.schema_name, query.table_name, *query.columns, *query.order_by):
        _validate_identifier_or_error(identifier)
    for predicate in query.filters:
        _validate_identifier_or_error(predicate.column)
    if len(set(query.columns)) != len(query.columns) or not query.columns:
        raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
    return query


_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_$#]{0,127}$")


def _validate_identifier(value: str) -> None:
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise ValueError("invalid configured identifier")


def _validate_identifier_or_error(value: str) -> None:
    if not _IDENTIFIER.fullmatch(value):
        raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)


def _quote_identifier(value: str) -> str:
    _validate_identifier_or_error(value)
    return f"[{value}]"


def _normalize_metadata_row(
    row: Mapping[str, Any],
    allowed_objects: Mapping[tuple[str, str], frozenset[str]],
    primary_keys: Mapping[tuple[str, str], str],
) -> Mapping[str, Any]:
    values = {str(key).lower(): value for key, value in row.items()}
    schema_name = str(values.get("schema_name", ""))
    object_name = str(values.get("object_name", ""))
    column_name = str(values.get("column_name", ""))
    native_type = str(values.get("native_type", "other"))
    try:
        object_type = MetadataObjectType(str(values.get("object_type", "unsupported")))
    except ValueError:
        object_type = MetadataObjectType.UNSUPPORTED
    logical_type = _logical_type(native_type)
    typed = MetadataColumn(
        schema_name=schema_name,
        object_name=object_name,
        object_type=object_type,
        column_name=column_name,
        ordinal_position=int(values.get("ordinal_position", 0)),
        native_type=native_type,
        logical_type=logical_type,
        nullable=bool(values.get("nullable", False)),
        row_query_supported=(
            object_type in (MetadataObjectType.TABLE, MetadataObjectType.VIEW)
            and (schema_name, object_name) in allowed_objects
            and (schema_name, object_name) in primary_keys
        ),
    )
    return typed.model_dump(mode="json")


def _logical_type(native_type: str) -> MetadataLogicalType:
    normalized = native_type.casefold()
    if normalized in {"bit"}:
        return MetadataLogicalType.BOOLEAN
    if normalized in {"tinyint", "smallint", "int", "bigint"}:
        return MetadataLogicalType.INTEGER
    if normalized in {"decimal", "numeric", "money", "smallmoney"}:
        return MetadataLogicalType.DECIMAL
    if normalized in {"float", "real"}:
        return MetadataLogicalType.FLOAT
    if normalized in {"char", "varchar", "text", "nchar", "nvarchar", "ntext", "sysname", "xml"}:
        return MetadataLogicalType.STRING
    if normalized in {"binary", "varbinary", "image", "rowversion", "timestamp"}:
        return MetadataLogicalType.BINARY
    if normalized == "date":
        return MetadataLogicalType.DATE
    if normalized == "time":
        return MetadataLogicalType.TIME
    if normalized in {"datetime", "datetime2", "smalldatetime", "datetimeoffset"}:
        return MetadataLogicalType.TIMESTAMP
    if normalized == "uniqueidentifier":
        return MetadataLogicalType.UUID
    if normalized == "json":
        return MetadataLogicalType.JSON
    return MetadataLogicalType.OTHER


def _build_select(
    *,
    request: SqlServerSelect,
    primary_key: str,
    offset: int,
    fetch: int,
) -> tuple[str, tuple[Any, ...]]:
    selected = ", ".join(_quote_identifier(column) for column in request.columns)
    operators = {"eq": "=", "ne": "<>", "lt": "<", "le": "<=", "gt": ">", "ge": ">="}
    predicates = [f"{_quote_identifier(item.column)} {operators[item.operator]} ?" for item in request.filters]
    where_clause = f" WHERE {' AND '.join(predicates)}" if predicates else ""
    order_columns = list(request.order_by)
    if primary_key not in order_columns:
        order_columns.append(primary_key)
    order_clause = ", ".join(f"{_quote_identifier(column)} ASC" for column in order_columns)
    statement = (
        f"SELECT {selected} FROM {_quote_identifier(request.schema_name)}."
        f"{_quote_identifier(request.table_name)}{where_clause} "
        f"ORDER BY {order_clause} OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
    )
    parameters = tuple(item.value for item in request.filters) + (offset, fetch)
    return statement, parameters


def _decode_page_token(page_token: str | None, *, max_rows: int) -> int:
    if page_token is None:
        return 0
    if not page_token.isdecimal() or len(page_token) > len(str(max_rows)):
        raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
    try:
        offset = int(page_token)
    except ValueError:
        raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
    if offset < 0 or offset >= max_rows:
        raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
    return offset


def _serialized_size(rows: tuple[Mapping[str, Any], ...]) -> int:
    try:
        return len(json.dumps(rows, default=str, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    except Exception:
        raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None


def _operation_deadlines(limits: ConnectorLimits) -> tuple[float, float]:
    total = time.monotonic() + limits.deadline_seconds
    reserve = min(0.5, limits.deadline_seconds * 0.2)
    return total, reserve


def _remaining(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise map_failure(FailureKind.DEADLINE)
    return remaining


async def _cancel_session(
    session: SqlServerSession,
    *,
    deadline: float,
    max_seconds: float,
) -> None:
    try:
        remaining = min(deadline - time.monotonic(), max_seconds)
        if remaining > 0:
            await _bounded_cleanup(session.cancel(timeout_seconds=remaining), remaining)
    except Exception:
        pass


async def _close_session(session: SqlServerSession, *, deadline: float) -> None:
    try:
        remaining = deadline - time.monotonic()
        if remaining > 0:
            await _bounded_cleanup(session.close(timeout_seconds=remaining), remaining)
        else:
            # Provider close has its own strict bound and holds its concurrency
            # slot until the underlying connection has actually closed.
            await _bounded_cleanup(session.close(timeout_seconds=0.001), 0.001)
    except Exception:
        # A discarded/broken session is the provider's responsibility to evict.
        pass


async def _bounded_cleanup(coroutine: Any, timeout_seconds: float) -> None:
    task = asyncio.create_task(coroutine)
    done, _pending = await asyncio.wait({task}, timeout=max(0, timeout_seconds))
    if task in done:
        if not task.cancelled():
            task.exception()
        return
    task.cancel()
    task.add_done_callback(lambda completed: completed.exception() if not completed.cancelled() else None)
