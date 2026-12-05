"""Concrete bounded SQL Server DB-API session provider.

The provider builds a SQL Server ODBC connection only from server-owned
endpoint configuration and credentials authorized against a tenant/source
revision. It does not bundle or import an ODBC driver; deployments inject the
approved DB-API ``connect`` callable after installing their reviewed driver.
"""

from __future__ import annotations

import asyncio
import math
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol
from uuid import UUID

from dashboard_api.security.tenant_authorization import (
    AuthorizationDenied,
    AuthorizedSecretResolver,
    CredentialAction,
    CredentialReferenceAuthorizer,
    TenantScope,
)

from .contract import ConnectorError, ConnectorErrorCode, FailureKind, SourceIdentity, map_failure
from .limits import PoolConfig
from .sqlserver import DriverFailure, SqlServerSession


@dataclass(frozen=True, slots=True)
class SqlServerEndpoint:
    """Trusted destination configuration; never populate from a request."""

    server: str
    database: str
    driver: str = "ODBC Driver 18 for SQL Server"
    port: int = 1433
    readable_objects: frozenset[tuple[str, str]] = frozenset()
    discoverable_schemas: frozenset[str] = frozenset()
    discoverable_objects: frozenset[tuple[str, str]] = frozenset()

    def __post_init__(self) -> None:
        if not self.server or any(ch in self.server for ch in "{};\x00"):
            raise ValueError("invalid SQL Server host")
        if not self.database or any(ch in self.database for ch in "{};\x00"):
            raise ValueError("invalid SQL Server database")
        if not self.driver or any(ch in self.driver for ch in "{};\x00"):
            raise ValueError("invalid ODBC driver name")
        if type(self.port) is not int or not 1 <= self.port <= 65535:
            raise ValueError("invalid SQL Server port")
        if len(self.readable_objects) > 256:
            raise ValueError("read-only object grant list is too large")
        if len(self.discoverable_schemas) > 256:
            raise ValueError("metadata schema grant list is too large")
        if len(self.discoverable_objects) > 256:
            raise ValueError("metadata object grant list is too large")
        for schema_name, object_name in self.readable_objects:
            if not schema_name or not object_name or any(
                ch in schema_name + object_name for ch in ";\x00"
            ):
                raise ValueError("invalid read-only object grant")
        if any(not schema_name or any(ch in schema_name for ch in ";\x00") for schema_name in self.discoverable_schemas):
            raise ValueError("invalid metadata schema grant")
        for schema_name, object_name in self.discoverable_objects:
            if not schema_name or not object_name or any(
                ch in schema_name + object_name for ch in ";\x00"
            ):
                raise ValueError("invalid metadata object grant")


@dataclass(frozen=True, slots=True)
class SqlServerCredentials:
    """Decoded short-lived SQL authentication material from the secret store."""

    username: str = field(repr=False)
    password: str = field(repr=False)
    read_only_identity: bool

    def __post_init__(self) -> None:
        if not self.username or not self.password or self.read_only_identity is not True:
            raise ValueError("SQL Server credential must identify a read-only principal")
        if any(ch in self.username + self.password for ch in "\x00"):
            raise ValueError("invalid SQL Server credential")


class DbApiConnection(Protocol):
    def cursor(self) -> Any: ...

    def close(self) -> Any: ...


DbApiConnect = Callable[..., DbApiConnection]
CredentialDecoder = Callable[[str], SqlServerCredentials]


class ReadOnlyPrincipalRejected(Exception):
    """The live SQL principal has an unexpected write-capable permission."""


