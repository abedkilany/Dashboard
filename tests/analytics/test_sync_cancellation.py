"""Synthetic sync deadline/cancellation cases; authored only, NOT_RUN."""

import asyncio
from datetime import datetime, timezone
from uuid import UUID

import pytest

from dashboard_api.analytics.contracts import (
    AccessAction,
    AccessGrant,
    AnalyticsCell,
    AnalyticsDataset,
    AnalyticsFieldValue,
    AnalyticsOperationControl,
    AnalyticsOperationLimits,
    StoredAnalyticsRow,
)
from dashboard_api.analytics.sync import (
    IncrementalSync,
    SourceChangePage,
    SyncChange,
    SyncCheckpoint,
    SyncCommitReceipt,
    SyncFreshness,
    SyncIssue,
    SyncOperation,
)
from dashboard_api.security.tenant_authorization import TenantScope


SCOPE = TenantScope(tenant_id=UUID(int=411), subject="sync-cancel-user")
DATASET = AnalyticsDataset(
    dataset_id="cancel-dataset",
    source_id="cancel-source",
    source_revision=2,
    dataset_revision=3,
)
NOW = datetime(2026, 12, 5, 22, 0, tzinfo=timezone.utc)


def control(*, deadline: float = 1.0):
    return AnalyticsOperationControl(
        limits=AnalyticsOperationLimits(
            deadline_seconds=deadline,
            max_rows=10,
            max_bytes=10_000,
            max_page_size=5,
            max_fields=4,
            max_filters=1,
        ),
        cancellation=asyncio.Event(),
    )


def one_change_page(*, after: int = 0, sequence: int = 1) -> SourceChangePage:
    row = StoredAnalyticsRow(
        row_id=f"row-{sequence}",
        fields=(AnalyticsFieldValue(field_id="amount", cell=AnalyticsCell.present(sequence)),),
    )
    change = SyncChange(
        sequence=sequence,
        event_id=f"event-{sequence}",
        operation=SyncOperation.UPSERT,
        row_id=row.row_id,
        row=row,
    )
    return SourceChangePage(
        dataset=DATASET,
        after_sequence=after,
        next_sequence=sequence,
        source_watermark=sequence,
        source_as_of=NOW,
        changes=(change,),
        has_more=False,
    )


def empty_complete_page(*, after: int) -> SourceChangePage:
    return SourceChangePage(
        dataset=DATASET,
        after_sequence=after,
        next_sequence=after,
        source_watermark=after,
        source_as_of=NOW,
        changes=(),
        has_more=False,
    )


class CancellationResistant:
    def __init__(self, *, result=None):
        self.entered = asyncio.Event()
        self.release = asyncio.Event()
        self.result = result
        self.controls = []
        self.calls = 0

    async def wait(self, control):
        self.calls += 1
        self.controls.append(control)
        self.entered.set()
        while not self.release.is_set():
            try:
                await self.release.wait()
            except asyncio.CancelledError:
                continue
        return self.result


class FakeAuthorization:
    def __init__(self, gate=None):
        self.gate = gate
        self.calls = 0

    async def authorize(self, *, scope, dataset, action, control):
        self.calls += 1
        if self.gate is not None:
            return await self.gate.wait(control)
        return AccessGrant(
            scope=scope,
            dataset=dataset,
            actions=frozenset({AccessAction.WRITE_ANALYTICAL}),
            grant_id="grant-sync-cancel",
            authorization_revision=1,
        )


class FakeSource:
    def __init__(self, pages, gate=None):
        self.pages = list(pages)
        self.gate = gate
        self.calls = []

    async def read_changes(self, *, scope, dataset, after_sequence, limit, control):
        self.calls.append((after_sequence, control))
        if self.gate is not None:
            return await self.gate.wait(control)
        return self.pages.pop(0)


class FakeStorage:
    def __init__(self, *, checkpoint_gate=None, commit_gate=None):
        self.checkpoint_gate = checkpoint_gate
        self.commit_gate = commit_gate
        self.checkpoint = None
        self.load_calls = 0
        self.commit_calls = []
        self.rows = {}
        self.commit_settled = asyncio.Event()

    async def load_checkpoint(self, *, scope, grant, dataset, control):
        self.load_calls += 1
        if self.checkpoint_gate is not None:
            return await self.checkpoint_gate.wait(control)
        return self.checkpoint

    async def commit_batch(self, *, scope, grant, request, control):
        self.commit_calls.append(request)
        if self.commit_gate is not None:
            await self.commit_gate.wait(control)
        for item in request.changes:
            if item.operation is SyncOperation.UPSERT:
                self.rows[item.row_id] = item.row
        self.checkpoint = SyncCheckpoint(
            dataset=request.dataset,
            last_sequence=request.next_sequence,
            observed_source_as_of=request.source_as_of,
            complete_through_sequence=request.source_watermark,
            fresh_source_as_of=request.source_as_of,
            fresh_committed_at=request.committed_at,
        )
        receipt = SyncCommitReceipt(
            checkpoint=self.checkpoint,
            processed_changes=len(request.changes),
            applied_changes=len(request.changes),
            duplicate=False,
        )
        self.commit_settled.set()
        return receipt


def service(source, storage, authorization=None):
    return IncrementalSync(
        authorization=authorization or FakeAuthorization(),
        source=source,
        storage=storage,
        clock=lambda: NOW,
    )


def run(coroutine):
    return asyncio.run(coroutine)


