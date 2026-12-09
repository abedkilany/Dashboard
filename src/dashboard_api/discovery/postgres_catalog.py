"""Durable value-free discovery catalog and approved dataset resolution."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Mapping
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from dashboard_api.analytics.contracts import AnalyticsDataset
from dashboard_api.connectors.contract import SourceIdentity
from dashboard_api.connectors.source_lifecycle import SourceConfigurationRepository
from dashboard_api.discovery.catalog import CatalogPage
from dashboard_api.discovery.mapping import (
    CatalogFieldBinding,
    MappingRevision,
    MappingRepository,
)
from dashboard_api.security.tenant_authorization import TenantScope


class PostgresCatalogRepository:
    """Record discovery fields by tenant/source/revision; never stores rows."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def record_page(self, *, scope: TenantScope, page: CatalogPage) -> None:
        if not isinstance(scope, TenantScope) or scope.tenant_id != page.tenant_id:
            raise ValueError("catalog scope mismatch")
        async with self._engine.begin() as connection:
            await _scope(connection, scope)
            for item in page.items:
                for field in item.fields:
                    values = {
                        "tenant_id": str(scope.tenant_id),
                        "source_id": page.source_id,
                        "source_revision": page.source_revision,
                        "object_id": item.object_id,
                        "field_id": field.field_id,
                        "schema_fingerprint": item.fingerprint,
                        "schema_name": item.schema_name,
                        "object_name": item.object_name,
                        "object_type": item.object_type.value,
                        "field_name": field.name,
                        "native_type": field.native_type,
                        "nullable": field.nullable,
                        "row_query_supported": item.row_query_supported,
                    }
                    await connection.execute(text(
                        "INSERT INTO dashboard_metadata.source_catalog_fields "
                        "(tenant_id,source_id,source_revision,object_id,field_id,schema_fingerprint,schema_name,"
                        "object_name,object_type,field_name,native_type,nullable,row_query_supported) "
                        "VALUES (:tenant_id,:source_id,:source_revision,:object_id,:field_id,:schema_fingerprint,"
                        ":schema_name,:object_name,:object_type,:field_name,:native_type,:nullable,:row_query_supported) "
                        "ON CONFLICT (tenant_id,source_id,source_revision,object_id,field_id) DO NOTHING"
                    ), values)
            await connection.execute(text(
                "INSERT INTO dashboard_metadata.audit_events "
                "(event_id,tenant_id,actor_ref,action,target_ref,outcome,request_id) "
                "VALUES (:event_id,:tenant_id,:actor,'source.catalog.discovered',:target,'success',:request_id)"
            ), {"event_id": str(uuid4()), "tenant_id": str(scope.tenant_id),
                "actor": scope.subject, "target": f"{page.source_id}@{page.source_revision}",
                "request_id": str(uuid4())})

    async def resolve_field(
        self, *, scope: TenantScope, source_id: str, source_revision: int,
        object_id: str, field_id: str,
    ) -> CatalogFieldBinding | None:
        async with self._engine.begin() as connection:
            await _scope(connection, scope)
            row = (await connection.execute(text(
                "SELECT tenant_id,source_id,source_revision,object_id,field_id,schema_fingerprint,"
                "schema_name,object_name,object_type,field_name,native_type,nullable "
                "FROM dashboard_metadata.source_catalog_fields WHERE tenant_id=:tenant_id "
                "AND source_id=:source_id AND source_revision=:source_revision "
                "AND object_id=:object_id AND field_id=:field_id"
            ), {"tenant_id": str(scope.tenant_id), "source_id": source_id,
                "source_revision": source_revision, "object_id": object_id,
                "field_id": field_id})).mappings().one_or_none()
        if row is None:
            return None
        return CatalogFieldBinding(
            tenant_id=row["tenant_id"], source_id=row["source_id"],
            source_revision=row["source_revision"], object_id=row["object_id"],
            field_id=row["field_id"], schema_fingerprint=row["schema_fingerprint"],
            schema_name=row["schema_name"], object_name=row["object_name"],
            object_type=row["object_type"], field_name=row["field_name"],
            native_type=row["native_type"], nullable=row["nullable"],
        )