class OdbcSqlServerSessionProvider:
    """Opens one bounded, tenant-authorized read-only SQL Server session.

    ``endpoints`` is deployment configuration keyed by ``(tenant UUID,
    source ID)``. The resolver atomically revalidates the current source
    revision and secret ownership before returning a secret payload. The
    decoder must turn that payload into a typed credential; it must never
    accept a caller-provided connection string.
    """

    def __init__(
        self,
        *,
        endpoints: Mapping[tuple[UUID, str], SqlServerEndpoint],
        secret_resolver: AuthorizedSecretResolver,
        credential_authorizer: CredentialReferenceAuthorizer,
        credential_decoder: CredentialDecoder,
        connect: DbApiConnect,
    ) -> None:
        self._endpoints = dict(endpoints)
        self._secret_resolver = secret_resolver
        self._credential_authorizer = credential_authorizer
        self._credential_decoder = credential_decoder
        self._connect = connect
        self._slots: dict[int, asyncio.Semaphore] = {}
        self._slots_lock = asyncio.Lock()

    async def open(
        self,
        source: SourceIdentity,
        *,
        scope: TenantScope,
        source_revision: int,
        pool: PoolConfig,
        acquire_timeout_seconds: float,
    ) -> SqlServerSession:
        if (
            not isinstance(scope, TenantScope)
            or source.engine != "sqlserver"
            or source.read_only is not True
            or type(source_revision) is not int
            or source_revision < 1
        ):
            raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)

        endpoint = self._endpoints.get((scope.tenant_id, source.source_id))
        if endpoint is None:
            raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)
        timeout = min(acquire_timeout_seconds, pool.acquire_timeout_seconds)
        deadline = time.monotonic() + timeout
        connection: DbApiConnection | None = None
        slot_transferred = False
        try:
            permitted = await asyncio.wait_for(
                self._credential_authorizer.is_authorized(
                    scope=scope,
                    source_id=source.source_id,
                    secret_ref=source.secret_ref,
                    action=CredentialAction.RESOLVE,
                ),
                timeout=_remaining(deadline),
            )
        except asyncio.TimeoutError:
            raise map_failure(FailureKind.POOL_EXHAUSTED) from None
        except Exception:
            raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED) from None
        if permitted is not True:
            raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED)

        try:
            semaphore = await asyncio.wait_for(
                self._semaphore(pool.max_concurrency), timeout=_remaining(deadline)
            )
        except asyncio.TimeoutError:
            raise map_failure(FailureKind.POOL_EXHAUSTED) from None
        try:
            await asyncio.wait_for(semaphore.acquire(), timeout=_remaining(deadline))
        except asyncio.TimeoutError:
            raise map_failure(FailureKind.POOL_EXHAUSTED) from None

        try:
            secret = await asyncio.wait_for(
                self._secret_resolver.resolve_for_source(
                    scope=scope,
                    source_id=source.source_id,
                    source_revision=source_revision,
                    secret_ref=source.secret_ref,
                ),
                timeout=_remaining(deadline),
            )
            try:
                credentials = self._credential_decoder(secret)
            except Exception:
                raise ConnectorError(ConnectorErrorCode.AUTHENTICATION_FAILED) from None
            if not isinstance(credentials, SqlServerCredentials):
                raise ConnectorError(ConnectorErrorCode.AUTHENTICATION_FAILED)
            connection_string = _build_connection_string(endpoint, credentials)
            # Keep the driver login wait within the request's bounded acquire
            # interval. Async timeout alone cannot stop a blocking DB-API call.
            login_timeout = max(1, math.ceil(_remaining(deadline)))
            open_task = asyncio.create_task(
                asyncio.to_thread(
                    self._connect,
                    connection_string,
                    timeout=login_timeout,
                    autocommit=False,
                )
            )
            try:
                connection = await asyncio.wait_for(
                    asyncio.shield(open_task), timeout=_remaining(deadline)
                )
            except (asyncio.TimeoutError, asyncio.CancelledError):
                # A blocked DB-API connect cannot be interrupted by cancelling
                # its asyncio waiter. Keep the concurrency slot until it has
                # completed and close any late connection before releasing it.
                loop = asyncio.get_running_loop()

                async def close_late(task: asyncio.Task[DbApiConnection]) -> None:
                    try:
                        late_connection = task.result()
                    except BaseException:
                        semaphore.release()
                    else:
                        close_task = asyncio.create_task(
                            asyncio.to_thread(late_connection.close)
                        )
                        close_task.add_done_callback(
                            lambda completed: _release_slot_after_native_task(
                                completed, semaphore
                            )
                        )

                open_task.add_done_callback(lambda task: loop.create_task(close_late(task)))
                slot_transferred = True
                raise
            verification_timeout = _remaining(deadline)
            verify_task = asyncio.create_task(
                asyncio.to_thread(
                    _verify_read_only_principal,
                    connection,
                    verification_timeout,
                    endpoint.readable_objects,
                    endpoint.discoverable_schemas,
                    endpoint.discoverable_objects,
                )
            )
            try:
                await asyncio.wait_for(
                    asyncio.shield(verify_task), timeout=verification_timeout
                )
            except (asyncio.TimeoutError, asyncio.CancelledError):
                # DB-API work in a thread cannot be interrupted by cancelling
                # its asyncio waiter. Transfer the slot and connection cleanup
                # to a completion callback so verification never races close.
                _defer_connection_close_until(verify_task, connection, semaphore)
                connection = None
                slot_transferred = True
                raise
            session = _OdbcSqlServerSession(connection, semaphore)
            connection = None
            slot_transferred = True
            return session
        except asyncio.TimeoutError:
            await _release_failed_open_slot(connection, semaphore, slot_transferred, deadline)
            raise map_failure(FailureKind.POOL_EXHAUSTED) from None
        except ConnectorError:
            await _release_failed_open_slot(connection, semaphore, slot_transferred, deadline)
            raise
        except AuthorizationDenied:
            await _release_failed_open_slot(connection, semaphore, slot_transferred, deadline)
            raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED) from None
        except ReadOnlyPrincipalRejected:
            await _release_failed_open_slot(connection, semaphore, slot_transferred, deadline)
            raise ConnectorError(ConnectorErrorCode.PERMISSION_DENIED) from None
        except asyncio.CancelledError:
            await _release_failed_open_slot(connection, semaphore, slot_transferred, deadline)
            raise
        except Exception:
            await _release_failed_open_slot(connection, semaphore, slot_transferred, deadline)
            raise map_failure(FailureKind.SOURCE_UNAVAILABLE) from None

    async def _semaphore(self, max_concurrency: int) -> asyncio.Semaphore:
        async with self._slots_lock:
            return self._slots.setdefault(max_concurrency, asyncio.Semaphore(max_concurrency))


