"""SQL Server connector policy behind a dependency-free session boundary.

This adapter does not resolve secrets, install ODBC, or open a network
connection itself. A deployment supplies a trusted session provider that
resolves the source's opaque secret reference and enforces the supplied pool
configuration. SQL is generated only from server-authored structured requests
and constructor allowlists; values are always bound separately.
"""

from __future__ import annotations

import asyncio
import json
import re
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
    ValidationError,
)

from .capabilities import ConnectorCapabilities
from .contract import (
    CONNECTOR_CONTRACT_VERSION,
    ConnectorError,
    ConnectorErrorCode,
    FailureKind,
    OperationResult,
    SourceIdentity,
    map_failure,
    validate_result,
)
from .limits import ConnectorLimits, PoolConfig


class SqlServerFilter(BaseModel):
    """A value predicate; no SQL fragments are accepted from its value."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    column: str = Field(min_length=1, max_length=128)
    operator: str = Field(pattern=r"^(eq|ne|lt|le|gt|ge)$")
    value: StrictStr | StrictInt | StrictFloat | StrictBool | None


class SqlServerSelect(BaseModel):
    """Structured server-authored select request carried by the v1 string slot."""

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

    async def cancel(self) -> None: ...

    async def close(self) -> None: ...


class SqlServerSessionProvider(Protocol):
    """Trusted secret resolution, pool, and session acquisition boundary."""

    async def open(
        self,
        source: SourceIdentity,
        *,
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
        query: str,
        page_token: str | None,
        limits: ConnectorLimits,
    ) -> OperationResult:
        """Run one bounded page from a structured query and bound value set."""

        if source.engine != "sqlserver" or source.read_only is not True:
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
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

        session = await self._open_session(source)
        try:
            try:
                rows = await asyncio.wait_for(
                    session.fetch(
                        statement,
                        parameters,
                        timeout_seconds=limits.deadline_seconds,
                        max_result_bytes=limits.max_result_bytes,
                    ),
                    timeout=limits.deadline_seconds,
                )
            except asyncio.TimeoutError:
                await _cancel_session(session)
                raise map_failure(FailureKind.DEADLINE) from None
            except asyncio.CancelledError:
                await _cancel_session(session)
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
            await _close_session(session)

    async def discover_columns(
        self,
        source: SourceIdentity,
        *,
        schema_name: str,
        table_name: str,
        limits: ConnectorLimits,
    ) -> OperationResult:
        """Return metadata for an allowlisted object without reading table rows."""

        if source.engine != "sqlserver" or source.read_only is not True:
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST)
        if (schema_name, table_name) not in self._allowed_objects:
            raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
        statement = (
            "SELECT TOP (?) COLUMN_NAME, DATA_TYPE, IS_NULLABLE, ORDINAL_POSITION "
            "FROM INFORMATION_SCHEMA.COLUMNS "
            "WHERE TABLE_SCHEMA = ? AND TABLE_NAME = ? ORDER BY ORDINAL_POSITION"
        )
        session = await self._open_session(source)
        try:
            rows = await self._fetch_with_limits(
                session,
                statement,
                (min(limits.page_size, limits.max_rows) + 1, schema_name, table_name),
                limits,
            )
            if len(rows) > min(limits.page_size, limits.max_rows):
                raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
            page_rows = tuple(dict(row) for row in rows)
            result = OperationResult(
                rows=page_rows,
                row_count=len(page_rows),
                result_bytes=_serialized_size(page_rows),
            )
            validate_result(result, limits)
            return result
        finally:
            await _close_session(session)

    async def _open_session(self, source: SourceIdentity) -> SqlServerSession:
        try:
            return await asyncio.wait_for(
                self._sessions.open(
                    source,
                    pool=self._pool,
                    acquire_timeout_seconds=self._pool.acquire_timeout_seconds,
                ),
                timeout=self._pool.acquire_timeout_seconds,
            )
        except asyncio.TimeoutError:
            raise map_failure(FailureKind.POOL_EXHAUSTED) from None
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
    ) -> Sequence[Mapping[str, Any]]:
        try:
            return await asyncio.wait_for(
                session.fetch(
                    statement,
                    parameters,
                    timeout_seconds=limits.deadline_seconds,
                    max_result_bytes=limits.max_result_bytes,
                ),
                timeout=limits.deadline_seconds,
            )
        except asyncio.TimeoutError:
            await _cancel_session(session)
            raise map_failure(FailureKind.DEADLINE) from None
        except asyncio.CancelledError:
            await _cancel_session(session)
            raise
        except DriverFailure as failure:
            raise map_failure(failure.kind) from None
        except Exception:
            raise map_failure(FailureKind.INTERNAL) from None


def _parse_query(raw_query: str) -> SqlServerSelect:
    try:
        query = SqlServerSelect.model_validate_json(raw_query)
    except (ValidationError, ValueError, TypeError):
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


async def _cancel_session(session: SqlServerSession) -> None:
    try:
        await asyncio.shield(session.cancel())
    except Exception:
        pass


async def _close_session(session: SqlServerSession) -> None:
    try:
        await asyncio.shield(session.close())
    except Exception:
        # A discarded/broken session is the provider's responsibility to evict.
        pass