@pytest.mark.parametrize("provider", ["authorization", "checkpoint", "source"])
def test_caller_cancellation_returns_without_waiting_for_resistant_read_provider(provider):
    async def scenario():
        gate = CancellationResistant()
        authorization = FakeAuthorization(gate if provider == "authorization" else None)
        storage = FakeStorage(checkpoint_gate=gate if provider == "checkpoint" else None)
        source = FakeSource([one_change_page()], gate if provider == "source" else None)
        sync = service(source, storage, authorization)
        operation = asyncio.create_task(
            sync.run(scope=SCOPE, dataset=DATASET, control=control())
        )
        await gate.entered.wait()
        operation.cancel()
        with pytest.raises(asyncio.CancelledError):
            await operation

        assert gate.calls == 1
        assert gate.controls[0].cancellation.is_set()
        assert storage.commit_calls == []
        assert storage.load_calls == (0 if provider == "authorization" else 1)
        assert source.calls == ([] if provider != "source" else [(0, gate.controls[0])])
        gate.release.set()
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        assert storage.load_calls == (0 if provider == "authorization" else 1)
        assert source.calls == ([] if provider != "source" else [(0, gate.controls[0])])
        assert storage.commit_calls == []

    run(scenario())


def test_deadline_discards_late_source_page_and_never_reports_freshness():
    async def scenario():
        gate = CancellationResistant(result=one_change_page())
        storage = FakeStorage()
        sync = service(FakeSource([], gate), storage)
        outcome = await sync.run(
            scope=SCOPE,
            dataset=DATASET,
            control=control(deadline=0.02),
        )
        assert outcome.freshness is SyncFreshness.UNAVAILABLE
        assert outcome.issue is SyncIssue.DEADLINE
        assert outcome.checkpoint is None
        assert storage.commit_calls == []
        assert gate.controls[0].cancellation.is_set()
        gate.release.set()
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        assert storage.commit_calls == []

    run(scenario())


def test_unsettled_commit_fences_second_coordinator_until_checkpoint_reload():
    async def scenario():
        gate = CancellationResistant()
        storage = FakeStorage(commit_gate=gate)
        source = FakeSource([one_change_page(), empty_complete_page(after=1)])
        first_coordinator = service(source, storage)
        second_coordinator = service(source, storage)

        pending = asyncio.create_task(
            first_coordinator.run(scope=SCOPE, dataset=DATASET, control=control())
        )
        await gate.entered.wait()
        pending.cancel()
        with pytest.raises(asyncio.CancelledError):
            await pending
        assert len(storage.commit_calls) == 1

        overlapping = await second_coordinator.run(
            scope=SCOPE,
            dataset=DATASET,
            control=control(),
        )
        assert overlapping.issue is SyncIssue.DESTINATION_UNAVAILABLE
        assert len(storage.commit_calls) == 1
        assert storage.load_calls == 1

        gate.release.set()
        await storage.commit_settled.wait()
        await asyncio.sleep(0)
        recovered = await second_coordinator.run(
            scope=SCOPE,
            dataset=DATASET,
            control=control(),
        )
        assert storage.load_calls == 2
        assert len(storage.commit_calls) == 2
        assert recovered.freshness is SyncFreshness.CURRENT
        assert recovered.checkpoint is not None
        assert recovered.checkpoint.last_sequence == 1
        assert set(storage.rows) == {"row-1"}

    run(scenario())


def test_active_commit_reserves_storage_before_timeout_or_cancellation():
    async def scenario():
        gate = CancellationResistant()
        storage = FakeStorage(commit_gate=gate)
        source = FakeSource([one_change_page(), empty_complete_page(after=1)])
        first, second = service(source, storage), service(source, storage)
        operation = asyncio.create_task(
            first.run(scope=SCOPE, dataset=DATASET, control=control())
        )
        await gate.entered.wait()
        try:
            overlap = await second.run(
                scope=SCOPE, dataset=DATASET, control=control()
            )
            assert overlap.issue is SyncIssue.DESTINATION_UNAVAILABLE
            assert len(storage.commit_calls) == 1
            assert storage.load_calls == 1
        finally:
            gate.release.set()
            await operation
        recovered = await second.run(
            scope=SCOPE, dataset=DATASET, control=control()
        )
        assert recovered.freshness is SyncFreshness.CURRENT
        assert storage.load_calls == 2
        assert len(storage.commit_calls) == 2
    run(scenario())


def test_repeated_cancellation_keeps_active_commit_reserved_until_settlement():
    async def scenario():
        gate = CancellationResistant()
        storage = FakeStorage(commit_gate=gate)
        source = FakeSource([one_change_page(), empty_complete_page(after=1)])
        first, second = service(source, storage), service(source, storage)
        operation = asyncio.create_task(
            first.run(scope=SCOPE, dataset=DATASET, control=control())
        )
        await gate.entered.wait()
        try:
            operation.cancel()
            await asyncio.sleep(0)
            operation.cancel()
            with pytest.raises(asyncio.CancelledError):
                await operation
            overlap = await second.run(
                scope=SCOPE, dataset=DATASET, control=control()
            )
            assert overlap.issue is SyncIssue.DESTINATION_UNAVAILABLE
            assert len(storage.commit_calls) == 1
        finally:
            gate.release.set()
            await storage.commit_settled.wait()
            await asyncio.sleep(0)
        recovered = await second.run(
            scope=SCOPE, dataset=DATASET, control=control()
        )
        assert recovered.freshness is SyncFreshness.CURRENT
        assert len(storage.commit_calls) == 2
    run(scenario())