class _OdbcSqlServerSession:
    def __init__(self, connection: DbApiConnection, semaphore: asyncio.Semaphore) -> None:
        self._connection = connection
        self._semaphore = semaphore
        self._cursor: Any | None = None
        self._closed = False
        self._release_lock = asyncio.Lock()
        self._slot_released = False
        self._native_tasks: set[asyncio.Task[Any]] = set()

    async def fetch(
        self,
        statement: str,
        parameters: Sequence[Any],
        *,
        timeout_seconds: float,
        max_result_bytes: int,
    ) -> Sequence[Mapping[str, Any]]:
        if self._closed:
            raise DriverFailure(FailureKind.SOURCE_UNAVAILABLE)
        try:
            # Shield the worker so caller cancellation cannot make its native
            # lifetime invisible. Close waits for this task before disconnect.
            task = self._start_native(
                asyncio.to_thread(
                    self._fetch_sync,
                    statement,
                    tuple(parameters),
                    timeout_seconds,
                    max_result_bytes,
                )
            )
            return await asyncio.shield(task)
        except asyncio.TimeoutError:
            raise DriverFailure(FailureKind.DEADLINE) from None

    def _fetch_sync(
        self,
        statement: str,
        parameters: tuple[Any, ...],
        timeout_seconds: float,
        max_result_bytes: int,
    ) -> tuple[Mapping[str, Any], ...]:
        cursor = self._connection.cursor()
        self._cursor = cursor
        try:
            # pyodbc and common DB-API ODBC drivers expose cursor.timeout in
            # seconds. The adapter's asyncio deadline remains the finer bound.
            cursor.timeout = max(1, math.ceil(timeout_seconds))
            cursor.execute(statement, *parameters)
            columns = tuple(str(item[0]) for item in cursor.description or ())
            rows: list[Mapping[str, Any]] = []
            used = 0
            while True:
                row = cursor.fetchone()
                if row is None:
                    break
                record = dict(zip(columns, row, strict=True))
                used += _row_size(record)
                if used > max_result_bytes:
                    raise DriverFailure(FailureKind.RESULT_LIMIT)
                rows.append(record)
            return tuple(rows)
        except DriverFailure:
            raise
        except Exception:
            raise DriverFailure(FailureKind.INTERNAL) from None
        finally:
            try:
                cursor.close()
            except Exception:
                pass
            self._cursor = None

    async def cancel(self, *, timeout_seconds: float) -> None:
        if self._closed:
            return
        cursor = self._cursor
        if cursor is not None:
            try:
                task = self._start_native(asyncio.to_thread(cursor.cancel))
                await asyncio.wait_for(
                    asyncio.shield(task), timeout=timeout_seconds
                )
            except Exception:
                # Caller will discard this session; no error detail escapes.
                pass

    async def close(self, *, timeout_seconds: float) -> None:
        async with self._release_lock:
            if self._closed:
                return
            self._closed = True
            close_task = asyncio.create_task(self._close_after_native_work())

            def release_slot(_task: asyncio.Task[Any]) -> None:
                if not self._slot_released:
                    self._slot_released = True
                    self._semaphore.release()

            close_task.add_done_callback(release_slot)
            try:
                await asyncio.wait_for(asyncio.shield(close_task), timeout=timeout_seconds)
            except Exception:
                # If the driver close takes longer than the budget, the slot
                # remains held until its thread returns; it is never reused.
                close_task.add_done_callback(
                    lambda task: task.exception() if not task.cancelled() else None
                )

    def _start_native(self, awaitable: Any) -> asyncio.Task[Any]:
        task = asyncio.create_task(awaitable)
        self._native_tasks.add(task)
        task.add_done_callback(self._native_tasks.discard)
        return task

    async def _close_after_native_work(self) -> None:
        # Keep the concurrency slot while any thread-backed DB-API operation
        # is still alive. A stuck driver call intentionally retains capacity.
        while self._native_tasks:
            await asyncio.gather(*tuple(self._native_tasks), return_exceptions=True)
        await asyncio.to_thread(self._connection.close)


