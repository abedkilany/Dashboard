"""Receipt/checkpoint integrity cases; authored only, NOT_RUN."""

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
    StoredAnalyticsRow,
)
from dashboard_api.analytics.sync import (
    IncrementalSync,
    SourceChangePage,
    SyncChange,
    SyncCheckpoint,
    SyncCommitReceipt,
    SyncCommitRequest,
    SyncFreshness,
    SyncIssue,
    SyncOperation,
    SyncContractError,
    _valid_receipt,
    _validate_checkpoint,
)
from dashboard_api.security.tenant_authorization import TenantScope


SCOPE = TenantScope(tenant_id=UUID(int=303), subject="synthetic-receipt-user")
DATASET = AnalyticsDataset(
    dataset_id="receipt-dataset",
    source_id="receipt-source",
    source_revision=2,
    dataset_revision=5,
)
NOW = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)


def limits() -> AnalyticsOperationLimits:
    return AnalyticsOperationLimits(
        deadline_seconds=2.0,
        max_rows=10,
        max_bytes=50_000,
        max_page_size=10,
        max_fields=4,
        max_filters=0,
    )


def control() -> AnalyticsOperationControl:
    return AnalyticsOperationControl(limits=limits(), cancellation=asyncio.Event())


def change(sequence: int = 1) -> SyncChange:
    row = StoredAnalyticsRow(
        row_id=f"row-{sequence}",
        fields=(
            AnalyticsFieldValue(
                field_id="value",
                cell=AnalyticsCell.present(sequence),
            ),
        ),
    )
    return SyncChange(
        sequence=sequence,
        event_id=f"event-{sequence}",
        operation=SyncOperation.UPSERT,
        row_id=row.row_id,
        row=row,
    )


def request(*, watermark: int = 1, committed_at: datetime = NOW) -> SyncCommitRequest:
    changes = (change(),) if watermark else ()
    return SyncCommitRequest(
        dataset=DATASET,
        expected_sequence=0,
        next_sequence=len(changes),
        source_watermark=watermark,
        source_as_of=NOW,
        committed_at=committed_at,
        changes=changes,
        idempotency_key="a" * 64,
    )


def checkpoint(
    *,
    request_value: SyncCommitRequest,
    complete: bool,
    observed: datetime = NOW,
    fresh_source: datetime | None = None,
    fresh_committed: datetime | None = None,
) -> SyncCheckpoint:
    if complete:
        fresh_source = fresh_source or request_value.source_as_of
        fresh_committed = fresh_committed or request_value.committed_at
    return SyncCheckpoint(
        dataset=request_value.dataset,
        last_sequence=request_value.next_sequence,
        observed_source_as_of=observed,
        complete_through_sequence=request_value.source_watermark if complete else 0,
        fresh_source_as_of=fresh_source,
        fresh_committed_at=fresh_committed,
    )


def test_valid_complete_partial_and_duplicate_receipts_are_accepted() -> None:
    complete_request = request()
    complete_receipt = SyncCommitReceipt(
        checkpoint=checkpoint(request_value=complete_request, complete=True),
        processed_changes=1,
        applied_changes=1,
        duplicate=False,
    )
    assert _valid_receipt(complete_receipt, complete_request, None)

    partial_request = request(watermark=2)
    partial_checkpoint = checkpoint(request_value=partial_request, complete=False)
    partial_receipt = SyncCommitReceipt(
        checkpoint=partial_checkpoint,
        processed_changes=1,
        applied_changes=1,
        duplicate=False,
    )
    assert _valid_receipt(partial_receipt, partial_request, None)

    replay_request = request(committed_at=NOW + timedelta(minutes=1))
    replay_checkpoint = checkpoint(
        request_value=replay_request,
        complete=True,
        fresh_committed=NOW,
    )
    replay_receipt = SyncCommitReceipt(
        checkpoint=replay_checkpoint,
        processed_changes=1,
        applied_changes=0,
        duplicate=True,
    )
    assert _valid_receipt(replay_receipt, replay_request, None)


