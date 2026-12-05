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
    ConnectorError,
    ConnectorErrorCode,
    ConnectorOperation,
    OperationResult,
    SourceIdentity,
    validate_result,
)
from .limits import ConnectorLimits, PoolConfig

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_$]{0,62}$")
_METADATA_SQL = """\
SELECT table_schema, table_name, column_name, ordinal_position,
       data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = %s
  AND (%s IS NULL OR table_name = %s)
ORDER BY table_schema, table_name, ordinal_position
LIMIT %s OFFSET %s
"""


class MetadataRequest(BaseModel):
    """Structured table metadata selection; never accepts SQL from callers."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_name: str = Field(default="public", min_length=1, max_length=63)
    table_name: str | None = Field(default=None, min_length=1, max_length=63)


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


class RowReadRequest(BaseModel):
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


class SecretResolver(Protocol):
    async def resolve(self, secret_ref: str) -> str: ...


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
        secrets: SecretResolver,
        allowed_schemas: frozenset[str] = frozenset({"public"}),
        allowed_tables: Mapping[tuple[str, str], TableReadPolicy] | None = None,
        pool: PoolConfig = PoolConfig(),
        connect: Connect = _psycopg_connect,
    ) -> None:
        allowed_schemas = frozenset(allowed_schemas)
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
        self._secrets = secrets
        self._allowed_schemas = allowed_schemas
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
        query: str | MetadataRequest | RowReadRequest | Mapping[str, Any],
        page_token: str | None,
        limits: ConnectorLimits,
    ) -> OperationResult:
        if source.engine != "postgresql" or not source.read_only:
            raise ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)
        request = self._parse_request(query)
        if request.schema_name not in self._allowed_schemas:
            raise ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)
        table_policy = None
        if isinstance(request, RowReadRequest):
            table_policy = self._allowed_tables.get((request.schema_name, request.table_name))
            if table_policy is None:
                raise ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)
            self._validate_row_request(request, table_policy)
        offset = self._parse_page_token(page_token, limits.max_rows)
        page_rows = min(limits.page_size, limits.max_rows - offset)
        if page_rows <= 0:
            raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)

        try:
            async with asyncio.timeout(limits.deadline_seconds):
                async with self._concurrency:
                    conninfo = await self._secrets.resolve(source.secret_ref)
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
        cursor = await connection.execute(
            _METADATA_SQL,
            (
                request.schema_name,
                request.table_name,
                request.table_name,
                fetch_count,
                offset,
            ),
        )
        return await self._make_result(
            cursor=cursor,
            fetch_count=fetch_count,
            page_rows=page_rows,
            offset=offset,
            row_ceiling=limits.max_rows,
            limits=limits,
        )

    @staticmethod
    async def _make_result(
        *,
        cursor: AsyncCursor,
        fetch_count: int,
        page_rows: int,
        offset: int,
        row_ceiling: int,
        limits: ConnectorLimits,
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
        query: str | MetadataRequest | RowReadRequest | Mapping[str, Any],
    ) -> MetadataRequest | RowReadRequest:
        try:
            if isinstance(query, Mapping):
                request_type = RowReadRequest if "columns" in query else MetadataRequest
                request = request_type.model_validate(query)
            else:
                request = query
            if isinstance(request, str):
                raise ValueError
            if not isinstance(request, (MetadataRequest, RowReadRequest)):
                raise ValueError
        except (ValidationError, ValueError, TypeError):
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
        if not _IDENTIFIER.fullmatch(request.schema_name):
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        if isinstance(request, MetadataRequest):
            if request.table_name is not None and not _IDENTIFIER.fullmatch(request.table_name):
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
