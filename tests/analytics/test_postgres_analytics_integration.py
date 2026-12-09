"""Owner-authorized PostgreSQL integration cases; authored only, NOT_RUN.

Run only against a disposable, migrated PostgreSQL 17 analytics database after
the owner authorizes this exact test scope and target revision.
"""

import hashlib
import os
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import create_async_engine

from dashboard_api.analytics.contracts import (
    AccessAction,
    AccessGrant,
    AggregateField,
    AggregateOperation,
    AnalyticsCell,
    AnalyticsDataset,
    AnalyticsFieldValue,
    AnalyticsOperationControl,
    AnalyticsOperationLimits,
    AnalyticsQuery,
    AnalyticsStorageRead,
    AnalyticsStorageWrite,
    FieldComparison,
    FilterOperator,
    AnalyticsValueState,
    StoredAnalyticsRow,
)
from dashboard_api.analytics.postgres import PostgresAnalyticsQueryExecutor, PostgresAnalyticsStore
from dashboard_api.analytics.sync import (
    SyncChange,
    SyncCommitRequest,
    SyncOperation,
)
from dashboard_api.security.tenant_authorization import TenantScope


DATABASE_URL = os.environ.get("APP_ANALYTICS_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not DATABASE_URL,
    reason="requires an owner-authorized disposable PostgreSQL 17 analytics database",
)


class Active:
    def is_set(self) -> bool:
        return False


def control() -> AnalyticsOperationControl:
    return AnalyticsOperationControl(
        limits=AnalyticsOperationLimits(
            deadline_seconds=5,
            max_rows=100,
            max_bytes=1_000_000,
            max_page_size=50,
            max_fields=16,
            max_filters=8,
        ),
        cancellation=Active(),
    )


def row(row_id: str, region: str, amount: Decimal) -> StoredAnalyticsRow:
    return StoredAnalyticsRow(
        row_id=row_id,
        fields=(
            AnalyticsFieldValue(field_id="region", cell=AnalyticsCell.present(region)),
            AnalyticsFieldValue(field_id="amount", cell=AnalyticsCell.present(amount)),
        ),
    )


class CurrentAuthorizer:
    async def authorize(self, *, scope, dataset, action, control):
        return AccessGrant(
            scope=scope,
            dataset=dataset,
            actions=frozenset({action}),
            grant_id="grant-current",
            authorization_revision=1,
        )