@pytest.mark.parametrize(
    "receipt_factory",
    [
        lambda valid: SyncCommitReceipt.model_construct(
            checkpoint={"not": "a checkpoint"},
            processed_changes=valid.processed_changes,
            applied_changes=valid.applied_changes,
            duplicate=valid.duplicate,
        ),
        lambda valid: SyncCommitReceipt.model_construct(
            checkpoint=SyncCheckpoint.model_construct(
                dataset=DATASET,
                last_sequence=1,
                observed_source_as_of="not-a-datetime",
                complete_through_sequence=1,
                fresh_source_as_of=NOW,
                fresh_committed_at=NOW,
            ),
            processed_changes=valid.processed_changes,
            applied_changes=valid.applied_changes,
            duplicate=valid.duplicate,
        ),
        lambda valid: SyncCommitReceipt.model_construct(
            checkpoint=valid.checkpoint,
            processed_changes=True,
            applied_changes=valid.applied_changes,
            duplicate=valid.duplicate,
        ),
        lambda valid: SyncCommitReceipt.model_construct(
            checkpoint=SyncCheckpoint.model_construct(
                dataset=DATASET,
                last_sequence=1,
                observed_source_as_of=NOW,
                complete_through_sequence=1,
                fresh_source_as_of=None,
                fresh_committed_at=None,
            ),
            processed_changes=valid.processed_changes,
            applied_changes=valid.applied_changes,
            duplicate=valid.duplicate,
        ),
    ],
    ids=[
        "wrong-nested-type",
        "malformed-model-construct",
        "forged-count-type",
        "inconsistent-completion-pair",
    ],
)
def test_forged_or_malformed_receipts_are_total_false(
    receipt_factory,
) -> None:
    request_value = request()
    valid = SyncCommitReceipt(
        checkpoint=checkpoint(request_value=request_value, complete=True),
        processed_changes=1,
        applied_changes=1,
        duplicate=False,
    )
    malformed = receipt_factory(valid)

    assert _valid_receipt(malformed, request_value, None) is False


@pytest.mark.parametrize("future_field", ["observed", "fresh_source", "fresh_committed"])
def test_receipt_rejects_checkpoint_timestamps_after_authoritative_commit(
    future_field: str,
) -> None:
    request_value = request()
    future = NOW + timedelta(seconds=1)
    observed = future if future_field == "observed" else NOW
    fresh_source = future if future_field == "fresh_source" else NOW
    fresh_committed = future if future_field == "fresh_committed" else NOW
    forged_checkpoint = SyncCheckpoint.model_construct(
        dataset=DATASET,
        last_sequence=1,
        observed_source_as_of=observed,
        complete_through_sequence=1,
        fresh_source_as_of=fresh_source,
        fresh_committed_at=fresh_committed,
    )
    forged_receipt = SyncCommitReceipt.model_construct(
        checkpoint=forged_checkpoint,
        processed_changes=1,
        applied_changes=1,
        duplicate=False,
    )

    assert _valid_receipt(forged_receipt, request_value, None) is False


def test_checkpoint_validator_rejects_inconsistent_chronology_and_pairs() -> None:
    impossible_commit_order = SyncCheckpoint.model_construct(
        dataset=DATASET,
        last_sequence=1,
        observed_source_as_of=NOW,
        complete_through_sequence=1,
        fresh_source_as_of=NOW,
        fresh_committed_at=NOW - timedelta(seconds=1),
    )
    future_observation = SyncCheckpoint.model_construct(
        dataset=DATASET,
        last_sequence=0,
        observed_source_as_of=NOW + timedelta(seconds=1),
        complete_through_sequence=0,
        fresh_source_as_of=None,
        fresh_committed_at=None,
    )

    for candidate in (impossible_commit_order, future_observation):
        with pytest.raises(SyncContractError) as raised:
            _validate_checkpoint(candidate, not_after=NOW)
        assert raised.value.issue is SyncIssue.CHECKPOINT_INVALID

    with pytest.raises(ValidationError):
        SyncCheckpoint(
            dataset=DATASET,
            last_sequence=1,
            observed_source_as_of=NOW,
            complete_through_sequence=1,
            fresh_source_as_of=NOW + timedelta(seconds=1),
            fresh_committed_at=NOW + timedelta(seconds=2),
        )

    with pytest.raises(ValidationError):
        request(committed_at=NOW - timedelta(seconds=1))


