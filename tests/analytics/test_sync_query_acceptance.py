"""Cross-interface synthetic sync/query acceptance cases; execution NOT_RUN.

The cases compose the reviewed sync and query ports over one tenant-keyed
synthetic destination. They do not connect to a real source or database.
"""

import asyncio
from datetime import datetime, timedelta, timezone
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
    AnalyticsQuery,
    AnalyticsQueryPage,
    AnalyticsQueryStatus,
    AnalyticsValueState,
    AuthorizationDenied,
    QueryIssue,
    SortField,
    OrderDirection,
    StoredAnalyticsRow,
)
from dashboard_api.analytics.query import BoundedAnalyticsQueryService, QueryCursorCodec
from dashboard_api.analytics.sync import (
    IncrementalSync,
    SourceChangePage,
    SyncChange,
    SyncCheckpoint,
    SyncCommitReceipt,
    SyncDestinationUnavailable,
    SyncFreshness,
    SyncIssue,
    SyncOperation,
)
from dashboard_api.security.tenant_authorization import TenantScope


TENANT_A = TenantScope(tenant_id=UUID(int=301), subject="synthetic-acceptance-a")
TENANT_B = TenantScope(tenant_id=UUID(int=302), subject="synthetic-acceptance-b")
DATASET = AnalyticsDataset(
    dataset_id="acceptance-dataset",
    source_id="acceptance-source",
    source_revision=5,
    dataset_revision=11,
)
NOW = datetime(2026, 12, 5, 19, 30, tzinfo=timezone.utc)


def control(*, page_size: int = 2, max_rows: int = 20, max_bytes: int = 20_000):
    return AnalyticsOperationControl(
        limits=AnalyticsOperationLimits(
            deadline_seconds=2.0,
            max_rows=max_rows,
            max_bytes=max_bytes,
            max_page_size=page_size,
            max_fields=8,
            max_filters=2,
        ),
        cancellation=asyncio.Event(),
    )


class SyntheticAuthorization:
    def __init__(self, *, denied_scopes=frozenset()):
        self.denied_scopes = denied_scopes
        self.calls = []

    async def authorize(self, *, scope, dataset, action, control):
        self.calls.append((scope, dataset, action))
        if scope in self.denied_scopes:
            raise AuthorizationDenied("synthetic denial")
        return AccessGrant(
            scope=scope,
            dataset=dataset,
            actions=frozenset({AccessAction.QUERY, AccessAction.WRITE_ANALYTICAL}),
            grant_id=f"grant-{scope.tenant_id}",
            authorization_revision=4,
        )


def analytics_row(row_id: str, marker: str, *, special: bool = False) -> StoredAnalyticsRow:
    fields = [
        AnalyticsFieldValue(field_id="row-key", cell=AnalyticsCell.present(marker)),
        AnalyticsFieldValue(field_id="metric-zero", cell=AnalyticsCell.present(0 if special else 9)),
        AnalyticsFieldValue(
            field_id="metric-null",
            cell=AnalyticsCell(state=AnalyticsValueState.NULL if special else AnalyticsValueState.VALUE,
                               value=None if special else 1),
        ),
        AnalyticsFieldValue(
            field_id="metric-missing",
            cell=AnalyticsCell(state=AnalyticsValueState.MISSING if special else AnalyticsValueState.VALUE,
                               value=None if special else 2),
        ),
    ]
    if special:
        fields.extend(
            (
                AnalyticsFieldValue(
                    field_id="metric-stale",
                    cell=AnalyticsCell(
                        state=AnalyticsValueState.STALE,
                        value=7,
                        issue=QueryIssue.SOURCE_STALE,
                        observed_at=NOW - timedelta(days=1),
                    ),
                ),
                AnalyticsFieldValue(
                    field_id="metric-unavailable",
                    cell=AnalyticsCell(
                        state=AnalyticsValueState.UNAVAILABLE,
                        issue=QueryIssue.SOURCE_UNAVAILABLE,
                    ),
                ),
            )
        )
    else:
        fields.extend(
            (
                AnalyticsFieldValue(field_id="metric-stale", cell=AnalyticsCell.present(3)),
                AnalyticsFieldValue(field_id="metric-unavailable", cell=AnalyticsCell.present(4)),
            )
        )
    return StoredAnalyticsRow(row_id=row_id, fields=tuple(fields))


