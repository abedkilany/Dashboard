"""Bounded execution over the approved engine-neutral analytics query port.

The executor is an analytical-store adapter, never a customer-source connector.
It must honor task cancellation by cancelling/closing native work before it
returns. Authorization is resolved and checked again for every page request.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import math
import time
from collections.abc import Awaitable
from dataclasses import dataclass
from enum import StrEnum
from typing import Callable, TypeVar
from uuid import UUID

from pydantic import ValidationError

from dashboard_api.analytics.contracts import (
    AccessAction,
    AccessGrant,
    AnalyticsDataset,
    AnalyticsOperationControl,
    AnalyticsOperationLimits,
    AnalyticsQuery,
    AnalyticsAuthorizationPort,
    AnalyticsQueryExecutor,
    AnalyticsQueryPage,
    AuthorizationDenied,
    ContractViolation,
    ContractViolationCode,
    assert_authorized,
    assert_operation_active,
    validate_query_page,
    validate_query_request,
)
from dashboard_api.security.tenant_authorization import TenantScope

_TOKEN_VERSION = "q1"
_TOKEN_MAX_LENGTH = 4096
_Result = TypeVar("_Result")


class QueryExecutionCode(StrEnum):
    INVALID_CURSOR = "ANALYTICS_CURSOR_INVALID"
    DEADLINE_EXCEEDED = "ANALYTICS_DEADLINE_EXCEEDED"
    EXECUTION_UNAVAILABLE = "ANALYTICS_EXECUTION_UNAVAILABLE"
    ORDER_REQUIRED = "ANALYTICS_DETERMINISTIC_ORDER_REQUIRED"
    CONCURRENCY_LIMIT = "ANALYTICS_CONCURRENCY_LIMIT_EXCEEDED"
    CANCELLATION_UNSETTLED = "ANALYTICS_CANCELLATION_UNSETTLED"


class QueryExecutionError(Exception):
    """Stable, diagnostic-free query failure suitable for API error mapping."""

    def __init__(self, code: QueryExecutionCode, *, pending_operation=None) -> None:
        self.code = code
        self.pending_operation = pending_operation
        super().__init__(code.value)

    def __str__(self) -> str:
        return self.code.value


@dataclass(frozen=True, slots=True)
class _CursorState:
    tenant: str
    subject_digest: str
    dataset: tuple[str, str, int, int]
    authorization_revision: int
    query_digest: str
    page_size: int
    rows_returned: int
    storage_cursor: str
    expires_at: int


class _OperationPendingCancellation(asyncio.CancelledError):
    """Caller cancellation whose child operation still holds its admission slot."""

    def __init__(self, operation) -> None:
        self.operation = operation
        super().__init__()


class _FencedCancellation:
    """Combines caller cancellation with an internal timeout/cancel fence."""

    def __init__(self, caller_signal) -> None:
        self._caller_signal = caller_signal
        self._fenced = asyncio.Event()

    def is_set(self) -> bool:
        return self._fenced.is_set() or self._caller_signal.is_set()

    def fence(self) -> None:
        self._fenced.set()


class QueryCursorCodec:
    """Versioned MAC-protected cursors bound to caller, grant, query and page.

    The payload is an opaque continuation envelope, not an authorization
    credential. Each use still performs current server-side authorization.
    The underlying storage continuation must itself be an opaque, non-sensitive
    token; this codec guarantees integrity and context binding, not secrecy.
    """

    def __init__(
        self,
        *,
        key: bytes,
        ttl_seconds: int = 300,
        clock: Callable[[], float] = time.time,
    ) -> None:
        if not isinstance(key, bytes) or len(key) < 32:
            raise ValueError("cursor signing key must contain at least 32 bytes")
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= 3600:
            raise ValueError("cursor lifetime is outside the allowed range")
        self._key = key
        self._ttl_seconds = ttl_seconds
        self._clock = clock

    def issue(
        self,
        *,
        scope: TenantScope,
        grant: AccessGrant,
        request: AnalyticsQuery,
        storage_cursor: str,
        rows_returned: int,
    ) -> str:
        claims = {
            "v": 1,
            "tenant": str(scope.tenant_id),
            "subject": _digest(scope.subject),
            "dataset": _dataset_tuple(request),
            "authorization_revision": grant.authorization_revision,
            "query": _query_digest(request),
            "page_size": request.page_size,
            "rows_returned": rows_returned,
            "storage_cursor": storage_cursor,
            "expires_at": int(self._clock()) + self._ttl_seconds,
        }
        payload = json.dumps(claims, sort_keys=True, separators=(",", ":")).encode("utf-8")
        encoded_payload = _b64encode(payload)
        signature = hmac.new(self._key, f"{_TOKEN_VERSION}.{encoded_payload}".encode(), hashlib.sha256).digest()
        token = f"{_TOKEN_VERSION}.{encoded_payload}.{_b64encode(signature)}"
        if len(token) > _TOKEN_MAX_LENGTH:
            raise QueryExecutionError(QueryExecutionCode.INVALID_CURSOR)
        return token

    def read(
        self,
        token: str,
        *,
        scope: TenantScope,
        grant: AccessGrant,
        request: AnalyticsQuery,
    ) -> _CursorState:
        try:
            if not isinstance(token, str) or len(token) > _TOKEN_MAX_LENGTH:
                raise ValueError
            version, encoded_payload, encoded_signature = token.split(".")
            if version != _TOKEN_VERSION:
                raise ValueError
            supplied_signature = _b64decode(encoded_signature)
            expected_signature = hmac.new(
                self._key,
                f"{version}.{encoded_payload}".encode(),
                hashlib.sha256,
            ).digest()
            if not hmac.compare_digest(supplied_signature, expected_signature):
                raise ValueError
            payload = json.loads(_b64decode(encoded_payload))
            if not isinstance(payload, dict) or payload.get("v") != 1:
                raise ValueError
            dataset_value = payload["dataset"]
            if not isinstance(dataset_value, list) or len(dataset_value) != 4:
                raise ValueError
            state = _CursorState(
                tenant=payload["tenant"],
                subject_digest=payload["subject"],
                dataset=(dataset_value[0], dataset_value[1], dataset_value[2], dataset_value[3]),
                authorization_revision=payload["authorization_revision"],
                query_digest=payload["query"],
                page_size=payload["page_size"],
                rows_returned=payload["rows_returned"],
                storage_cursor=payload["storage_cursor"],
                expires_at=payload["expires_at"],
            )
            if (
                type(state.expires_at) is not int
                or state.expires_at <= int(self._clock())
                or type(state.authorization_revision) is not int
                or type(state.page_size) is not int
                or type(state.rows_returned) is not int
                or state.rows_returned < 0
                or not isinstance(state.storage_cursor, str)
                or not state.storage_cursor
            ):
                raise ValueError
            if (
                state.tenant != str(scope.tenant_id)
                or state.subject_digest != _digest(scope.subject)
                or state.dataset != _dataset_tuple(request)
                or state.authorization_revision != grant.authorization_revision
                or state.query_digest != _query_digest(request)
                or state.page_size != request.page_size
            ):
                raise ValueError
            return state
        except (KeyError, TypeError, ValueError, UnicodeError, json.JSONDecodeError, RecursionError):
            raise QueryExecutionError(QueryExecutionCode.INVALID_CURSOR) from None


class BoundedAnalyticsQueryService:
    """Authorize, bound, execute, validate and wrap one query page.

    Concurrency ceilings are required configuration, have no implicit default,
    and reject work immediately rather than accumulating a wait queue. They
    apply per tenant, per `(tenant, source ID)`, and across this service
    instance. A multi-process deployment needs a shared admission coordinator
    to claim fleet-wide caps. Numeric maxima are defensive implementation
    ceilings, not approved performance targets.

    The executor must provide snapshot-stable pages at the authorized dataset
    revision and apply a deterministic unique tie-breaker after caller sort
    fields. It must be read-only and settle native work before propagating
    cancellation. The service never connects to source databases.
    """

    def __init__(
        self,
        *,
        authorization: AnalyticsAuthorizationPort,
        executor: AnalyticsQueryExecutor,
        cursors: QueryCursorCodec,
        max_concurrent_per_tenant: int,
        max_concurrent_per_source: int,
        max_concurrent_total: int,
        cancellation_grace_seconds: float = 0.1,
    ) -> None:
        if (
            type(max_concurrent_per_tenant) is not int
            or type(max_concurrent_per_source) is not int
            or type(max_concurrent_total) is not int
            or not 1 <= max_concurrent_per_tenant <= 32
            or not 1 <= max_concurrent_per_source <= 32
            or not 1 <= max_concurrent_total <= 256
            or type(cancellation_grace_seconds) not in (int, float)
            or not math.isfinite(cancellation_grace_seconds)
            or not 0.01 <= cancellation_grace_seconds <= 1.0
        ):
            raise ValueError("query concurrency limits are invalid or exceed implementation ceilings")
        self._authorization = authorization
        self._executor = executor
        self._cursors = cursors
        self._max_concurrent_per_tenant = max_concurrent_per_tenant
        self._max_concurrent_per_source = max_concurrent_per_source
        self._max_concurrent_total = max_concurrent_total
        self._cancellation_grace_seconds = float(cancellation_grace_seconds)
        self._tenant_inflight: dict[UUID, int] = {}
        self._source_inflight: dict[tuple[UUID, str], int] = {}
        self._total_inflight = 0

    async def execute_page(
        self,
        *,
        scope: TenantScope,
        request: AnalyticsQuery,
        control: AnalyticsOperationControl,
    ) -> AnalyticsQueryPage:
        started_at = time.monotonic()
        if type(control) is not AnalyticsOperationControl:
            raise ContractViolation(ContractViolationCode.REQUEST_LIMIT)
        validated_limits = _validated_limits(control.limits)
        _validate_cancellation_signal(control.cancellation)
        validated_request = _validated_request(request)
        if not isinstance(scope, TenantScope):
            raise AuthorizationDenied("analytics access denied")
        bounded_control = AnalyticsOperationControl(
            limits=validated_limits,
            cancellation=_FencedCancellation(control.cancellation),
        )
        self._reserve(scope, validated_request.dataset.source_id)
        retain_slot = False
        try:
            return await self._execute_page(
                scope=scope,
                request=validated_request,
                control=bounded_control,
                started_at=started_at,
            )
        except _OperationPendingCancellation as error:
            retain_slot = True
            self._release_after_settlement(
                scope,
                validated_request.dataset.source_id,
                error.operation,
            )
            raise
        except QueryExecutionError as error:
            if error.pending_operation is not None:
                retain_slot = True
                self._release_after_settlement(
                    scope,
                    validated_request.dataset.source_id,
                    error.pending_operation,
                )
            raise
        finally:
            if not retain_slot:
                self._release(scope, validated_request.dataset.source_id)

    def _reserve(self, scope: TenantScope, source_id: str) -> None:
        tenant_count = self._tenant_inflight.get(scope.tenant_id, 0)
        source_key = (scope.tenant_id, source_id)
        source_count = self._source_inflight.get(source_key, 0)
        if (
            tenant_count >= self._max_concurrent_per_tenant
            or source_count >= self._max_concurrent_per_source
            or self._total_inflight >= self._max_concurrent_total
        ):
            raise QueryExecutionError(QueryExecutionCode.CONCURRENCY_LIMIT)
        self._tenant_inflight[scope.tenant_id] = tenant_count + 1
        self._source_inflight[source_key] = source_count + 1
        self._total_inflight += 1

    def _release(self, scope: TenantScope, source_id: str) -> None:
        tenant_count = self._tenant_inflight[scope.tenant_id] - 1
        source_key = (scope.tenant_id, source_id)
        source_count = self._source_inflight[source_key] - 1
        if tenant_count:
            self._tenant_inflight[scope.tenant_id] = tenant_count
        else:
            del self._tenant_inflight[scope.tenant_id]
        if source_count:
            self._source_inflight[source_key] = source_count
        else:
            del self._source_inflight[source_key]
        self._total_inflight -= 1

    def _release_after_settlement(self, scope: TenantScope, source_id: str, operation) -> None:
        operation.add_done_callback(_consume_detached_result)
        operation.add_done_callback(lambda _: self._release(scope, source_id))

    async def _execute_page(
        self,
        *,
        scope: TenantScope,
        request: AnalyticsQuery,
        control: AnalyticsOperationControl,
        started_at: float,
    ) -> AnalyticsQueryPage:
        limits = control.limits
        bounded_control = AnalyticsOperationControl(limits=limits, cancellation=control.cancellation)
        assert_operation_active(bounded_control)

        try:
            remaining = limits.deadline_seconds - (time.monotonic() - started_at)
            if remaining <= 0:
                raise QueryExecutionError(QueryExecutionCode.DEADLINE_EXCEEDED)
            grant = await _run_bounded(
                self._authorization.authorize(
                    scope=scope,
                    dataset=request.dataset,
                    action=AccessAction.QUERY,
                    control=bounded_control,
                ),
                cancellation=bounded_control.cancellation,
                deadline_seconds=remaining,
                cancellation_grace_seconds=self._cancellation_grace_seconds,
            )
        except (AuthorizationDenied, ContractViolation, QueryExecutionError):
            raise
        except asyncio.CancelledError:
            raise
        except Exception:
            raise AuthorizationDenied("analytics access denied") from None

        if not isinstance(grant, AccessGrant):
            raise AuthorizationDenied("analytics access denied")
        grant = _validated_grant(grant)
        assert_authorized(
            grant=grant,
            scope=scope,
            dataset=request.dataset,
            action=AccessAction.QUERY,
        )
        validate_query_request(
            scope=scope,
            grant=grant,
            request=request,
            control=bounded_control,
        )

        cursor_state: _CursorState | None = None
        provider_cursor = None
        if request.cursor is not None:
            cursor_state = self._cursors.read(
                request.cursor,
                scope=scope,
                grant=grant,
                request=request,
            )
            provider_cursor = cursor_state.storage_cursor

        provider_request = request.model_copy(update={"cursor": provider_cursor})
        validate_query_request(
            scope=scope,
            grant=grant,
            request=provider_request,
            control=bounded_control,
        )

        try:
            remaining = limits.deadline_seconds - (time.monotonic() - started_at)
            if remaining <= 0:
                raise QueryExecutionError(QueryExecutionCode.DEADLINE_EXCEEDED)
            page = await _run_bounded(
                self._executor.execute(
                    scope=scope,
                    grant=grant,
                    request=provider_request,
                    control=bounded_control,
                ),
                cancellation=bounded_control.cancellation,
                deadline_seconds=remaining,
                cancellation_grace_seconds=self._cancellation_grace_seconds,
            )
        except (asyncio.CancelledError, AuthorizationDenied, ContractViolation, QueryExecutionError):
            raise
        except Exception:
            raise QueryExecutionError(QueryExecutionCode.EXECUTION_UNAVAILABLE) from None

        try:
            remaining = limits.deadline_seconds - (time.monotonic() - started_at)
            if remaining <= 0:
                raise QueryExecutionError(QueryExecutionCode.DEADLINE_EXCEEDED)
            current_grant = await _run_bounded(
                self._authorization.authorize(
                    scope=scope,
                    dataset=request.dataset,
                    action=AccessAction.QUERY,
                    control=bounded_control,
                ),
                cancellation=bounded_control.cancellation,
                deadline_seconds=remaining,
                cancellation_grace_seconds=self._cancellation_grace_seconds,
            )
        except (AuthorizationDenied, ContractViolation, QueryExecutionError, asyncio.CancelledError):
            raise
        except Exception:
            raise AuthorizationDenied("analytics access denied") from None
        if not isinstance(current_grant, AccessGrant):
            raise AuthorizationDenied("analytics access denied")
        current_grant = _validated_grant(current_grant)
        assert_authorized(
            grant=current_grant,
            scope=scope,
            dataset=request.dataset,
            action=AccessAction.QUERY,
        )
        if current_grant.authorization_revision != grant.authorization_revision:
            raise AuthorizationDenied("analytics access denied")
        grant = current_grant

        if not isinstance(page, AnalyticsQueryPage):
            raise ContractViolation(ContractViolationCode.RESULT_SHAPE)
        expected_columns = (*request.field_ids, *(item.output_id for item in request.aggregates))
        validate_query_page(
            scope=scope,
            grant=grant,
            dataset=request.dataset,
            action=AccessAction.QUERY,
            expected_columns=expected_columns,
            page=page,
            control=bounded_control,
        )

        rows_returned = (cursor_state.rows_returned if cursor_state else 0) + len(page.rows)
        if rows_returned > limits.max_rows:
            raise ContractViolation(ContractViolationCode.RESULT_LIMIT)
        if len(page.rows) > request.page_size:
            raise ContractViolation(ContractViolationCode.RESULT_LIMIT)

        client_cursor = None
        if page.next_cursor is not None:
            if not page.rows or page.next_cursor == provider_cursor:
                raise ContractViolation(ContractViolationCode.RESULT_SHAPE)
            if not request.order_by:
                raise QueryExecutionError(QueryExecutionCode.ORDER_REQUIRED)
            if rows_returned >= limits.max_rows:
                raise ContractViolation(ContractViolationCode.RESULT_LIMIT)
            client_cursor = self._cursors.issue(
                scope=scope,
                grant=grant,
                request=request.model_copy(update={"cursor": None}),
                storage_cursor=page.next_cursor,
                rows_returned=rows_returned,
            )

        response = page.model_copy(update={"next_cursor": client_cursor, "encoded_bytes": 0})
        response = response.model_copy(update={"encoded_bytes": response.canonical_payload_bytes()})
        validate_query_page(
            scope=scope,
            grant=grant,
            dataset=request.dataset,
            action=AccessAction.QUERY,
            expected_columns=expected_columns,
            page=response,
            control=bounded_control,
        )
        assert_operation_active(bounded_control)
        if time.monotonic() - started_at >= limits.deadline_seconds:
            raise QueryExecutionError(QueryExecutionCode.DEADLINE_EXCEEDED)
        return response


async def _run_bounded(
    awaitable: Awaitable[_Result],
    *,
    cancellation,
    deadline_seconds: float,
    cancellation_grace_seconds: float,
) -> _Result:
    operation = asyncio.create_task(awaitable)
    cancellation_watch = asyncio.create_task(_wait_for_cancellation(cancellation))
    try:
        done, _ = await asyncio.wait(
            {operation, cancellation_watch},
            timeout=deadline_seconds,
            return_when=asyncio.FIRST_COMPLETED,
        )
        if cancellation_watch in done or cancellation.is_set():
            cancellation.fence()
            operation.cancel()
            if not await _settle_cancelled_operation(operation, cancellation_grace_seconds):
                raise _OperationPendingCancellation(operation)
            raise asyncio.CancelledError
        if operation not in done:
            cancellation.fence()
            operation.cancel()
            if not await _settle_cancelled_operation(operation, cancellation_grace_seconds):
                raise QueryExecutionError(
                    QueryExecutionCode.CANCELLATION_UNSETTLED,
                    pending_operation=operation,
                )
            raise QueryExecutionError(QueryExecutionCode.DEADLINE_EXCEEDED)
        return operation.result()
    except _OperationPendingCancellation:
        raise
    except asyncio.CancelledError:
        if operation.done():
            raise
        cancellation.fence()
        operation.cancel()
        if not await _settle_cancelled_operation(operation, cancellation_grace_seconds):
            raise _OperationPendingCancellation(operation) from None
        raise
    finally:
        cancellation_watch.cancel()
        await asyncio.gather(cancellation_watch, return_exceptions=True)


async def _settle_cancelled_operation(operation: asyncio.Task, grace_seconds: float) -> bool:
    """Wait only for the configured grace; never expose a late operation result."""

    if operation.done():
        await asyncio.gather(operation, return_exceptions=True)
        return True
    done, _ = await asyncio.wait({operation}, timeout=grace_seconds)
    if not done:
        return False
    await asyncio.gather(operation, return_exceptions=True)
    return True


def _consume_detached_result(operation: asyncio.Task) -> None:
    """Consume a fenced task's late result/exception without surfacing details."""

    try:
        operation.result()
    except BaseException:
        pass


