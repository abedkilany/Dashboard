"""Approved mapping bindings for the PostgreSQL snapshot adapter; NOT_RUN."""

import asyncio
from datetime import datetime, timezone
from uuid import uuid4

from dashboard_api.analytics.contracts import AnalyticsDataset
from dashboard_api.connectors.contract import SourceIdentity
from dashboard_api.connectors.source_lifecycle import SourceConfiguration
from dashboard_api.discovery.mapping import (
    CatalogFieldBinding,
    MappingMethod,
    MappingRevision,
    MappingState,
)
from dashboard_api.discovery.postgres_catalog import (
    PostgresMappedDatasetResolver,
    dataset_revision_for_approved_mappings,
)
from dashboard_api.security.tenant_authorization import TenantScope


def run(awaitable):
    return asyncio.run(awaitable)


def test_resolver_requires_current_source_approved_mapping_and_explicit_key():
    tenant = uuid4()
    scope = TenantScope(tenant, "synthetic-subject")
    object_id = "cat2_" + "a" * 64
    field_id = "fld1_" + "b" * 64
    fingerprint = "fp2_" + "c" * 64
    source = SourceIdentity(
        source_id="synthetic-source",
        engine="postgresql",
        secret_ref="secret://source-config",
        read_only=True,
    )
    mapping = MappingRevision(
        mapping_id="mapping-1",
        tenant_id=tenant,
        source_id=source.source_id,
        source_revision=1,
        object_id=object_id,
        field_id=field_id,
        schema_fingerprint=fingerprint,
        target_id="order-id",
        method=MappingMethod.MANUAL,
        revision=1,
        parent_revision=None,
        created_by=scope.subject,
        created_at=datetime.now(timezone.utc),
        initial_state=MappingState.DRAFT,
    )
    dataset = AnalyticsDataset(
        dataset_id=object_id,
        source_id=source.source_id,
        source_revision=1,
        dataset_revision=dataset_revision_for_approved_mappings((mapping,)),
    )
    source_config = SourceConfiguration(tenant_id=tenant, identity=source, revision=1)
    field = CatalogFieldBinding(
        tenant_id=tenant,
        source_id=source.source_id,
        source_revision=1,
        object_id=object_id,
        field_id=field_id,
        schema_fingerprint=fingerprint,
        schema_name="public",
        object_name="orders",
        object_type="table",
        field_name="order_id",
        native_type="bigint",
        nullable=False,
    )

    class Sources:
        async def get(self, *, tenant_id, source_id):
            return source_config

    class Mappings:
        async def approved_for_source(self, *, tenant_id, source_id, source_revision):
            return (mapping,)

    class Catalog:
        async def resolve_field(self, **kwargs):
            return field

    resolver = PostgresMappedDatasetResolver(
        sources=Sources(),
        mappings=Mappings(),
        catalog=Catalog(),
        unique_keys_by_object={(source.source_id, "public", "orders"): ("order_id",)},
    )

    resolved = run(resolver.resolve_approved_dataset(scope=scope, dataset=dataset))
    assert resolved is not None
    assert resolved.dataset == dataset
    assert resolved.source == source
    assert resolved.source_columns_by_field == (("order-id", "order_id"),)
    assert resolved.unique_key == ("order_id",)

    stale = dataset.model_copy(update={"dataset_revision": dataset.dataset_revision + 1})
    assert run(resolver.resolve_approved_dataset(scope=scope, dataset=stale)) is None
