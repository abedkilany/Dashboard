"""Synthetic incremental synchronization behavior cases; authored only, NOT_RUN."""

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from dashboard_api.analytics.contracts import (
    AccessAction,
    AccessGrant,
    AnalyticsCell,
    AnalyticsDataset,
    AnalyticsFieldValue,
    AnalyticsOperationControl,
    AnalyticsOperationLimits,
    AuthorizationDenied,
    StoredAnalyticsRow,
)
from dashboard_api.analytics.sync import (
    IncrementalSync,
    SourceChangePage,
    SyncChange,
    SyncCommitReceipt,
    SyncCheckpoint,
    SyncDestinationUnavailable,
    SyncFreshness,
    SyncIssue,
    SyncOperation,
    SyncSourceUnavailable,
)
from dashboard_api.security.tenant_authorization import TenantScope


SCOPE = TenantScope(tenant_id=UUID(int=101), subject="synthetic-sync-user")
OTHER_SCOPE = TenantScope(tenant_id=UUID(int=202), subject="synthetic-other-user")
DATASET = AnalyticsDataset(
    dataset_id="dataset-synthetic",
    source_id="source-synthetic",
    source_revision=3,
    dataset_revision=7,
)
NOW = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)


def control(
    *, cancelled: bool = False, page_size: int = 2, max_bytes: int = 20_000
) -> AnalyticsOperationControl:
    signal = asyncio.Event()
    if cancelled:
        signal.set()
    return AnalyticsOperationControl(
        limits=AnalyticsOperationLimits(
            deadline_seconds=2.0,
            max_rows=4,
            max_bytes=max_bytes,
            max_page_size=page_size,
            max_fields=4,
            max_filters=0,
        ),
        cancellation=signal,
    )


def row(row_id: str, amount: int) -> StoredAnalyticsRow:
    return StoredAnalyticsRow(
        row_id=row_id,
        fields=(AnalyticsFieldValue(field_id="amount", cell=AnalyticsCell.present(amount)),),
    )


def change(sequence: int, *, event_id: str | None = None, amount: int | None = None) -> SyncChange:
    selected_amount = sequence if amount is None else amount
    return SyncChange(
        sequence=sequence,
        event_id=event_id or f"event-{sequence}",
        operation=SyncOperation.UPSERT,
        row_id=f"row-{sequence}",
        row=row(f"row-{sequence}", selected_amount),
    )


def page(
    *,
    after: int,
    changes: tuple[SyncChange, ...],
    watermark: int,
    as_of: datetime = NOW,
) -> SourceChangePage:
    next_sequence = changes[-1].sequence if changes else after
    return SourceChangePage(
        dataset=DATASET,
        after_sequence=after,
        next_sequence=next_sequence,
        source_watermark=watermark,
        source_as_of=as_of,
        changes=changes,
        has_more=next_sequence < watermark,
    )


def grant(scope: TenantScope = SCOPE) -> AccessGrant:
    return AccessGrant(
        scope=scope,
        dataset=DATASET,
        actions=frozenset({AccessAction.WRITE_ANALYTICAL}),
        grant_id="grant-sync-synthetic",
        authorization_revision=1,
    )


def run(coroutine):
    return asyncio.run(coroutine)


class FakeAuthorization:
    def __init__(self, selected_grant: AccessGrant | None = None) -> None:
        self.selected_grant = selected_grant or grant()
        self.calls: list[tuple[TenantScope, AnalyticsDataset, AccessAction]] = []

    async def authorize(self, *, scope, dataset, action, control):
        self.calls.append((scope, dataset, action))
        return self.selected_grant


class FakeSource:
    """Read-only source port with queued, wholly synthetic pages."""

    def __init__(self, pages: list[SourceChangePage | Exception]) -> None:
        self.pages = list(pages)
        self.after_values: list[int] = []

    async def read_changes(self, *, scope, dataset, after_sequence, limit, control):
        self.after_values.append(after_sequence)
        selected = self.pages.pop(0)
        if isinstance(selected, Exception):
            raise selected
        return selected