async def _wait_for_cancellation(signal) -> None:
    wait_method = getattr(signal, "wait", None)
    if callable(wait_method):
        await wait_method()
        return
    while not signal.is_set():
        await asyncio.sleep(0.01)


def _validated_limits(limits: AnalyticsOperationLimits) -> AnalyticsOperationLimits:
    try:
        if type(limits) is not AnalyticsOperationLimits:
            raise ValueError
        return AnalyticsOperationLimits.model_validate(limits.model_dump(), strict=True)
    except (TypeError, ValueError, ValidationError):
        raise ContractViolation(ContractViolationCode.REQUEST_LIMIT) from None


def _validate_cancellation_signal(signal) -> None:
    """Reject malformed cancellation ports before reserving capacity or I/O."""
    try:
        is_set = getattr(signal, "is_set", None)
        if not callable(is_set) or type(is_set()) is not bool:
            raise ValueError
    except Exception:
        raise ContractViolation(ContractViolationCode.REQUEST_LIMIT) from None


def _validated_request(request: AnalyticsQuery) -> AnalyticsQuery:
    try:
        if type(request) is not AnalyticsQuery:
            raise ValueError
        return AnalyticsQuery.model_validate(request.model_dump(), strict=True)
    except (TypeError, ValueError, ValidationError):
        raise ContractViolation(ContractViolationCode.REQUEST_LIMIT) from None


def _validated_grant(grant: AccessGrant) -> AccessGrant:
    try:
        if type(grant) is not AccessGrant:
            raise ValueError
        if type(grant.dataset) is not AnalyticsDataset:
            raise ValueError
        dataset = AnalyticsDataset.model_validate(grant.dataset.model_dump(), strict=True)
        return AccessGrant(
            scope=grant.scope,
            dataset=dataset,
            actions=grant.actions,
            grant_id=grant.grant_id,
            authorization_revision=grant.authorization_revision,
        )
    except (TypeError, ValueError, ValidationError):
        raise AuthorizationDenied("analytics access denied") from None


def _dataset_tuple(request: AnalyticsQuery) -> tuple[str, str, int, int]:
    dataset = request.dataset
    return (dataset.dataset_id, dataset.source_id, dataset.source_revision, dataset.dataset_revision)


def _query_digest(request: AnalyticsQuery) -> str:
    canonical = request.model_copy(update={"cursor": None}).model_dump_json(exclude={"cursor"})
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _b64encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    padding = "=" * ((4 - len(value) % 4) % 4)
    return base64.b64decode(value + padding, altchars=b"-_", validate=True)
