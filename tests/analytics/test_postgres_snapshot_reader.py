"""PostgreSQL snapshot-reader contracts; authored for R20, execution NOT_RUN."""

import asyncio
from decimal import Decimal
from uuid import uuid4

import pytest

from dashboard_api.analytics.contracts import AnalyticsDataset, AnalyticsOperationControl, AnalyticsOperationLimits
from dashboard_api.analytics.postgres import MappedDatasetSource, PostgresSnapshotChangeReader
from dashboard_api.connectors.contract import OperationResult, SourceIdentity
from dashboard_api.security.tenant_authorization import TenantScope


class Active:
    def is_set(self) -> bool:
        return False


def make_control() -> AnalyticsOperationControl:
    return AnalyticsOperationControl(
        limits=AnalyticsOperationLimits(
            deadline_seconds=10,
            max_rows=100,
            max_bytes=100_000,
            max_page_size=10,
            max_fields=20,
            max_filters=10,
        ),
        cancellation=Active(),
    )


class Resolver:
    def __init__(self, binding):
        self.binding = binding
        self.scopes = []

    async def resolve_approved_dataset(self, *, scope, dataset):
        self.scopes.append(scope)
        if self.binding is None:
            return None
        return self.binding


class SnapshotConnector:
    def __init__(self):
        self.requests = []

    async def read_page(self, source, *, scope, source_revision, query, page_token, limits):
        self.requests.append((source, scope, source_revision, query, page_token, limits))
        offset = int(page_token or "0")
        rows = (
            {"order_id": "syn-order-001", "region": "north", "amount": Decimal("120.00")},
            {"order_id": "syn-order-002", "region": "south", "amount": Decimal("80.00")},
        )
        page = rows[offset : offset + limits.page_size]
        next_offset = offset + len(page)
        return OperationResult(
            rows=page,
            row_count=len(page),
            result_bytes=256,
            next_page_token=str(next_offset) if next_offset < len(rows) else None,
        )


def test_snapshot_reader_uses_approved_mapping_and_preserves_decimal() -> None:
    async def exercise() -> None:
        scope = TenantScope(tenant_id=uuid4(), subject="synthetic-operator")
        dataset = AnalyticsDataset(
            dataset_id="synthetic-orders-object",
            source_id="synthetic-postgres",
            source_revision=1,
            dataset_revision=1,
        )
        binding = MappedDatasetSource(
            dataset=dataset,
            source=SourceIdentity(
                source_id="synthetic-postgres",
                engine="postgresql",
                secret_ref="secret://synthetic/orders",
                read_only=True,
            ),
            schema_name="public",
            table_name="orders",
            source_columns_by_field=(
                ("semantic.region", "region"),
                ("semantic.amount", "amount"),
            ),
            unique_key=("order_id",),
        )
        resolver = Resolver(binding)
        connector = SnapshotConnector()

        def connector_factory(*, scope, source_id, source_revision):
            assert scope == scope_expected
            assert source_id == "synthetic-postgres"
            assert source_revision == 1
            return connector

        scope_expected = scope
        reader = PostgresSnapshotChangeReader(
            datasets=resolver,
            connectors=connector_factory,
        )

        page = await reader.read_changes(
            scope=scope,
            dataset=dataset,
            after_sequence=0,
            limit=1,
            control=make_control(),
        )

        assert resolver.scopes == [scope]
        assert page.next_sequence == 1
        assert page.source_watermark == 2
        assert page.has_more is True
        assert page.changes[0].row.fields[1].cell.value == Decimal("120.00")
        assert connector.requests[0][3].table_name == "orders"
        assert connector.requests[0][3].columns == ("order_id", "region", "amount")


    asyncio.run(exercise())

def test_snapshot_reader_denies_missing_approved_mapping() -> None:
    async def exercise() -> None:
        scope = TenantScope(tenant_id=uuid4(), subject="synthetic-operator")
        dataset = AnalyticsDataset(
            dataset_id="unapproved-object",
            source_id="synthetic-postgres",
            source_revision=1,
            dataset_revision=1,
        )
        connector = SnapshotConnector()
        reader = PostgresSnapshotChangeReader(
            datasets=Resolver(None),
            connectors=lambda _scope, _source_id, _revision: connector,
        )

        with pytest.raises(PermissionError):
            await reader.read_changes(
                scope=scope,
                dataset=dataset,
                after_sequence=0,
                limit=10,
                control=make_control(),
            )
        assert connector.requests == []

    asyncio.run(exercise())