class MemorySyncStorage:
    """Atomic synthetic destination; rows and checkpoint commit together."""

    def __init__(self, checkpoint: SyncCheckpoint | None = None) -> None:
        self.checkpoint = checkpoint
        self.rows: dict[str, StoredAnalyticsRow] = {}
        self.receipts: dict[str, SyncCommitReceipt] = {}
        self.requests = []
        self.fail_after_commit_once = False

    async def load_checkpoint(self, *, scope, grant, dataset, control):
        if self.checkpoint is not None and self.checkpoint.dataset != dataset:
            return None
        return self.checkpoint

    async def commit_batch(self, *, scope, grant, request, control):
        self.requests.append(request)
        previous = self.receipts.get(request.idempotency_key)
        if previous is not None:
            return SyncCommitReceipt(
                checkpoint=previous.checkpoint,
                processed_changes=previous.processed_changes,
                applied_changes=0,
                duplicate=True,
            )
        current_sequence = self.checkpoint.last_sequence if self.checkpoint is not None else 0
        if request.expected_sequence != current_sequence:
            raise SyncDestinationUnavailable("synthetic checkpoint conflict")
        previous_checkpoint = self.checkpoint
        for item in request.changes:
            if item.operation is SyncOperation.DELETE:
                self.rows.pop(item.row_id, None)
            else:
                assert item.row is not None
                self.rows[item.row_id] = item.row
        complete = request.next_sequence == request.source_watermark
        prior_complete = previous_checkpoint.complete_through_sequence if previous_checkpoint else 0
        prior_fresh_as_of = previous_checkpoint.fresh_source_as_of if previous_checkpoint else None
        prior_fresh_committed_at = previous_checkpoint.fresh_committed_at if previous_checkpoint else None
        self.checkpoint = SyncCheckpoint(
            dataset=request.dataset,
            last_sequence=request.next_sequence,
            observed_source_as_of=request.source_as_of,
            complete_through_sequence=request.source_watermark if complete else prior_complete,
            fresh_source_as_of=request.source_as_of if complete else prior_fresh_as_of,
            fresh_committed_at=request.committed_at if complete else prior_fresh_committed_at,
        )
        receipt = SyncCommitReceipt(
            checkpoint=self.checkpoint,
            processed_changes=len(request.changes),
            applied_changes=len(request.changes),
            duplicate=False,
        )
        self.receipts[request.idempotency_key] = receipt
        if self.fail_after_commit_once:
            self.fail_after_commit_once = False
            raise SyncDestinationUnavailable("synthetic lost commit acknowledgment")
        return receipt


def coordinator(
    source: FakeSource,
    storage: MemorySyncStorage | None = None,
    *,
    authorization: FakeAuthorization | None = None,
    clock=lambda: NOW,
) -> tuple[IncrementalSync, MemorySyncStorage]:
    selected_storage = storage or MemorySyncStorage()
    sync = IncrementalSync(
        authorization=authorization or FakeAuthorization(),
        source=source,
        storage=selected_storage,
        clock=clock,
    )
    return sync, selected_storage


def test_multi_page_sync_commits_atomically_and_only_marks_final_page_current() -> None:
    source = FakeSource(
        [
            page(after=0, changes=(change(1), change(2)), watermark=3),
            page(after=2, changes=(change(3),), watermark=3, as_of=NOW.replace(minute=1)),
        ]
    )
    sync, storage = coordinator(source, clock=lambda: NOW + timedelta(minutes=2))

    first = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))
    assert first.freshness is SyncFreshness.IN_PROGRESS
    assert first.checkpoint is not None
    assert first.checkpoint.last_sequence == 2
    assert first.checkpoint.complete_through_sequence == 0
    assert first.checkpoint.fresh_source_as_of is None

    final = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))
    assert final.freshness is SyncFreshness.CURRENT
    assert final.issue is None
    assert final.checkpoint is not None
    assert final.checkpoint.last_sequence == 3
    assert final.checkpoint.complete_through_sequence == 3
    assert final.checkpoint.fresh_source_as_of == NOW.replace(minute=1)
    assert set(storage.rows) == {"row-1", "row-2", "row-3"}
    assert source.after_values == [0, 2]