@pytest.mark.asyncio
async def test_postgres_analytics_aggregate_and_tenant_rls_isolation() -> None:
    engine = create_async_engine(DATABASE_URL, pool_pre_ping=True)
    try:
        store = PostgresAnalyticsStore(engine, CurrentAuthorizer())
        tenant_a = TenantScope(tenant_id=uuid4(), subject="synthetic-a")
        tenant_b = TenantScope(tenant_id=uuid4(), subject="synthetic-b")
        dataset = AnalyticsDataset(
            dataset_id=f"syn-{uuid4().hex}",
            source_id="synthetic-postgres",
            source_revision=1,
            dataset_revision=1,
        )
        writer = AccessGrant(
            scope=tenant_a,
            dataset=dataset,
            actions=frozenset({AccessAction.WRITE_ANALYTICAL}),
            grant_id="grant-current",
            authorization_revision=1,
        )
        await store.write_batch(
            scope=tenant_a,
            grant=writer,
            request=AnalyticsStorageWrite(
                dataset=dataset,
                rows=(
                    row("syn-order-001", "north", Decimal("120.00")),
                    row("syn-order-002", "south", Decimal("80.00")),
                    row("syn-order-003", "north", Decimal("50.00")),
                ),
            ),
            control=control(),
        )
        query_grant = AccessGrant(
            scope=tenant_a,
            dataset=dataset,
            actions=frozenset({AccessAction.QUERY}),
            grant_id=f"grant-{uuid4().hex}",
            authorization_revision=1,
        )
        query = AnalyticsQuery(
            dataset=dataset,
            field_ids=("region",),
            group_by=("region",),
            aggregates=(
                AggregateField(output_id="orders", operation=AggregateOperation.COUNT),
                AggregateField(output_id="revenue", operation=AggregateOperation.SUM, field_id="amount"),
                AggregateField(output_id="average", operation=AggregateOperation.AVERAGE, field_id="amount"),
            ),
            page_size=10,
        )
        page = await PostgresAnalyticsQueryExecutor(store).execute(
            scope=tenant_a, grant=query_grant, request=query, control=control()
        )
        assert page.encoded_bytes == page.canonical_payload_bytes()
        totals = {
            next(field.cell.value for field in item.fields if field.field_id == "region"):
            (next(field.cell.value for field in item.fields if field.field_id == "orders"),
             next(field.cell.value for field in item.fields if field.field_id == "revenue"),
             next(field.cell.value for field in item.fields if field.field_id == "average"))
            for item in page.rows
        }
        assert totals == {
            "north": (2, Decimal("170.00"), Decimal("85.00")),
            "south": (1, Decimal("80.00"), Decimal("80.00")),
        }
        assert sum(value[0] for value in totals.values()) == 3
        assert sum(value[1] for value in totals.values()) == Decimal("250.00")
        filtered = await PostgresAnalyticsQueryExecutor(store).execute(
            scope=tenant_a,
            grant=query_grant,
            request=query.model_copy(update={
                "filters": (FieldComparison(
                    field_id="region", operator=FilterOperator.EQ, operand="north"
                ),),
            }),
            control=control(),
        )
        assert len(filtered.rows) == 1
        assert next(field.cell.value for field in filtered.rows[0].fields if field.field_id == "orders") == 2

        other_tenant_grant = AccessGrant(
            scope=tenant_b,
            dataset=dataset,
            actions=frozenset({AccessAction.READ}),
            grant_id="grant-current",
            authorization_revision=1,
        )
        hidden = await store.read_page(
            scope=tenant_b,
            grant=other_tenant_grant,
            request=AnalyticsStorageRead(
                dataset=dataset,
                field_ids=("region",),
                page_size=10,
            ),
            control=control(),
        )
        assert hidden.rows == ()
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_sync_receipt_is_idempotent_and_checkpoint_atomic() -> None:
    engine = create_async_engine(DATABASE_URL, pool_pre_ping=True)
    try:
        store = PostgresAnalyticsStore(engine, CurrentAuthorizer())
        scope = TenantScope(tenant_id=uuid4(), subject="synthetic-sync")
        dataset = AnalyticsDataset(
            dataset_id=f"syn-{uuid4().hex}",
            source_id="synthetic-postgres",
            source_revision=1,
            dataset_revision=1,
        )
        grant = AccessGrant(
            scope=scope,
            dataset=dataset,
            actions=frozenset({AccessAction.WRITE_ANALYTICAL}),
            grant_id="grant-current",
            authorization_revision=1,
        )
        as_of = datetime.now(timezone.utc)
        change = SyncChange(
            sequence=1,
            event_id=f"event-{uuid4().hex}",
            operation=SyncOperation.UPSERT,
            row_id="syn-order-001",
            row=row("syn-order-001", "north", Decimal("120.00")),
        )
        request = SyncCommitRequest(
            dataset=dataset,
            expected_sequence=0,
            next_sequence=1,
            source_watermark=1,
            source_as_of=as_of,
            committed_at=as_of,
            changes=(change,),
            idempotency_key=hashlib.sha256(f"sync-{uuid4()}".encode()).hexdigest(),
        )
        first = await store.commit_batch(scope=scope, grant=grant, request=request, control=control())
        replay = await store.commit_batch(scope=scope, grant=grant, request=request, control=control())
        assert first.checkpoint.last_sequence == 1
        assert first.applied_changes == 1
        assert replay.duplicate is True
        assert replay.applied_changes == 0
        status = await store.read_sync_status(
            scope=scope, dataset=dataset, control=control()
        )
        assert status.freshness.value == "current"
        assert status.checkpoint.last_sequence == 1
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_postgres_query_keeps_missing_null_and_zero_distinct() -> None:
    engine = create_async_engine(DATABASE_URL, pool_pre_ping=True)
    try:
        store = PostgresAnalyticsStore(engine, CurrentAuthorizer())
        scope = TenantScope(tenant_id=uuid4(), subject="synthetic-null-boundary")
        dataset = AnalyticsDataset(
            dataset_id=f"syn-{uuid4().hex}",
            source_id="synthetic-postgres",
            source_revision=1,
            dataset_revision=1,
        )
        grant = AccessGrant(
            scope=scope,
            dataset=dataset,
            actions=frozenset({AccessAction.WRITE_ANALYTICAL}),
            grant_id="grant-current",
            authorization_revision=1,
        )
        as_of = datetime.now(timezone.utc)
        missing_row = StoredAnalyticsRow(
            row_id="row-missing",
            fields=(AnalyticsFieldValue(field_id="region", cell=AnalyticsCell.present("north")),),
        )
        null_row = StoredAnalyticsRow(
            row_id="row-null",
            fields=(
                AnalyticsFieldValue(field_id="region", cell=AnalyticsCell.present("south")),
                AnalyticsFieldValue(field_id="amount", cell=AnalyticsCell(state=AnalyticsValueState.NULL)),
            ),
        )
        zero_row = StoredAnalyticsRow(
            row_id="row-zero",
            fields=(
                AnalyticsFieldValue(field_id="region", cell=AnalyticsCell.present("west")),
                AnalyticsFieldValue(field_id="amount", cell=AnalyticsCell.present(Decimal("0.00"))),
            ),
        )
        changes = (
            SyncChange(sequence=1, event_id="event-missing", operation=SyncOperation.UPSERT, row_id=missing_row.row_id, row=missing_row),
            SyncChange(sequence=2, event_id="event-null", operation=SyncOperation.UPSERT, row_id=null_row.row_id, row=null_row),
            SyncChange(sequence=3, event_id="event-zero", operation=SyncOperation.UPSERT, row_id=zero_row.row_id, row=zero_row),
        )
        await store.commit_batch(
            scope=scope,
            grant=grant,
            request=SyncCommitRequest(
                dataset=dataset,
                expected_sequence=0,
                next_sequence=3,
                source_watermark=3,
                source_as_of=as_of,
                committed_at=as_of,
                changes=changes,
                idempotency_key=hashlib.sha256(f"null-{uuid4()}".encode()).hexdigest(),
            ),
            control=control(),
        )
        query_grant = AccessGrant(
            scope=scope,
            dataset=dataset,
            actions=frozenset({AccessAction.QUERY}),
            grant_id="grant-current",
            authorization_revision=1,
        )
        page = await PostgresAnalyticsQueryExecutor(store).execute(
            scope=scope,
            grant=query_grant,
            request=AnalyticsQuery(dataset=dataset, field_ids=("amount",), page_size=10),
            control=control(),
        )
        states = {result.row_id: result.fields[0].cell for result in page.rows}
        assert states["row-missing"].state is AnalyticsValueState.MISSING
        assert states["row-null"].state is AnalyticsValueState.NULL
        assert states["row-zero"].state is AnalyticsValueState.VALUE
        assert states["row-zero"].value == Decimal("0.00")
    finally:
        await engine.dispose()