def change(sequence: int, row: StoredAnalyticsRow) -> SyncChange:
    return SyncChange(
        sequence=sequence,
        event_id=f"acceptance-event-{sequence}",
        operation=SyncOperation.UPSERT,
        row_id=row.row_id,
        row=row,
    )


def source_page(
    *,
    dataset: AnalyticsDataset = DATASET,
    after: int,
    changes: tuple[SyncChange, ...],
    watermark: int,
    as_of: datetime = NOW,
) -> SourceChangePage:
    next_sequence = changes[-1].sequence if changes else after
    return SourceChangePage(
        dataset=dataset,
        after_sequence=after,
        next_sequence=next_sequence,
        source_watermark=watermark,
        source_as_of=as_of,
        changes=changes,
        has_more=next_sequence < watermark,
    )


class SyntheticChangeSource:
    """Read-only scripted source port with optional cancellation gate."""

    def __init__(self, pages, *, block_first_read: bool = False):
        self.pages = list(pages)
        self.after_sequences = []
        self.block_first_read = block_first_read
        self.read_started = asyncio.Event()
        self.release_read = asyncio.Event()

    async def read_changes(self, *, scope, dataset, after_sequence, limit, control):
        self.after_sequences.append(after_sequence)
        if self.block_first_read:
            self.block_first_read = False
            self.read_started.set()
            await self.release_read.wait()
        selected = self.pages.pop(0)
        if isinstance(selected, Exception):
            raise selected
        return selected


class AtomicSyntheticDestination:
    """Tenant-keyed destination that commits rows and checkpoints together."""

    def __init__(self):
        self.checkpoints: dict[tuple[UUID, str], SyncCheckpoint] = {}
        self.rows: dict[tuple[UUID, str], dict[str, StoredAnalyticsRow]] = {}
        self.receipts: dict[tuple[UUID, str, str], SyncCommitReceipt] = {}
        self.commit_requests = []
        self.query_requests = []
        self.applied_row_changes = 0
        self.fail_after_commit_once = False

    @staticmethod
    def _key(scope, dataset):
        return (scope.tenant_id, dataset.dataset_id)

    async def load_checkpoint(self, *, scope, grant, dataset, control):
        checkpoint = self.checkpoints.get(self._key(scope, dataset))
        return checkpoint if checkpoint is None or checkpoint.dataset == dataset else None

    async def commit_batch(self, *, scope, grant, request, control):
        self.commit_requests.append(request)
        receipt_key = (scope.tenant_id, request.dataset.dataset_id, request.idempotency_key)
        prior_receipt = self.receipts.get(receipt_key)
        if prior_receipt is not None:
            return SyncCommitReceipt(
                checkpoint=prior_receipt.checkpoint,
                processed_changes=prior_receipt.processed_changes,
                applied_changes=0,
                duplicate=True,
            )

        dataset_key = self._key(scope, request.dataset)
        previous = self.checkpoints.get(dataset_key)
        last_sequence = previous.last_sequence if previous is not None else 0
        if request.expected_sequence != last_sequence:
            raise SyncDestinationUnavailable("synthetic checkpoint compare-and-set conflict")

        stored = self.rows.setdefault(dataset_key, {})
        for item in request.changes:
            if item.operation is SyncOperation.DELETE:
                stored.pop(item.row_id, None)
            else:
                assert item.row is not None
                stored[item.row_id] = item.row
                self.applied_row_changes += 1

        complete = request.next_sequence == request.source_watermark
        prior_complete = previous.complete_through_sequence if previous is not None else 0
        prior_fresh_as_of = previous.fresh_source_as_of if previous is not None else None
        prior_fresh_committed_at = previous.fresh_committed_at if previous is not None else None
        checkpoint = SyncCheckpoint(
            dataset=request.dataset,
            last_sequence=request.next_sequence,
            observed_source_as_of=request.source_as_of,
            complete_through_sequence=request.source_watermark if complete else prior_complete,
            fresh_source_as_of=request.source_as_of if complete else prior_fresh_as_of,
            fresh_committed_at=request.committed_at if complete else prior_fresh_committed_at,
        )
        self.checkpoints[dataset_key] = checkpoint
        receipt = SyncCommitReceipt(
            checkpoint=checkpoint,
            processed_changes=len(request.changes),
            applied_changes=len(request.changes),
            duplicate=False,
        )
        self.receipts[receipt_key] = receipt
        if self.fail_after_commit_once:
            self.fail_after_commit_once = False
            raise SyncDestinationUnavailable("synthetic lost commit acknowledgment")
        return receipt

    async def execute(self, *, scope, grant, request, control):
        self.query_requests.append((scope, request))
        key = self._key(scope, request.dataset)
        checkpoint = self.checkpoints.get(key)
        issues: set[QueryIssue] = set()
        if checkpoint is None:
            return make_query_page(
                dataset=request.dataset,
                columns=request.field_ids,
                rows=(),
                status=AnalyticsQueryStatus.UNAVAILABLE,
                issues=(QueryIssue.SOURCE_UNAVAILABLE,),
                cursor=None,
                as_of=None,
            )
        if checkpoint.complete_through_sequence < checkpoint.last_sequence:
            issues.add(QueryIssue.INCOMPLETE_SOURCE)

        rows = list(self.rows.get(key, {}).values())
        rows.sort(key=lambda item: next(
            field.cell.value for field in item.fields if field.field_id == "row-key"
        ))
        offset = int(request.cursor.removeprefix("offset:")) if request.cursor else 0
        end = min(offset + request.page_size, len(rows))
        selected = rows[offset:end]
        for item in selected:
            for field in item.fields:
                if field.field_id not in request.field_ids:
                    continue
                if field.cell.state is AnalyticsValueState.STALE:
                    issues.add(QueryIssue.SOURCE_STALE)
                elif field.cell.state is AnalyticsValueState.UNAVAILABLE:
                    issues.add(field.cell.issue or QueryIssue.SOURCE_UNAVAILABLE)
        status = AnalyticsQueryStatus.PARTIAL if issues else AnalyticsQueryStatus.COMPLETE
        next_cursor = f"offset:{end}" if end < len(rows) else None
        as_of = checkpoint.fresh_source_as_of or checkpoint.observed_source_as_of
        return make_query_page(
            dataset=request.dataset,
            columns=request.field_ids,
            rows=tuple(_project(item, request.field_ids) for item in selected),
            status=status,
            issues=tuple(sorted(issues, key=lambda item: item.value)),
            cursor=next_cursor,
            as_of=as_of,
        )