def test_unavailable_source_preserves_last_committed_checkpoint_as_stale() -> None:
    prior = SyncCheckpoint(
        dataset=DATASET,
        last_sequence=4,
        observed_source_as_of=NOW,
        complete_through_sequence=4,
        fresh_source_as_of=NOW,
        fresh_committed_at=NOW,
    )
    storage = MemorySyncStorage(checkpoint=prior)
    source = FakeSource([SyncSourceUnavailable("synthetic outage")])
    sync, _ = coordinator(source, storage)

    result = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))

    assert result.freshness is SyncFreshness.STALE
    assert result.issue is SyncIssue.SOURCE_UNAVAILABLE
    assert result.checkpoint == prior
    assert storage.requests == []


def test_source_retry_resumes_from_the_same_committed_sequence() -> None:
    next_page = page(after=0, changes=(change(1),), watermark=1)
    source = FakeSource([SyncSourceUnavailable("synthetic transient outage"), next_page])
    sync, storage = coordinator(source)

    failed = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))
    assert failed.freshness is SyncFreshness.UNAVAILABLE
    assert failed.issue is SyncIssue.SOURCE_UNAVAILABLE
    assert storage.checkpoint is None

    recovered = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))
    assert recovered.freshness is SyncFreshness.CURRENT
    assert recovered.checkpoint is not None
    assert recovered.checkpoint.last_sequence == 1
    assert source.after_values == [0, 0]
    assert len(storage.rows) == 1


def test_lost_commit_acknowledgment_reconciles_checkpoint_before_retrying_changes() -> None:
    first_page = page(after=0, changes=(change(1), change(2)), watermark=2)
    second_page = page(after=2, changes=(), watermark=2, as_of=NOW.replace(minute=1))
    source = FakeSource([first_page, second_page])
    storage = MemorySyncStorage()
    storage.fail_after_commit_once = True
    sync, _ = coordinator(source, storage, clock=lambda: NOW + timedelta(minutes=2))

    uncertain = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))
    assert uncertain.freshness is SyncFreshness.UNAVAILABLE
    assert uncertain.issue is SyncIssue.DESTINATION_UNAVAILABLE
    assert uncertain.checkpoint is None
    assert len(storage.rows) == 2

    recovered = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))
    assert recovered.freshness is SyncFreshness.CURRENT
    assert recovered.checkpoint is not None
    assert recovered.checkpoint.last_sequence == 2
    assert len(storage.rows) == 2
    assert source.after_values == [0, 2]


def test_identical_duplicate_events_are_suppressed_and_conflicting_duplicates_rejected() -> None:
    first, second = change(1), change(2)
    selected = page(after=0, changes=(first, first, second), watermark=2)
    assert selected.changes == (first, second)

    with pytest.raises(ValidationError):
        SourceChangePage(
            dataset=DATASET,
            after_sequence=0,
            next_sequence=1,
            source_watermark=1,
            source_as_of=NOW,
            changes=(first, change(1, event_id=first.event_id, amount=999)),
            has_more=False,
        )

    source = FakeSource([selected])
    sync, storage = coordinator(source)
    result = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))
    assert result.freshness is SyncFreshness.CURRENT
    assert result.applied_changes == 2
    assert len(storage.requests[0].changes) == 2

    replay = run(
        storage.commit_batch(
            scope=SCOPE,
            grant=grant(),
            request=storage.requests[0],
            control=control(),
        )
    )
    assert replay.duplicate is True
    assert replay.processed_changes == 2
    assert replay.applied_changes == 0
    assert len(storage.rows) == 2


