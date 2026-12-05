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
    state_for_error,
    exact_lookup_object_ids,
)
from dashboard_api.discovery.catalog_contract import (
    catalog_identity,
    decode_catalog_token,
    encode_catalog_token,
    field_identity,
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
        SOURCE, scope=SCOPE, source_revision=1,
        request=CatalogRequest(schema_name="sales", object_name="orders")
    ))
    assert empty.state is DiscoveryState.ABSENT
    assert empty.exact_object_ids == exact_lookup_object_ids(
        tenant_id=SCOPE.tenant_id, source_id=SOURCE.source_id, source_revision=1,
        schema_name="sales", object_name="orders",
    )
    other = run(CatalogDiscovery(FakeAdapter()).page(
        SOURCE, scope=SCOPE, source_revision=1,
        request=CatalogRequest(schema_name="sales", object_name="customers"),
    ))
    assert set(empty.exact_object_ids).isdisjoint(other.exact_object_ids)
    terminal = run(CatalogDiscovery(FakeAdapter()).page(
        SOURCE, scope=SCOPE, source_revision=1, page_token="opaque",
        request=CatalogRequest(schema_name="sales", object_name="orders"),
    ))
    assert terminal.state is DiscoveryState.EMPTY
    assert terminal.exact_object_ids == ()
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


def test_catalog_rejects_object_outside_exact_object_request():
    adapter = FakeAdapter([
        {"schema_name": "sales", "object_name": "customers", "object_type": "table",
         "row_query_supported": True},
    ])
    with pytest.raises(ConnectorError) as failure:
        run(CatalogDiscovery(adapter).page(
            SOURCE, scope=SCOPE, source_revision=1,
            request=CatalogRequest(schema_name="sales", object_name="orders"),
        ))
    assert failure.value.code is ConnectorErrorCode.INTERNAL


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
    first = catalog_identity(schema_name="sales", object_name="orders", object_type="table",
                             fields=(("id", "integer", False),))
    assert first == catalog_identity(schema_name="sales", object_name="orders", object_type="table",
                                      fields=(("id", "integer", False),))
    assert first[0].startswith("cat2_") and first[1].startswith("fp2_")
    assert first != catalog_identity(schema_name="sales", object_name="orders", object_type="table",
                                     fields=(("id", "bigint", False),))
    assert first != catalog_identity(schema_name="sales", object_name="orders", object_type="table",
                                     fields=(("id", "integer", True),))


def test_field_identity_is_tenant_source_revision_and_object_scoped():
    original = field_identity(tenant_id=str(SCOPE.tenant_id), source_id="catalog-source",
                              source_revision=1, object_id="cat2_" + "a" * 64, name="id")
    assert original.startswith("fld1_")
    assert original != field_identity(tenant_id=str(SCOPE.tenant_id), source_id="catalog-source",
                                      source_revision=2, object_id="cat2_" + "a" * 64, name="id")


def test_catalog_continuation_binds_scope_source_revision_and_selection():
    context = (str(SCOPE.tenant_id), "catalog-source", 3, "sales", "orders", ("sales",), (("sales", "orders"),))
    token = encode_catalog_token(offset=4, context=context)
    assert decode_catalog_token(token, max_rows=10, context=context) == 4
    with pytest.raises(ValueError):
        decode_catalog_token(token, max_rows=10, context=(str(SCOPE.tenant_id), "other-source", 3, "sales", "orders", ("sales",), (("sales", "orders"),)))
    with pytest.raises(ValueError):
        decode_catalog_token(token, max_rows=10, context=(str(SCOPE.tenant_id), "catalog-source", 4, "sales", "orders", ("sales",), (("sales", "orders"),)))
    with pytest.raises(ValueError):
        decode_catalog_token(token, max_rows=10, context=(str(SCOPE.tenant_id), "catalog-source", 3, "sales", "customers", ("sales",), (("sales", "orders"),)))