def _project(row: StoredAnalyticsRow, field_ids: tuple[str, ...]) -> StoredAnalyticsRow:
    by_id = {item.field_id: item for item in row.fields}
    return StoredAnalyticsRow(
        row_id=row.row_id,
        fields=tuple(by_id[field_id] for field_id in field_ids),
    )


def make_query_page(
    *,
    dataset,
    columns,
    rows,
    status,
    issues,
    cursor,
    as_of,
) -> AnalyticsQueryPage:
    result = AnalyticsQueryPage(
        dataset=dataset,
        columns=columns,
        rows=rows,
        status=status,
        issues=issues,
        next_cursor=cursor,
        encoded_bytes=0,
        as_of=as_of,
    )
    return result.model_copy(update={"encoded_bytes": result.canonical_payload_bytes()})


def query_service(destination, authorization):
    return BoundedAnalyticsQueryService(
        authorization=authorization,
        executor=destination,
        cursors=QueryCursorCodec(key=b"cross-pipeline-acceptance-cursor-key-32!"),
        max_concurrent_per_tenant=4,
        max_concurrent_per_source=4,
        max_concurrent_total=8,
    )


def sync_service(source, destination, authorization):
    return IncrementalSync(
        authorization=authorization,
        source=source,
        storage=destination,
        clock=lambda: NOW,
    )


def run(coroutine):
    return asyncio.run(coroutine)