def test_source_gap_and_revision_drift_never_commit_or_advance_checkpoint() -> None:
    gap = SourceChangePage.model_construct(
        dataset=DATASET,
        after_sequence=0,
        next_sequence=3,
        source_watermark=3,
        source_as_of=NOW,
        changes=(change(1), change(3, event_id="event-3-gap")),
        has_more=False,
    )
    source = FakeSource([gap])
    sync, storage = coordinator(source)
    gap_result = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))
    assert gap_result.freshness is SyncFreshness.UNAVAILABLE
    assert gap_result.issue is SyncIssue.SOURCE_GAP
    assert storage.checkpoint is None
    assert storage.requests == []

    changed_dataset = DATASET.model_copy(update={"source_revision": 4})
    drift_page = SourceChangePage(
        dataset=changed_dataset,
        after_sequence=0,
        next_sequence=0,
        source_watermark=0,
        source_as_of=NOW,
        changes=(),
        has_more=False,
    )
    drift_source = FakeSource([drift_page])
    drift_sync, drift_storage = coordinator(drift_source)
    drift_result = run(drift_sync.run(scope=SCOPE, dataset=DATASET, control=control()))
    assert drift_result.freshness is SyncFreshness.UNAVAILABLE
    assert drift_result.issue is SyncIssue.SOURCE_REVISION_CHANGED
    assert drift_storage.requests == []


def test_regressed_source_time_and_oversized_page_do_not_claim_freshness() -> None:
    prior = SyncCheckpoint(
        dataset=DATASET,
        last_sequence=1,
        observed_source_as_of=NOW,
        complete_through_sequence=1,
        fresh_source_as_of=NOW,
        fresh_committed_at=NOW,
    )
    stale_page = page(after=1, changes=(), watermark=1, as_of=NOW.replace(hour=11))
    stale_sync, stale_storage = coordinator(
        FakeSource([stale_page]), MemorySyncStorage(checkpoint=prior)
    )
    stale = run(stale_sync.run(scope=SCOPE, dataset=DATASET, control=control()))
    assert stale.freshness is SyncFreshness.STALE
    assert stale.issue is SyncIssue.SOURCE_STALE
    assert stale.checkpoint == prior
    assert stale_storage.requests == []

    too_many = page(after=0, changes=(change(1), change(2), change(3)), watermark=3)
    bounded_sync, bounded_storage = coordinator(FakeSource([too_many]))
    bounded = run(bounded_sync.run(scope=SCOPE, dataset=DATASET, control=control(page_size=2)))
    assert bounded.freshness is SyncFreshness.UNAVAILABLE
    assert bounded.issue is SyncIssue.REQUEST_LIMIT
    assert bounded_storage.requests == []

    byte_limited_sync, byte_limited_storage = coordinator(
        FakeSource([page(after=0, changes=(change(1),), watermark=1)])
    )
    too_large = run(
        byte_limited_sync.run(
            scope=SCOPE, dataset=DATASET, control=control(max_bytes=256)
        )
    )
    assert too_large.freshness is SyncFreshness.UNAVAILABLE
    assert too_large.issue is SyncIssue.REQUEST_LIMIT
    assert byte_limited_storage.requests == []


def test_future_source_time_is_rejected_before_commit_or_freshness_claim() -> None:
    future_page = page(
        after=0,
        changes=(change(1),),
        watermark=1,
        as_of=NOW.replace(hour=13),
    )
    sync, storage = coordinator(FakeSource([future_page]))

    result = run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))

    assert result.freshness is SyncFreshness.UNAVAILABLE
    assert result.issue is SyncIssue.SOURCE_STALE
    assert result.checkpoint is None
    assert storage.requests == []


def test_destination_grant_must_match_tenant_and_dataset_before_source_read() -> None:
    source = FakeSource([page(after=0, changes=(), watermark=0)])
    wrong_grant = FakeAuthorization(grant(OTHER_SCOPE))
    sync, storage = coordinator(source, authorization=wrong_grant)

    with pytest.raises(AuthorizationDenied):
        run(sync.run(scope=SCOPE, dataset=DATASET, control=control()))

    assert source.after_values == []
    assert storage.requests == []
