"""Bound provider waits for incremental synchronization.

Provider tasks are fenced before cancellation. Their values are never exposed
after the request deadline or cancellation, even if a provider finishes late.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar
from threading import Lock

_Result = TypeVar("_Result")
_DETACHED_OPERATIONS: set[asyncio.Task] = set()
_COMMIT_FENCES: dict[tuple[int, object], tuple[object, object]] = {}
_COMMIT_LOCK = Lock()
CANCELLATION_GRACE_SECONDS = 0.1


class ProviderDeadlineExceeded(Exception):
    """A provider did not produce a result before the caller's deadline."""


class ProviderOperationPending(asyncio.CancelledError):
    """A cancelled provider did not settle within the cancellation grace."""

    def __init__(self, operation: asyncio.Task) -> None:
        self.operation = operation
        super().__init__("provider operation remains fenced")


class FencedCancellation:
    """Combines the caller signal with an internal late-result fence."""

    def __init__(self, caller_signal) -> None:
        self._caller_signal = caller_signal
        self._fenced = asyncio.Event()

    def is_set(self) -> bool:
        return self._fenced.is_set() or self._caller_signal.is_set()

    def fence(self) -> None:
        self._fenced.set()


def pending_commit(storage: object, key: object) -> bool:
    """A storage identity is busy from reservation until task settlement."""
    with _COMMIT_LOCK:
        return (id(storage), key) in _COMMIT_FENCES


def reserve_commit(storage: object, key: object) -> object | None:
    """Atomically acquire before dispatch, retaining the storage identity."""
    registry_key = (id(storage), key)
    with _COMMIT_LOCK:
        if registry_key in _COMMIT_FENCES:
            return None
        token = object()
        _COMMIT_FENCES[registry_key] = (storage, token)
        return token


def release_commit(storage: object, key: object, token: object) -> None:
    registry_key = (id(storage), key)
    with _COMMIT_LOCK:
        entry = _COMMIT_FENCES.get(registry_key)
        if entry is not None and entry[1] is token:
            del _COMMIT_FENCES[registry_key]


async def run_provider_bounded(
    awaitable: Awaitable[_Result],
    *,
    cancellation: FencedCancellation,
    deadline_at: float,
    cancellation_grace_seconds: float,
    on_pending: Callable[[asyncio.Task], None] | None = None,
    on_started: Callable[[asyncio.Task], None] | None = None,
) -> _Result:
    """Return only timely values; cancel and fence providers on every exit."""

    remaining = deadline_at - asyncio.get_running_loop().time()
    if remaining <= 0 or cancellation.is_set():
        cancellation.fence()
        close = getattr(awaitable, "close", None)
        if callable(close):
            close()
        if remaining <= 0:
            raise ProviderDeadlineExceeded
        raise asyncio.CancelledError
    operation = asyncio.create_task(awaitable)
    if on_started is not None:
        on_started(operation)
    cancellation_watch = asyncio.create_task(_wait_for_cancellation(cancellation))
    try:
        done, _ = await asyncio.wait(
            {operation, cancellation_watch},
            timeout=remaining,
            return_when=asyncio.FIRST_COMPLETED,
        )
        if cancellation_watch in done or cancellation.is_set():
            cancellation.fence()
            operation.cancel()
            if not await _settle(operation, cancellation_grace_seconds):
                _retain_pending(operation, on_pending)
                raise ProviderOperationPending(operation)
            raise asyncio.CancelledError
        if operation not in done or asyncio.get_running_loop().time() >= deadline_at:
            cancellation.fence()
            operation.cancel()
            if not await _settle(operation, cancellation_grace_seconds):
                _retain_pending(operation, on_pending)
            raise ProviderDeadlineExceeded
        return operation.result()
    except ProviderOperationPending:
        raise
    except asyncio.CancelledError:
        if operation.done():
            raise
        cancellation.fence()
        operation.cancel()
        if not await _settle(operation, cancellation_grace_seconds):
            _retain_pending(operation, on_pending)
            raise ProviderOperationPending(operation) from None
        raise
    finally:
        # Even repeated caller cancellation must not abandon a live provider.
        if not operation.done():
            cancellation.fence()
            operation.cancel()
            _retain_pending(operation, on_pending)
        elif operation.cancelled() is False:
            _consume_detached_result(operation)
        cancellation_watch.cancel()
        await asyncio.gather(cancellation_watch, return_exceptions=True)


async def _settle(operation: asyncio.Task, grace_seconds: float) -> bool:
    if operation.done():
        await asyncio.gather(operation, return_exceptions=True)
        return True
    done, _ = await asyncio.wait({operation}, timeout=grace_seconds)
    if not done:
        return False
    await asyncio.gather(operation, return_exceptions=True)
    return True


def _retain_pending(
    operation: asyncio.Task,
    on_pending: Callable[[asyncio.Task], None] | None,
) -> None:
    if operation in _DETACHED_OPERATIONS:
        return
    _DETACHED_OPERATIONS.add(operation)
    operation.add_done_callback(_consume_detached_result)
    if on_pending is not None:
        on_pending(operation)


def _consume_detached_result(operation: asyncio.Task) -> None:
    _DETACHED_OPERATIONS.discard(operation)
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