def test_two_phase_sync_publishes_paginated_query_snapshot_without_state_collapse():
    row_a = analytics_row("row-a", "a", special=True)
    row_b = analytics_row("row-b", "b")
    row_c = analytics_row("row-c", "c")
    source = SyntheticChangeSource(
        [
            source_page(after=0, changes=(change(1, row_a), change(2, row_b)), watermark=3),
            source_page(
                after=2,
                changes=(change(3, row_c),),
                watermark=3,
                as_of=NOW,
            ),
        ]
    )
    destination = AtomicSyntheticDestination()
    authorization = SyntheticAuthorization()
    sync = sync_service(source, destination, authorization)
    queries = query_service(destination, authorization)

    first_sync = run(sync.run(scope=TENANT_A, dataset=DATASET, control=control()))
    assert first_sync.freshness is SyncFreshness.IN_PROGRESS
    assert first_sync.checkpoint is not None
    assert first_sync.checkpoint.last_sequence == 2
    assert first_sync.checkpoint.complete_through_sequence == 0

    query = AnalyticsQuery(
        dataset=DATASET,
        field_ids=(
            "row-key",
            "metric-zero",
            "metric-null",
            "metric-missing",
            "metric-stale",
            "metric-unavailable",
        ),
        order_by=(SortField(field_id="row-key", direction=OrderDirection.ASC),),
        page_size=2,
    )
    partial_snapshot = run(
        queries.execute_page(scope=TENANT_A, request=query, control=control(page_size=2))
    )
    assert partial_snapshot.status is AnalyticsQueryStatus.PARTIAL
    assert QueryIssue.INCOMPLETE_SOURCE in partial_snapshot.issues
    assert partial_snapshot.next_cursor is None

    final_sync = run(sync.run(scope=TENANT_A, dataset=DATASET, control=control()))
    assert final_sync.freshness is SyncFreshness.CURRENT
    assert final_sync.checkpoint is not None
    assert final_sync.checkpoint.last_sequence == 3
    assert final_sync.checkpoint.complete_through_sequence == 3

    page_one_query = query.model_copy(update={"page_size": 1})
    page_one = run(
        queries.execute_page(
            scope=TENANT_A,
            request=page_one_query,
            control=control(page_size=1),
        )
    )
    assert [item.row_id for item in page_one.rows] == ["row-a"]
    assert page_one.status is AnalyticsQueryStatus.PARTIAL
    first_cells = {item.field_id: item.cell for item in page_one.rows[0].fields}
    assert first_cells["metric-zero"].state is AnalyticsValueState.VALUE
    assert first_cells["metric-zero"].value == 0
    assert first_cells["metric-null"].state is AnalyticsValueState.NULL
    assert first_cells["metric-missing"].state is AnalyticsValueState.MISSING
    assert first_cells["metric-stale"].state is AnalyticsValueState.STALE
    assert first_cells["metric-unavailable"].state is AnalyticsValueState.UNAVAILABLE
    assert page_one.next_cursor is not None

    page_two = run(
        queries.execute_page(
            scope=TENANT_A,
            request=page_one_query.model_copy(update={"cursor": page_one.next_cursor}),
            control=control(page_size=1),
        )
    )
    assert [item.row_id for item in page_two.rows] == ["row-b"]
    assert page_two.status is AnalyticsQueryStatus.COMPLETE
    assert page_two.next_cursor is not None

    page_three = run(
        queries.execute_page(
            scope=TENANT_A,
            request=page_one_query.model_copy(update={"cursor": page_two.next_cursor}),
            control=control(page_size=1),
        )
    )
    assert [item.row_id for item in page_three.rows] == ["row-c"]
    assert page_three.next_cursor is None
    assert source.after_sequences == [0, 2]


def test_lost_commit_ack_retry_and_idempotent_replay_keep_query_rows_unique():
    stored_row = analytics_row("row-once", "a")
    source = SyntheticChangeSource(
        [
            source_page(after=0, changes=(change(1, stored_row),), watermark=1),
            source_page(after=1, changes=(), watermark=1, as_of=NOW),
        ]
    )
    destination = AtomicSyntheticDestination()
    destination.fail_after_commit_once = True
    authorization = SyntheticAuthorization()
    sync = sync_service(source, destination, authorization)
    queries = query_service(destination, authorization)

    lost_ack = run(sync.run(scope=TENANT_A, dataset=DATASET, control=control()))
    assert lost_ack.freshness is SyncFreshness.UNAVAILABLE
    assert lost_ack.issue is SyncIssue.DESTINATION_UNAVAILABLE
    assert lost_ack.checkpoint is None
    assert len(destination.rows[(TENANT_A.tenant_id, DATASET.dataset_id)]) == 1

    recovered = run(sync.run(scope=TENANT_A, dataset=DATASET, control=control()))
    assert recovered.freshness is SyncFreshness.CURRENT
    assert recovered.checkpoint is not None
    assert recovered.checkpoint.last_sequence == 1
    assert source.after_sequences == [0, 1]

    original_request = destination.commit_requests[0]
    replay = run(
        destination.commit_batch(
            scope=TENANT_A,
            grant=AccessGrant(
                scope=TENANT_A,
                dataset=DATASET,
                actions=frozenset({AccessAction.WRITE_ANALYTICAL}),
                grant_id="synthetic-replay-grant",
                authorization_revision=4,
            ),
            request=original_request,
            control=control(),
        )
    )
    assert replay.duplicate is True
    assert replay.applied_changes == 0
    assert destination.applied_row_changes == 1

    query = AnalyticsQuery(
        dataset=DATASET,
        field_ids=("row-key", "metric-zero"),
        order_by=(SortField(field_id="row-key", direction=OrderDirection.ASC),),
        page_size=2,
    )
    result = run(queries.execute_page(scope=TENANT_A, request=query, control=control()))
    assert [item.row_id for item in result.rows] == ["row-once"]
    assert result.status is AnalyticsQueryStatus.COMPLETE


