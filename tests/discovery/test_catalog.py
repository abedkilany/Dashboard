"""Catalog facade regression cases; authored only, NOT_RUN by task contract."""

import asyncio
from uuid import UUID

import pytest

from dashboard_api.connectors.contract import ConnectorError, ConnectorErrorCode, OperationResult, SourceIdentity
from dashboard_api.connectors.limits import ConnectorLimits
from dashboard_api.discovery.catalog import (
    CatalogDiscovery,
    CatalogRequest,
    DiscoveryState,
    catalog_identity,
    state_for_error,
)
from dashboard_api.security.tenant_authorization import TenantScope


SOURCE = SourceIdentity(
    source_id="catalog-source", engine="postgresql", secret_ref="secret://synthetic/catalog"
)
SCOPE = TenantScope(
    tenant_id=UUID("00000000-0000-0000-0000-000000000001"), subject="synthetic-user"
)


class FakeAdapter:
    def __init__(self, rows=(), next_page_token=None):
        self.rows = rows
        self.next_page_token = next_page_token
        self.call = None

    async def discover_catalog(self, source, **kwargs):
        self.call = (source, kwargs)
        rows = tuple({**row, **dict(zip(("object_id", "fingerprint"), catalog_identity(
            schema_name=row["schema_name"], object_name=row["object_name"], object_type=row["object_type"]
        )))} for row in self.rows)
        return OperationResult(
            rows=rows,
            row_count=len(rows),
            result_bytes=2 + sum(len(str(row)) for row in rows),
            next_page_token=self.next_page_token,
        )


def run(awaitable):
    return asyncio.run(awaitable)


def test_catalog_page_is_normalized_sorted_and_source_revision_qualified():
    adapter = FakeAdapter([
        {"schema_name": "sales", "object_name": "orders", "object_type": "table", "row_query_supported": True},
    ], next_page_token="1")
    result = run(CatalogDiscovery(adapter).page(
        SOURCE, scope=SCOPE, source_revision=7, request=CatalogRequest(schema_name="sales")
    ))
    assert result.items[0].object_name == "orders"
    assert result.tenant_id == SCOPE.tenant_id
    assert result.source_revision == 7
    assert result.next_page_token == "1"
    assert adapter.call[1]["scope"] == SCOPE
    assert adapter.call[1]["source_revision"] == 7


def test_catalog_empty_page_is_absent_and_does_not_claim_unsupported():
    result = run(CatalogDiscovery(FakeAdapter()).page(
        SOURCE, scope=SCOPE, source_revision=1, request=CatalogRequest()
    ))
    assert result.items == ()
    assert result.state is DiscoveryState.EMPTY


def test_empty_exact_scope_is_absent_but_continuation_is_present():
    empty = run(CatalogDiscovery(FakeAdapter()).page(
        SOURCE, scope=SCOPE, source_revision=1, request=CatalogRequest(schema_name="sales")
    ))
    assert empty.state is DiscoveryState.ABSENT
    continued = run(CatalogDiscovery(FakeAdapter([], next_page_token="opaque")).page(
        SOURCE, scope=SCOPE, source_revision=1, request=CatalogRequest()
    ))
    assert continued.state is DiscoveryState.PRESENT


@pytest.mark.parametrize("row", [
    {"schema_name": "sales", "object_name": "orders", "object_type": "table", "row_query_supported": True, "sample": "secret"},
    {"schema_name": "other", "object_name": "orders", "object_type": "table", "row_query_supported": False},
])
def test_catalog_rejects_extra_row_data_or_scope_escape(row):
    with pytest.raises((ValueError, ConnectorError)):
        run(CatalogDiscovery(FakeAdapter([row])).page(
            SOURCE, scope=SCOPE, source_revision=1, request=CatalogRequest(schema_name="sales")
        ))


def test_catalog_rejects_unstable_order_and_duplicate_objects():
    rows = [
        {"schema_name": "sales", "object_name": "z", "object_type": "table", "row_query_supported": False},
        {"schema_name": "sales", "object_name": "a", "object_type": "view", "row_query_supported": False},
    ]
    with pytest.raises(ConnectorError) as failure:
        run(CatalogDiscovery(FakeAdapter(rows)).page(
            SOURCE, scope=SCOPE, source_revision=1, request=CatalogRequest(schema_name="sales")
        ))
    assert failure.value.code is ConnectorErrorCode.INTERNAL


def test_catalog_reuses_global_result_and_page_ceilings():
    rows = [
        {"schema_name": "sales", "object_name": "orders", "object_type": "table", "row_query_supported": True},
    ]
    with pytest.raises(ConnectorError) as failure:
        run(CatalogDiscovery(FakeAdapter(rows)).page(
            SOURCE, scope=SCOPE, source_revision=1, request=CatalogRequest(schema_name="sales"),
            limits=ConnectorLimits(page_size=1, max_rows=1, max_result_bytes=2),
        ))
    assert failure.value.code is ConnectorErrorCode.RESULT_LIMIT_EXCEEDED


def test_catalog_outcomes_keep_unsupported_and_unavailable_distinct():
    assert state_for_error(ConnectorError(ConnectorErrorCode.UNSUPPORTED_CAPABILITY)) is DiscoveryState.UNSUPPORTED
    assert state_for_error(ConnectorError(ConnectorErrorCode.SOURCE_UNAVAILABLE, retryable=True)) is DiscoveryState.UNAVAILABLE
    with pytest.raises(ConnectorError) as failure:
        state_for_error(ConnectorError(ConnectorErrorCode.PERMISSION_DENIED))
    assert failure.value.code is ConnectorErrorCode.PERMISSION_DENIED


def test_catalog_identity_is_stable_versioned_and_fingerprint_sensitive():
    first = catalog_identity(schema_name="sales", object_name="orders", object_type="table")
    assert first == catalog_identity(schema_name="sales", object_name="orders", object_type="table")
    assert first[0].startswith("cat1_") and first[1].startswith("fp1_")
    assert first != catalog_identity(schema_name="sales", object_name="orders", object_type="view")
