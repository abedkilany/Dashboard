"""Bound provider waits for incremental synchronization.

Provider tasks are fenced before cancellation. Their values are never exposed
after the request deadline or cancellation, even if a provider finishes late.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

_Result = TypeVar("_Result")
_DETACHED_OPERATIONS: set[asyncio.Task] = set()
_COMMIT_FENCES: dict[tuple[int, object], asyncio.Task] = {}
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


def pending_commit(storage: object, key: object) -> asyncio.Task | None:
    """Return the pending task shared by coordinators using this storage object."""

    registry_key = (id(storage), key)
    task = _COMMIT_FENCES.get(registry_key)
    if task is not None and task.done():
        _COMMIT_FENCES.pop(registry_key, None)
        return None
    return task


def retain_commit_fence(storage: object, key: object, task: asyncio.Task) -> None:
    """Fence one storage identity until its atomic commit task settles."""

    registry_key = (id(storage), key)
    _COMMIT_FENCES[registry_key] = task

    def clear_fence(settled: asyncio.Task) -> None:
        if _COMMIT_FENCES.get(registry_key) is settled:
            _COMMIT_FENCES.pop(registry_key, None)

    task.add_done_callback(clear_fence)


async def run_provider_bounded(
    awaitable: Awaitable[_Result],
    *,
    cancellation: FencedCancellation,
    deadline_at: float,
    cancellation_grace_seconds: float,
    on_pending: Callable[[asyncio.Task], None] | None = None,
) -> _Result:
    """Return only timely values; cancel and fence providers on every exit."""

    remaining = deadline_at - asyncio.get_running_loop().time()
    if remaining <= 0:
        cancellation.fence()
        close = getattr(awaitable, "close", None)
        if callable(close):
            close()
        raise ProviderDeadlineExceeded
    operation = asyncio.create_task(awaitable)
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