def test_cancelled_source_read_preserves_checkpoint_and_retry_reuses_position():
    initial_row = analytics_row("row-before", "a")
    next_row = analytics_row("row-after", "b")
    destination = AtomicSyntheticDestination()
    authorization = SyntheticAuthorization()
    seed_source = SyntheticChangeSource(
        [source_page(after=0, changes=(change(1, initial_row),), watermark=1)]
    )
    sync = sync_service(seed_source, destination, authorization)
    seed = run(sync.run(scope=TENANT_A, dataset=DATASET, control=control()))
    assert seed.freshness is SyncFreshness.CURRENT
    committed_checkpoint = destination.checkpoints[(TENANT_A.tenant_id, DATASET.dataset_id)]

    blocked_source = SyntheticChangeSource(
        [source_page(after=1, changes=(change(2, next_row),), watermark=2)],
        block_first_read=True,
    )
    interrupted_sync = sync_service(blocked_source, destination, authorization)

    async def interrupt_and_retry():
        interrupted = asyncio.create_task(
            interrupted_sync.run(scope=TENANT_A, dataset=DATASET, control=control())
        )
        await blocked_source.read_started.wait()
        interrupted.cancel()
        with pytest.raises(asyncio.CancelledError):
            await interrupted

        assert destination.checkpoints[(TENANT_A.tenant_id, DATASET.dataset_id)] == committed_checkpoint
        assert blocked_source.after_sequences == [1]
        assert destination.commit_requests[-1].next_sequence == 1

        retry = await interrupted_sync.run(scope=TENANT_A, dataset=DATASET, control=control())
        assert retry.freshness is SyncFreshness.CURRENT
        assert retry.checkpoint is not None
        assert retry.checkpoint.last_sequence == 2

    run(interrupt_and_retry())
    assert blocked_source.after_sequences == [1, 1]

    query = AnalyticsQuery(
        dataset=DATASET,
        field_ids=("row-key", "metric-zero"),
        order_by=(SortField(field_id="row-key", direction=OrderDirection.ASC),),
        page_size=2,
    )
    result = run(
        query_service(destination, authorization).execute_page(
            scope=TENANT_A,
            request=query,
            control=control(),
        )
    )
    assert [item.row_id for item in result.rows] == ["row-before", "row-after"]
    assert destination.applied_row_changes == 2


def test_cross_tenant_query_denial_never_dispatches_to_shared_destination():
    row_a = analytics_row("tenant-a-row", "a")
    source = SyntheticChangeSource(
        [source_page(after=0, changes=(change(1, row_a),), watermark=1)]
    )
    destination = AtomicSyntheticDestination()
    sync_authorization = SyntheticAuthorization()
    sync = sync_service(source, destination, sync_authorization)
    seeded = run(sync.run(scope=TENANT_A, dataset=DATASET, control=control()))
    assert seeded.freshness is SyncFreshness.CURRENT

    deny_tenant_b = SyntheticAuthorization(denied_scopes=frozenset({TENANT_B}))
    queries = query_service(destination, deny_tenant_b)
    query = AnalyticsQuery(
        dataset=DATASET,
        field_ids=("row-key", "metric-zero"),
        order_by=(SortField(field_id="row-key", direction=OrderDirection.ASC),),
        page_size=2,
    )

    async def scenario():
        with pytest.raises(AuthorizationDenied):
            await queries.execute_page(scope=TENANT_B, request=query, control=control())
        assert destination.query_requests == []

    run(scenario())

    allowed = run(
        query_service(destination, sync_authorization).execute_page(
            scope=TENANT_A,
            request=query,
            control=control(),
        )
    )
    assert [item.row_id for item in allowed.rows] == ["tenant-a-row"]
