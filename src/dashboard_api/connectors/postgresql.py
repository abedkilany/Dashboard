"""Read-only PostgreSQL metadata adapter with injected secret and driver ports."""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import Awaitable, Callable, Mapping, Sequence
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
    """PostgreSQL information_schema reader; no arbitrary SQL or write operations."""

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
        pool: PoolConfig = PoolConfig(),
        connect: Connect = _psycopg_connect,
    ) -> None:
        if not allowed_schemas or any(not _IDENTIFIER.fullmatch(item) for item in allowed_schemas):
            raise ValueError("allowed schema names must be non-empty PostgreSQL identifiers")
        self._secrets = secrets
        self._allowed_schemas = allowed_schemas
        self._connect = connect
        # This adapter opens a connection per operation; the semaphore enforces the
        # configured aggregate connection bound in lieu of a reusable pool.
        effective_limit = min(pool.max_concurrency, pool.pool_size + pool.max_overflow)
        self._concurrency = asyncio.Semaphore(effective_limit)

    async def read_page(
        self,
        source: SourceIdentity,
        *,
        query: str | MetadataRequest,
        page_token: str | None,
        limits: ConnectorLimits,
    ) -> OperationResult:
        if source.engine != "postgresql" or not source.read_only:
            raise ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)
        request = self._parse_request(query)
        if request.schema_name not in self._allowed_schemas:
            raise ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)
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
        request: MetadataRequest,
        offset: int,
        page_rows: int,
        limits: ConnectorLimits,
    ) -> OperationResult:
        # A read-only transaction is a defense in depth measure alongside the
        # restricted metadata query shape and the source credential's least privilege.
        await connection.execute("SET TRANSACTION READ ONLY")
        await connection.execute(
            "SELECT set_config('statement_timeout', %s, true)",
            (f"{int(limits.deadline_seconds * 1000)}ms",),
        )
        fetch_count = min(page_rows + 1, limits.max_rows - offset)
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
        names = tuple(column.name for column in (cursor.description or ()))
        fetched = await cursor.fetchmany(fetch_count)
        if len(fetched) > page_rows:
            fetched = fetched[:page_rows]
            has_more = True
        else:
            has_more = False
        rows = tuple(dict(zip(names, values, strict=True)) for values in fetched)
        result_bytes = len(json.dumps(rows, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
        # If an adapter result exceeds the byte budget, fail closed. Do not return
        # truncated or partial rows as though they were complete records.
        if result_bytes > limits.max_result_bytes:
            raise ConnectorError(ConnectorErrorCode.RESULT_LIMIT_EXCEEDED)
        next_offset = offset + len(rows)
        result = OperationResult(
            rows=rows,
            row_count=len(rows),
            result_bytes=result_bytes,
            next_page_token=str(next_offset) if has_more and next_offset < limits.max_rows else None,
        )
        validate_result(result, limits)
        return result

    @staticmethod
    def _parse_request(query: str | MetadataRequest) -> MetadataRequest:
        try:
            request = MetadataRequest.model_validate(query) if isinstance(query, Mapping) else query
            if isinstance(request, str):
                raise ValueError
            if not isinstance(request, MetadataRequest):
                raise ValueError
        except (ValidationError, ValueError, TypeError):
            raise ConnectorError(ConnectorErrorCode.INVALID_REQUEST) from None
        if not _IDENTIFIER.fullmatch(request.schema_name) or (
            request.table_name is not None and not _IDENTIFIER.fullmatch(request.table_name)
        ):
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
        if sqlstate.startswith("08") or sqlstate == "57P01":
            return ConnectorError(ConnectorErrorCode.SOURCE_UNAVAILABLE, retryable=True)
    if error.__class__.__name__ in {"OperationalError", "InterfaceError"}:
        return ConnectorError(ConnectorErrorCode.SOURCE_UNAVAILABLE, retryable=True)
    return ConnectorError(ConnectorErrorCode.INTERNAL)