def _build_connection_string(endpoint: SqlServerEndpoint, credentials: SqlServerCredentials) -> str:
    server = f"tcp:{endpoint.server},{endpoint.port}"
    parts = (
        ("DRIVER", endpoint.driver),
        ("SERVER", server),
        ("DATABASE", endpoint.database),
        ("UID", credentials.username),
        ("PWD", credentials.password),
        ("Encrypt", "yes"),
        ("TrustServerCertificate", "no"),
        ("ApplicationIntent", "ReadOnly"),
    )
    return ";".join(f"{key}={_odbc_value(value)}" for key, value in parts) + ";"


def _odbc_value(value: str) -> str:
    # ODBC brace quoting keeps semicolons and braces in passwords as data.
    return "{" + value.replace("}", "}}") + "}"


async def _release_failed_open_slot(
    connection: DbApiConnection | None,
    semaphore: asyncio.Semaphore,
    slot_transferred: bool,
    deadline: float,
) -> None:
    if slot_transferred:
        return
    if connection is not None and await _close_connection(connection, semaphore, deadline):
        return
    semaphore.release()


async def _close_connection(
    connection: DbApiConnection,
    semaphore: asyncio.Semaphore,
    deadline: float,
) -> bool:
    task = asyncio.create_task(asyncio.to_thread(connection.close))
    timeout = min(0.5, max(0, deadline - time.monotonic()))

    def release_after_close(completed: asyncio.Task[Any]) -> None:
        if not completed.cancelled():
            completed.exception()
        semaphore.release()

    task.add_done_callback(release_after_close)
    await asyncio.wait({task}, timeout=timeout)
    return True


def _consume_task_error(task: asyncio.Task[Any]) -> None:
    if not task.cancelled():
        task.exception()


def _release_slot_after_native_task(
    task: asyncio.Task[Any], semaphore: asyncio.Semaphore
) -> None:
    _consume_task_error(task)
    semaphore.release()


def _defer_connection_close_until(
    operation_task: asyncio.Task[Any],
    connection: DbApiConnection,
    semaphore: asyncio.Semaphore,
) -> None:
    """Close only after a timed-out native operation stops using the handle."""

    def close_after_operation(completed: asyncio.Task[Any]) -> None:
        _consume_task_error(completed)
        close_task = asyncio.create_task(asyncio.to_thread(connection.close))
        close_task.add_done_callback(
            lambda finished: _release_slot_after_native_task(finished, semaphore)
        )

    operation_task.add_done_callback(close_after_operation)