@dataclass(frozen=True, slots=True)
class ResolvedMappedDatasetSource:
    """Minimal binding consumed by the bounded synthetic snapshot reader."""

    dataset: AnalyticsDataset
    source: SourceIdentity
    schema_name: str
    table_name: str
    source_columns_by_field: tuple[tuple[str, str], ...]
    unique_key: tuple[str, ...]


class PostgresMappedDatasetResolver:
    """Resolve current approved mappings against current source/catalog state."""

    def __init__(
        self,
        *,
        sources: SourceConfigurationRepository,
        mappings: MappingRepository,
        catalog: PostgresCatalogRepository,
        unique_keys_by_object: Mapping[tuple[str, str, str], tuple[str, ...]],
    ) -> None:
        self._sources = sources
        self._mappings = mappings
        self._catalog = catalog
        # Explicit operator code configuration, keyed by source/schema/object.
        self._unique_keys = dict(unique_keys_by_object)

    async def resolve_approved_dataset(
        self, *, scope: TenantScope, dataset: AnalyticsDataset
    ) -> ResolvedMappedDatasetSource | None:
        if not isinstance(scope, TenantScope) or type(dataset) is not AnalyticsDataset:
            return None
        try:
            source_config = await self._sources.get(
                tenant_id=scope.tenant_id, source_id=dataset.source_id
            )
            if source_config is None or source_config.revision != dataset.source_revision:
                return None
            approved = await self._mappings.approved_for_source(
                tenant_id=scope.tenant_id,
                source_id=dataset.source_id,
                source_revision=dataset.source_revision,
            )
            bindings = [row for row in approved if row.object_id == dataset.dataset_id]
            if not bindings:
                return None
            field_bindings: list[tuple[MappingRevision, CatalogFieldBinding]] = []
            for mapping in bindings:
                field = await self._catalog.resolve_field(
                    scope=scope, source_id=dataset.source_id,
                    source_revision=dataset.source_revision,
                    object_id=mapping.object_id, field_id=mapping.field_id,
                )
                if field is None or field.schema_fingerprint != mapping.schema_fingerprint:
                    return None
                field_bindings.append((mapping, field))
            object_shapes = {
                (field.schema_name, field.object_name, field.object_type)
                for _, field in field_bindings
            }
            if len(object_shapes) != 1:
                return None
            schema_name, table_name, object_type = next(iter(object_shapes))
            if object_type != "table":
                return None
            unique_key = self._unique_keys.get((dataset.source_id, schema_name, table_name))
            if not unique_key or any(not isinstance(item, str) or not item for item in unique_key):
                return None
            field_bindings.sort(key=lambda pair: pair[0].target_id)
            if len({row.target_id for row, _ in field_bindings}) != len(field_bindings):
                return None
            revision = dataset_revision_for_approved_mappings(
                tuple(row for row, _ in field_bindings)
            )
            if dataset.dataset_revision != revision:
                return None
            return ResolvedMappedDatasetSource(
                dataset=dataset,
                source=source_config.identity,
                schema_name=schema_name,
                table_name=table_name,
                source_columns_by_field=tuple(
                    (row.target_id, field.field_name) for row, field in field_bindings
                ),
                unique_key=unique_key,
            )
        except Exception:
            return None


async def _scope(connection, scope: TenantScope) -> None:
    await connection.execute(text("SET LOCAL ROLE dashboard_app"))
    await connection.execute(text("SELECT set_config('app.tenant_id', :tenant, true)"),
        {"tenant": str(scope.tenant_id)})


def dataset_revision_for_approved_mappings(mappings: tuple[MappingRevision, ...]) -> int:
    """Derive a stable positive revision from the complete approved mapping set."""
    material = [
        [row.mapping_id, row.revision, row.target_id, row.field_id, row.schema_fingerprint]
        for row in sorted(mappings, key=lambda item: item.target_id)
    ]
    return int(hashlib.sha256(
        json.dumps(material, separators=(",", ":"), ensure_ascii=True).encode()
    ).hexdigest()[:15], 16)