def test_malformed_nested_receipt_flows_to_invalid_receipt_outcome() -> None:
    source_change = change()
    page = SourceChangePage(
        dataset=DATASET,
        after_sequence=0,
        next_sequence=1,
        source_watermark=1,
        source_as_of=NOW,
        changes=(source_change,),
        has_more=False,
    )

    class Authorization:
        async def authorize(self, *, scope, dataset, action, control):
            return AccessGrant(
                scope=SCOPE,
                dataset=DATASET,
                actions=frozenset({AccessAction.WRITE_ANALYTICAL}),
                grant_id="receipt-grant",
                authorization_revision=1,
            )

    class Source:
        async def read_changes(self, *, scope, dataset, after_sequence, limit, control):
            return page

    class Storage:
        async def load_checkpoint(self, *, scope, grant, dataset, control):
            return None

        async def commit_batch(self, *, scope, grant, request, control):
            return SyncCommitReceipt.model_construct(
                checkpoint={"forged": True},
                processed_changes=1,
                applied_changes=1,
                duplicate=False,
            )

    result = asyncio.run(
        IncrementalSync(
            authorization=Authorization(),
            source=Source(),
            storage=Storage(),
            clock=lambda: NOW,
        ).run(scope=SCOPE, dataset=DATASET, control=control())
    )

    assert result.issue is SyncIssue.INVALID_RECEIPT
    assert result.freshness is SyncFreshness.UNAVAILABLE
    assert result.checkpoint is None


def test_future_loaded_checkpoint_is_invalid_before_source_access() -> None:
    future_checkpoint = SyncCheckpoint(
        dataset=DATASET,
        last_sequence=0,
        observed_source_as_of=NOW + timedelta(seconds=1),
        complete_through_sequence=0,
        fresh_source_as_of=None,
        fresh_committed_at=None,
    )

    class Authorization:
        async def authorize(self, *, scope, dataset, action, control):
            return AccessGrant(
                scope=SCOPE,
                dataset=DATASET,
                actions=frozenset({AccessAction.WRITE_ANALYTICAL}),
                grant_id="future-checkpoint-grant",
                authorization_revision=1,
            )

    class Source:
        calls = 0

        async def read_changes(self, *, scope, dataset, after_sequence, limit, control):
            self.calls += 1
            raise AssertionError("future checkpoint must fail before source access")

    class Storage:
        async def load_checkpoint(self, *, scope, grant, dataset, control):
            return future_checkpoint

    source = Source()
    result = asyncio.run(
        IncrementalSync(
            authorization=Authorization(),
            source=source,
            storage=Storage(),
            clock=lambda: NOW,
        ).run(scope=SCOPE, dataset=DATASET, control=control())
    )

    assert result.issue is SyncIssue.CHECKPOINT_INVALID
    assert result.freshness is SyncFreshness.UNAVAILABLE
    assert result.checkpoint is None
    assert source.calls == 0


def test_source_page_between_checkpoint_check_and_commit_time_remains_eligible() -> None:
    source_as_of = NOW + timedelta(seconds=1)
    commit_time = NOW + timedelta(seconds=2)
    source_page = SourceChangePage(
        dataset=DATASET,
        after_sequence=0,
        next_sequence=1,
        source_watermark=1,
        source_as_of=source_as_of,
        changes=(change(),),
        has_more=False,
    )

    class Authorization:
        async def authorize(self, *, scope, dataset, action, control):
            return AccessGrant(
                scope=SCOPE,
                dataset=DATASET,
                actions=frozenset({AccessAction.WRITE_ANALYTICAL}),
                grant_id="between-times-grant",
                authorization_revision=1,
            )

    class Source:
        async def read_changes(self, *, scope, dataset, after_sequence, limit, control):
            return source_page

    class Storage:
        async def load_checkpoint(self, *, scope, grant, dataset, control):
            return None

        async def commit_batch(self, *, scope, grant, request, control):
            committed_checkpoint = SyncCheckpoint(
                dataset=request.dataset,
                last_sequence=request.next_sequence,
                observed_source_as_of=request.source_as_of,
                complete_through_sequence=request.source_watermark,
                fresh_source_as_of=request.source_as_of,
                fresh_committed_at=request.committed_at,
            )
            return SyncCommitReceipt(
                checkpoint=committed_checkpoint,
                processed_changes=len(request.changes),
                applied_changes=len(request.changes),
                duplicate=False,
            )

    timestamps = iter((NOW, commit_time))
    result = asyncio.run(
        IncrementalSync(
            authorization=Authorization(),
            source=Source(),
            storage=Storage(),
            clock=lambda: next(timestamps),
        ).run(scope=SCOPE, dataset=DATASET, control=control())
    )

    assert result.issue is None
    assert result.freshness is SyncFreshness.CURRENT
    assert result.checkpoint is not None
    assert result.checkpoint.observed_source_as_of == source_as_of
    assert result.checkpoint.fresh_committed_at == commit_time