def _verify_read_only_principal(
    connection: DbApiConnection,
    timeout_seconds: float,
    readable_objects: frozenset[tuple[str, str]],
    discoverable_schemas: frozenset[str],
    discoverable_objects: frozenset[tuple[str, str]],
) -> None:
    """Require a constrained SQL Server reader identity before returning it.

    SQL Server permissions remain the security boundary. It rejects broad
    reader/writer/owner/admin roles, checks for unexpected
    effective server/database/object permissions, verifies scoped SELECT on
    configured readable objects, and limits metadata visibility to configured
    schemas. Deployment must still use a dedicated principal with no custom
    permissions or metadata-hidden write grants.
    """

    cursor = connection.cursor()
    try:
        cursor.timeout = max(1, math.ceil(timeout_seconds))
        cursor.execute(
            "SELECT IS_ROLEMEMBER('db_datareader'), IS_ROLEMEMBER('db_datawriter'), "
            "IS_ROLEMEMBER('db_owner'), IS_ROLEMEMBER('db_ddladmin'), "
            "IS_ROLEMEMBER('db_securityadmin'), IS_ROLEMEMBER('db_accessadmin'), "
            "IS_ROLEMEMBER('db_backupoperator'), "
            "IS_SRVROLEMEMBER('sysadmin'), IS_SRVROLEMEMBER('securityadmin'), "
            "IS_SRVROLEMEMBER('serveradmin'), IS_SRVROLEMEMBER('setupadmin'), "
            "IS_SRVROLEMEMBER('processadmin'), IS_SRVROLEMEMBER('diskadmin'), "
            "IS_SRVROLEMEMBER('dbcreator'), IS_SRVROLEMEMBER('bulkadmin')"
        )
        row = cursor.fetchone()
        if row is None or len(row) != 15:
            raise ReadOnlyPrincipalRejected("read-only principal could not be verified")
        if any(value != 0 for value in row):
            raise ReadOnlyPrincipalRejected("SQL Server principal is not read-only")
        approved_values = ", ".join("(?, ?)" for _ in readable_objects)
        if approved_values:
            approved_objects_cte = (
                "SELECT schema_name, object_name FROM (VALUES "
                + approved_values
                + ") AS configured(schema_name, object_name)"
            )
        else:
            approved_objects_cte = (
                "SELECT CAST(NULL AS sysname) AS schema_name, "
                "CAST(NULL AS sysname) AS object_name WHERE 1 = 0"
            )
        approved_schema_values = ", ".join("(?)" for _ in discoverable_schemas)
        if approved_schema_values:
            approved_schemas_cte = (
                "SELECT schema_name FROM (VALUES "
                + approved_schema_values
                + ") AS configured(schema_name)"
            )
        else:
            approved_schemas_cte = (
                "SELECT CAST(NULL AS sysname) AS schema_name WHERE 1 = 0"
            )
        metadata_object_values = ", ".join("(?, ?)" for _ in discoverable_objects)
        if metadata_object_values:
            discoverable_objects_cte = (
                "SELECT schema_name, object_name FROM (VALUES "
                + metadata_object_values
                + ") AS configured(schema_name, object_name)"
            )
        else:
            discoverable_objects_cte = (
                "SELECT CAST(NULL AS sysname) AS schema_name, "
                "CAST(NULL AS sysname) AS object_name WHERE 1 = 0"
            )
        approved_parameters = tuple(
            value
            for schema_name, object_name in sorted(readable_objects)
            for value in (schema_name, object_name)
        ) + tuple(sorted(discoverable_schemas)) + tuple(
            value
            for schema_name, object_name in sorted(discoverable_objects)
            for value in (schema_name, object_name)
        )
        cursor.execute(
            "WITH approved_objects AS (" + approved_objects_cte + "), "
            "approved_schemas AS (" + approved_schemas_cte + "), "
            "discoverable_objects AS (" + discoverable_objects_cte + ") "
            "SELECT TOP (1) violation FROM ("
            "SELECT 'server permission' AS violation "
            "FROM sys.fn_my_permissions(NULL, 'SERVER') "
            "WHERE UPPER(permission_name) NOT IN ('CONNECT SQL') "
            "UNION ALL SELECT 'database permission' "
            "FROM sys.fn_my_permissions(NULL, 'DATABASE') "
            "WHERE UPPER(permission_name) NOT IN ('CONNECT') "
            "UNION ALL SELECT 'schema permission' "
            "FROM sys.schemas AS sch "
            "CROSS APPLY sys.fn_my_permissions(QUOTENAME(sch.name), 'SCHEMA') AS perm "
            "LEFT JOIN approved_schemas AS approved "
            "ON approved.schema_name = sch.name "
            "WHERE UPPER(perm.permission_name) NOT IN ('CONNECT', 'VIEW DEFINITION') "
            "OR (UPPER(perm.permission_name) = 'VIEW DEFINITION' AND approved.schema_name IS NULL) "
            "UNION ALL SELECT 'object permission' "
            "FROM sys.objects AS obj "
            "JOIN sys.schemas AS object_schema ON object_schema.schema_id = obj.schema_id "
            "CROSS APPLY sys.fn_my_permissions("
            "QUOTENAME(object_schema.name) + '.' + QUOTENAME(obj.name), 'OBJECT'"
            ") AS perm "
            "LEFT JOIN approved_schemas AS metadata_scope "
            "ON metadata_scope.schema_name = object_schema.name "
            "LEFT JOIN discoverable_objects AS object_metadata_scope "
            "ON object_metadata_scope.schema_name = object_schema.name "
            "AND object_metadata_scope.object_name = obj.name "
            "WHERE UPPER(perm.permission_name) NOT IN ('CONNECT', 'SELECT', 'VIEW DEFINITION') "
            "OR (UPPER(perm.permission_name) = 'VIEW DEFINITION' "
            "AND metadata_scope.schema_name IS NULL "
            "AND object_metadata_scope.schema_name IS NULL) "
            "UNION ALL SELECT 'SELECT outside approved objects' "
            "FROM sys.objects AS obj "
            "JOIN sys.schemas AS sch ON sch.schema_id = obj.schema_id "
            "CROSS APPLY sys.fn_my_permissions("
            "QUOTENAME(sch.name) + '.' + QUOTENAME(obj.name), 'OBJECT'"
            ") AS perm "
            "LEFT JOIN approved_objects AS approved "
            "ON approved.schema_name = sch.name AND approved.object_name = obj.name "
            "WHERE UPPER(perm.permission_name) = 'SELECT' AND approved.schema_name IS NULL"
            ") AS violations",
            *approved_parameters,
        )
        unexpected_permission = cursor.fetchone()
        if unexpected_permission is not None:
            raise ReadOnlyPrincipalRejected("SQL Server principal has unapproved permissions")
        if readable_objects:
            values_clause = ", ".join("(?, ?)" for _ in readable_objects)
            object_parameters = tuple(
                value
                for schema_name, object_name in sorted(readable_objects)
                for value in (schema_name, object_name)
            )
            cursor.execute(
                "SELECT TOP (1) 1 FROM (VALUES "
                + values_clause
                + ") AS approved(schema_name, object_name) "
                "CROSS APPLY (SELECT "
                "HAS_PERMS_BY_NAME(QUOTENAME(approved.schema_name) + '.' + "
                "QUOTENAME(approved.object_name), 'OBJECT', 'SELECT') AS can_select, "
                "HAS_PERMS_BY_NAME(QUOTENAME(approved.schema_name) + '.' + "
                "QUOTENAME(approved.object_name), 'OBJECT', 'INSERT') AS can_insert, "
                "HAS_PERMS_BY_NAME(QUOTENAME(approved.schema_name) + '.' + "
                "QUOTENAME(approved.object_name), 'OBJECT', 'UPDATE') AS can_update, "
                "HAS_PERMS_BY_NAME(QUOTENAME(approved.schema_name) + '.' + "
                "QUOTENAME(approved.object_name), 'OBJECT', 'DELETE') AS can_delete) AS perms "
                "WHERE COALESCE(perms.can_select, 0) <> 1 "
                "OR COALESCE(perms.can_insert, 0) = 1 "
                "OR COALESCE(perms.can_update, 0) = 1 "
                "OR COALESCE(perms.can_delete, 0) = 1",
                *object_parameters,
            )
            if cursor.fetchone() is not None:
                raise ReadOnlyPrincipalRejected("SQL Server object grants do not match read policy")
    finally:
        try:
            cursor.close()
        except Exception:
            pass


def _row_size(row: Mapping[str, Any]) -> int:
    # The adapter applies canonical serialized size validation once more; this
    # incremental estimate prevents unbounded materialization by the driver.
    try:
        import json

        return len(json.dumps(row, default=str, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    except Exception:
        raise DriverFailure(FailureKind.INTERNAL) from None


def _remaining(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise asyncio.TimeoutError
    return remaining
