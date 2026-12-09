"""Server-only production composition for the PostgreSQL pilot runtime.

All credentials and connection URLs enter through deployment configuration.
The module intentionally has no development URL, cursor key, identity, or
synthetic result fallback.
"""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from dashboard_api.analytics.contracts import (
    AccessAction, AggregateField, AnalyticsDataset, AnalyticsOperationControl,
    AnalyticsOperationLimits, AnalyticsQuery, CancellationSignal, OrderDirection, SortField,
)
from dashboard_api.analytics.kpi import KpiDefinition
from dashboard_api.analytics.kpi_compatibility import validate_kpi_compatibility
from dashboard_api.analytics.postgres import (
    PostgresSnapshotChangeReader, create_postgres_analytics_components,
)
from dashboard_api.analytics.postgres_metadata import PostgresSemanticOperations
from dashboard_api.analytics.semantic import SemanticModel
from dashboard_api.analytics.semantic_api import SemanticApiService
from dashboard_api.analytics.semantic_result import (
    SemanticFreshness, SemanticProvenance, SemanticResult, SemanticValueState,
)
from dashboard_api.api.dashboard import DashboardServices
from dashboard_api.api.source_runtime import (
    PostgresSourceApiService, create_synthetic_postgres_connector_factory,
)
from dashboard_api.connectors.postgres_metadata import (
    PostgresCredentialReferenceAuthorizer, PostgresSourceConfigurationRepository,
)
from dashboard_api.connectors.source_lifecycle import SourceLifecycle
from dashboard_api.dashboard.exports import (
    DashboardExportGrant, DashboardExportService, EXPORTABLE_METADATA,
)
from dashboard_api.dashboard.interactions import (
    DashboardInteractionDispatcher, DashboardInteractionPlan,
    DashboardInteractionQueryAuthorization, DashboardQueryDispatchResult,
)
from dashboard_api.dashboard.postgres import PostgresDashboardOperations
from dashboard_api.dashboard.service import DashboardService
from dashboard_api.dashboard.visualization import (
    DashboardVisualizationService, VisualizationRegistry,
)
from dashboard_api.discovery.mapping import MappingService
from dashboard_api.discovery.postgres_catalog import (
    PostgresCatalogRepository, PostgresMappedDatasetResolver,
    dataset_revision_for_approved_mappings,
)
from dashboard_api.discovery.postgres_mapping import (
    PostgresMappingDecisionAuthorizer, PostgresMappingRepository,
)
from dashboard_api.security.mounted_secrets import PostgresAuthorizedSecretResolver
from dashboard_api.security.postgres_authorization import (
    PostgresAnalyticsAuthorization, PostgresResourceAuthorization,
)
from dashboard_api.security.postgres_membership import PostgresTenantMembershipStore
from dashboard_api.security.session_tokens import (
    OpaqueBearerAuthenticator, PostgresOpaqueSessionStore,
)


class _NeverCancelled:
    @staticmethod
    def is_set() -> bool:
        return False


def _required_cursor_key() -> bytes:
    path = os.environ.get("APP_ANALYTICS_CURSOR_KEY_FILE")
    if not path:
        raise RuntimeError("APP_ANALYTICS_CURSOR_KEY_FILE is required")
    secret_path = Path(path)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(secret_path, flags)
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) & 0o077:
            raise RuntimeError("analytics cursor key file permissions are invalid")
        chunks = bytearray()
        while len(chunks) <= 4096:
            piece = os.read(descriptor, min(1024, 4097 - len(chunks)))
            if not piece:
                break
            chunks.extend(piece)
        key = bytes(chunks)
    finally:
        os.close(descriptor)
    if len(key) < 32 or len(key) > 4096:
        raise RuntimeError("analytics cursor key length is invalid")
    return key.rstrip(b"\r\n")


@dataclass(slots=True)
class RuntimeServices:
    """Composed routers and database resources owned by one API process."""

    metadata_engine: AsyncEngine
    analytics_engine: AsyncEngine
    authenticator: OpaqueBearerAuthenticator
    session_store: PostgresOpaqueSessionStore
    memberships: PostgresTenantMembershipStore
    semantic: SemanticApiService
    dashboards: DashboardServices
    sources: PostgresSourceApiService

    async def close(self) -> None:
        await self.analytics_engine.dispose()
        await self.metadata_engine.dispose()

    async def ready(self) -> bool:
        try:
            expected = (
                (self.metadata_engine, "dashboard_metadata.auth_sessions"),
                (self.metadata_engine, "dashboard_metadata.source_configurations"),
                (self.metadata_engine, "dashboard_metadata.semantic_model_heads"),
                (self.metadata_engine, "dashboard_metadata.dashboard_heads"),
                (self.analytics_engine, "dashboard_analytics.rows"),
                (self.analytics_engine, "dashboard_analytics.sync_checkpoints"),
            )
            for engine, relation in expected:
                async with engine.connect() as connection:
                    resolved = await connection.execute(
                        text("SELECT to_regclass(:relation)"), {"relation": relation}
                    )
                    if resolved.scalar_one_or_none() is None:
                        return False
            return True
        except Exception:
            return False


class _DatasetResolver:
    """Resolve only the single fixed pilot table and exact approved field set."""

    def __init__(self, *, sources, mappings, mapped):
        self.sources = sources
        self.mappings = mappings
        self.mapped = mapped

    async def resolve_for_fields(
        self, *, scope, required_fields: frozenset[str]
    ) -> tuple[AnalyticsDataset, Any] | None:
        source = await self.sources.get(
            tenant_id=scope.tenant_id, source_id="synthetic-postgres"
        )
        if source is None or source.identity.engine != "postgresql":
            return None
        approved = await self.mappings.approved_for_source(
            tenant_id=scope.tenant_id,
            source_id=source.identity.source_id,
            source_revision=source.revision,
        )
        by_object: dict[str, list[Any]] = {}
        for mapping in approved:
            by_object.setdefault(mapping.object_id, []).append(mapping)
        candidates: list[tuple[AnalyticsDataset, Any]] = []
        for object_id, rows in by_object.items():
            if not all(any(row.target_id == field for row in rows) for field in required_fields):
                continue
            if len({row.target_id for row in rows}) != len(rows):
                continue
            dataset = AnalyticsDataset(
                dataset_id=object_id,
                source_id=source.identity.source_id,
                source_revision=source.revision,
                dataset_revision=dataset_revision_for_approved_mappings(tuple(rows)),
            )
            binding = await self.mapped.resolve_approved_dataset(
                scope=scope, dataset=dataset
            )
            if binding is None or (binding.schema_name, binding.table_name) != ("public", "orders"):
                continue
            bound_fields = {field for field, _ in binding.source_columns_by_field}
            if required_fields <= bound_fields:
                candidates.append((dataset, binding))
        return candidates[0] if len(candidates) == 1 else None

    async def resolve_dataset(self, *, scope, source_id: str, dataset_id: str) -> AnalyticsDataset:
        if source_id != "synthetic-postgres":
            raise PermissionError("source is not enabled")
        resolved = await self.resolve_for_fields(scope=scope, required_fields=frozenset())
        if resolved is not None and resolved[0].dataset_id == dataset_id:
            return resolved[0]
        source = await self.sources.get(tenant_id=scope.tenant_id, source_id=source_id)
        if source is None:
            raise LookupError("source unavailable")
        approved = await self.mappings.approved_for_source(
            tenant_id=scope.tenant_id, source_id=source_id, source_revision=source.revision
        )
        rows = tuple(row for row in approved if row.object_id == dataset_id)
        if not rows:
            raise LookupError("approved dataset unavailable")
        dataset = AnalyticsDataset(
            dataset_id=dataset_id, source_id=source_id, source_revision=source.revision,
            dataset_revision=dataset_revision_for_approved_mappings(rows),
        )
        binding = await self.mapped.resolve_approved_dataset(scope=scope, dataset=dataset)
        if binding is None or (binding.schema_name, binding.table_name) != ("public", "orders"):
            raise LookupError("approved dataset unavailable")
        return dataset

    async def lineage_ids(self, *, scope, dataset: AnalyticsDataset) -> dict[str, tuple[str, ...]]:
        rows = await self.mappings.approved_for_source(
            tenant_id=scope.tenant_id, source_id=dataset.source_id,
            source_revision=dataset.source_revision,
        )
        by_target: dict[str, list[str]] = {}
        for row in rows:
            if row.object_id == dataset.dataset_id:
                by_target.setdefault(row.target_id, []).append(row.mapping_id)
        return {target: tuple(sorted(ids)) for target, ids in by_target.items()}

    async def __call__(self, *, scope, source_id: str, dataset_id: str) -> AnalyticsDataset:
        return await self.resolve_dataset(scope=scope, source_id=source_id, dataset_id=dataset_id)


class _DashboardQueryPolicy(DashboardInteractionQueryAuthorization):
    def __init__(self, *, semantics, datasets, authorization):
        self.semantics, self.datasets, self.authorization = semantics, datasets, authorization

    async def authorize_interaction(self, *, scope, plan, cancellation):
        del cancellation
        definition = await self.semantics.read_kpi(
            scope=scope, kpi_id=plan.kpi_id, version=plan.kpi_version
        )
        model = await self.semantics.read_model(scope=scope, model_id=definition.semantic_model_id)
        measure = next((m for e in model.entities for m in e.measures if m.measure_id == definition.measure_id), None)
        if measure is None:
            raise PermissionError
        fields = frozenset((*plan.group_by, *(f.field_id for f in plan.filters), *((measure.field_id,) if measure.field_id else ())))
        resolved = await self.datasets.resolve_for_fields(scope=scope, required_fields=fields)
        if resolved is None:
            raise PermissionError
        dataset, _ = resolved
        return await self.authorization.authorize(
            scope=scope, dataset=dataset, action=AccessAction.QUERY,
            control=_control(),
        )


class _DashboardQueryDispatcher(DashboardInteractionDispatcher):
    def __init__(self, *, query, datasets, semantics, store):
        self.query, self.datasets, self.semantics, self.store = query, datasets, semantics, store

    async def dispatch(self, *, scope, plan, grant, cancellation):
        model = await self.semantics.read_model(scope=scope, model_id=plan.semantic_model_id)
        measure = next((m for e in model.entities for m in e.measures if m.field_id == plan.aggregate.field_id), None)
        fields = frozenset((*plan.group_by, *(f.field_id for f in plan.filters), *((measure.field_id,) if measure and measure.field_id else ())))
        resolved = await self.datasets.resolve_for_fields(scope=scope, required_fields=fields)
        if resolved is None or resolved[0] != grant.dataset:
            raise PermissionError
        outcome = await self.store.read_sync_status(
            scope=scope, dataset=grant.dataset, control=_control(1)
        )
        if (
            outcome.freshness.value != "current" or outcome.checkpoint is None
            or outcome.checkpoint.fresh_source_as_of is None
        ):
            raise RuntimeError("dataset is not completely synchronized")
        request = AnalyticsQuery(
            dataset=grant.dataset, field_ids=plan.group_by, group_by=plan.group_by,
            aggregates=(plan.aggregate,), filters=plan.filters,
            order_by=tuple(SortField(field_id=field_id, direction=OrderDirection.ASC) for field_id in plan.group_by),
            page_size=plan.page_size, cursor=plan.cursor,
        )
        control = AnalyticsOperationControl(
            limits=AnalyticsOperationLimits(
                deadline_seconds=10, max_rows=10_000, max_bytes=10 * 1024 * 1024,
                max_page_size=plan.page_size, max_fields=128, max_filters=32,
            ),
            cancellation=cancellation,
        )
        page = await self.query.execute_page(scope=scope, request=request, control=control)
        observed = page.as_of
        now = datetime.now(timezone.utc)
        mapping_lineage = await self.datasets.lineage_ids(scope=scope, dataset=grant.dataset)
        provenance_items = []
        for field in (*plan.group_by, plan.aggregate.output_id):
            source_field = plan.aggregate.field_id if field == plan.aggregate.output_id else field
            lineage = mapping_lineage.get(source_field or "", ())
            if field == plan.aggregate.output_id and source_field is None:
                lineage = tuple(sorted({item for ids in mapping_lineage.values() for item in ids}))
            if not lineage:
                raise RuntimeError("approved mapping lineage is unavailable")
            provenance_items.append(SemanticProvenance(
                model_id=plan.semantic_model_id, model_revision=plan.semantic_model_revision,
                dataset_id=grant.dataset.dataset_id, dataset_revision=grant.dataset.dataset_revision,
                source_id=grant.dataset.source_id, source_revision=grant.dataset.source_revision,
                field_id=field, lineage_ids=lineage, observed_at=observed,
                freshness_checked_at=now,
            ))
        provenance = tuple(provenance_items)
        return DashboardQueryDispatchResult(query=request, page=page, provenance=provenance)


class _ExportPolicy:
    def __init__(self, *, semantics, authorization, dashboards):
        self.semantics, self.authorization, self.dashboards = semantics, authorization, dashboards

    async def authorize_export(self, *, scope, dashboard_id):
        if not await self.authorization.is_allowed(
            scope=scope, resource_type="dashboard", resource_id=dashboard_id, action="read"
        ):
            return None
        try:
            record = await self.dashboards.read(scope=scope, dashboard_id=dashboard_id)
            fields: set[str] = set()
            for tile in record.layout.tiles:
                definition = await self.semantics.read_kpi(scope=scope, kpi_id=tile.kpi_id, version=tile.kpi_version)
                model = await self.semantics.read_model(scope=scope, model_id=definition.semantic_model_id)
                measure = next(m for e in model.entities for m in e.measures if m.measure_id == definition.measure_id)
                if measure.field_id:
                    fields.add(measure.field_id)
                fields.update(d.field_id for e in model.entities for d in e.dimensions)
            fields.add("dashboard_value")
            return DashboardExportGrant(
                dashboard_id=dashboard_id, allowed_field_ids=tuple(sorted(fields)),
                allowed_metadata=frozenset(EXPORTABLE_METADATA), max_rows=1_000,
                max_bytes=10 * 1024 * 1024,
            )
        except Exception:
            return None


class _SemanticTargetAuthorization:
    """Permit only current tenant semantic fields with a live model grant."""

    def __init__(self, *, engine, resource_authorization):
        self.engine, self.resource_authorization = engine, resource_authorization

    async def is_target_authorized(self, *, scope, target_id: str) -> bool:
        try:
            async with self.engine.begin() as connection:
                await connection.execute(text("SET LOCAL ROLE dashboard_app"))
                await connection.execute(text("SELECT set_config('app.tenant_id', :tenant, true)"),
                                         {"tenant": str(scope.tenant_id)})
                await connection.execute(text("SELECT set_config('app.subject_ref', :subject, true)"),
                                         {"subject": scope.subject})
                definitions = (await connection.execute(text(
                    "SELECT h.model_id, r.definition FROM dashboard_metadata.semantic_model_heads h "
                    "JOIN dashboard_metadata.semantic_model_revisions r ON r.tenant_id=h.tenant_id "
                    "AND r.model_id=h.model_id AND r.revision=h.current_revision "
                    "WHERE h.tenant_id=:tenant"
                ), {"tenant": str(scope.tenant_id)})).mappings().all()
            for row in definitions:
                definition = SemanticModel.model_validate(row["definition"])
                known = any(
                    dimension.field_id == target_id
                    for entity in definition.entities for dimension in entity.dimensions
                ) or any(
                    measure.field_id == target_id
                    for entity in definition.entities for measure in entity.measures
                )
                if known and await self.resource_authorization.is_allowed(
                    scope=scope, resource_type="semantic_model", resource_id=row["model_id"], action="read"
                ):
                    return True
            return False
        except Exception:
            return False


def _control(page_size: int = 1_000) -> AnalyticsOperationControl:
    return AnalyticsOperationControl(
        limits=AnalyticsOperationLimits(
            deadline_seconds=10, max_rows=10_000, max_bytes=10 * 1024 * 1024,
            max_page_size=page_size, max_fields=128, max_filters=32,
        ), cancellation=_NeverCancelled(),
    )


def _resolve_kpi_filters(definition, dimensions):
    """Translate semantic dimension IDs to approved analytical field IDs."""
    from dashboard_api.analytics.contracts import FieldComparison

    filters = []
    required = set()
    for item in definition.filters:
        dimension = dimensions.get(item.dimension_id)
        if dimension is None:
            raise PermissionError("KPI filter is unavailable")
        required.add(dimension.field_id)
        filters.append(FieldComparison(
            field_id=dimension.field_id, operator=item.operator, operand=item.value,
        ))
    return filters, required


def create_runtime(settings) -> RuntimeServices:
    """Build the complete pilot service graph using mandatory server settings."""
    metadata_secret = settings.metadata_database_url
    analytics_secret = settings.analytics_database_url
    if metadata_secret is None or analytics_secret is None:
        raise RuntimeError("metadata and analytics database URLs are required")
    metadata_url = metadata_secret.get_secret_value()
    analytics_url = analytics_secret.get_secret_value()
    if (
        make_url(metadata_url).drivername != "postgresql+psycopg"
        or make_url(analytics_url).drivername != "postgresql+psycopg"
    ):
        raise RuntimeError("metadata and analytics database URLs must use PostgreSQL psycopg")
    cursor_key = _required_cursor_key()
    metadata_engine = create_async_engine(metadata_url, pool_pre_ping=True)
    resource_authorization = PostgresResourceAuthorization(metadata_engine)
    analytics_authorization = PostgresAnalyticsAuthorization(metadata_engine)
    source_repository = PostgresSourceConfigurationRepository(metadata_engine)
    credential_authorizer = PostgresCredentialReferenceAuthorizer(metadata_engine)
    catalog = PostgresCatalogRepository(metadata_engine)
    mappings = PostgresMappingRepository(metadata_engine)
    secret_resolver = PostgresAuthorizedSecretResolver(
        repository=source_repository,
        credential_authorizer=credential_authorizer,
        root=settings.source_secret_root,
    )
    mapped = PostgresMappedDatasetResolver(
        sources=source_repository, mappings=mappings, catalog=catalog,
        unique_keys_by_object={("synthetic-postgres", "public", "orders"): ("order_id",)},
    )
    datasets = _DatasetResolver(sources=source_repository, mappings=mappings, mapped=mapped)
    connector_factory = create_synthetic_postgres_connector_factory(
        secrets=secret_resolver, credential_authorizer=credential_authorizer,
    )
    snapshot_reader = PostgresSnapshotChangeReader(datasets=mapped, connectors=connector_factory)
    store, sync, query, analytics_engine = create_postgres_analytics_components(
        database_url=analytics_url, authorization=analytics_authorization,
        source=snapshot_reader, cursor_key=cursor_key,
    )
    semantic_operations = PostgresSemanticOperations(metadata_engine)
    semantic = SemanticApiService(
        authorization=resource_authorization,
        operations=semantic_operations,
        compatibility_validator=validate_kpi_compatibility,
    )

    async def execute_kpi(*, scope, definition: KpiDefinition) -> SemanticResult:
        model = await semantic_operations.read_model(scope=scope, model_id=definition.semantic_model_id)
        measure_entry = next(
            ((entity, item) for entity in model.entities for item in entity.measures
             if item.measure_id == definition.measure_id), None
        )
        if measure_entry is None:
            raise PermissionError("KPI measure is unavailable")
        _, measure = measure_entry
        dimensions = {d.dimension_id: d for entity in model.entities for d in entity.dimensions}
        filters, required = _resolve_kpi_filters(definition, dimensions)
        if measure.field_id:
            required.add(measure.field_id)
        resolved = await datasets.resolve_for_fields(scope=scope, required_fields=frozenset(required))
        if resolved is None:
            raise PermissionError("approved KPI dataset is unavailable or ambiguous")
        dataset, binding = resolved
        query_request = AnalyticsQuery(
            dataset=dataset, aggregates=(AggregateField(
                output_id="semantic_value", operation=measure.operation, field_id=measure.field_id,
            ),), filters=tuple(filters), page_size=1,
        )
        page = await query.execute_page(scope=scope, request=query_request, control=_control(1))
        if not page.rows or page.status.value != "complete":
            raise RuntimeError("aggregate result is unavailable")
        cell = page.rows[0].fields[0].cell
        if cell.state.value == "value":
            state, value = SemanticValueState.VALUE, cell.value
        elif cell.state.value == "null":
            state, value = SemanticValueState.NULL, None
        else:
            state, value = SemanticValueState.UNAVAILABLE, None
        freshness = SemanticFreshness.UNAVAILABLE
        observed_as_of = None
        try:
            outcome = await store.read_sync_status(scope=scope, dataset=dataset, control=_control(1))
            checkpoint = outcome.checkpoint
            if outcome.freshness.value == "current" and checkpoint is not None and checkpoint.fresh_source_as_of is not None:
                freshness = SemanticFreshness.CURRENT
                observed_as_of = checkpoint.fresh_source_as_of
            elif outcome.freshness.value == "stale" and checkpoint is not None and checkpoint.fresh_source_as_of is not None:
                freshness = SemanticFreshness.STALE
                observed_as_of = checkpoint.fresh_source_as_of
        except Exception:
            freshness = SemanticFreshness.UNAVAILABLE
        if freshness is SemanticFreshness.UNAVAILABLE:
            state, value = SemanticValueState.UNAVAILABLE, None
        field_id = measure.field_id or "semantic_value"
        mapping_lineage = await datasets.lineage_ids(scope=scope, dataset=dataset)
        lineage_ids = mapping_lineage.get(field_id, ())
        if not lineage_ids:
            lineage_ids = tuple(sorted({item for ids in mapping_lineage.values() for item in ids}))
        provenance = SemanticProvenance(
            model_id=model.model_id, model_revision=model.revision,
            dataset_id=dataset.dataset_id, dataset_revision=dataset.dataset_revision,
            source_id=dataset.source_id, source_revision=dataset.source_revision,
            field_id=field_id, lineage_ids=lineage_ids,
            observed_at=observed_as_of, freshness_checked_at=datetime.now(timezone.utc),
        )
        return SemanticResult(
            kpi_id=definition.kpi_id, kpi_version=definition.version,
            state=state, value=value, freshness=freshness, provenance=provenance,
        )

    semantic_operations.set_query_executor(execute_kpi)
    dashboard_service = DashboardService(
        authorization=resource_authorization,
        operations=PostgresDashboardOperations(metadata_engine),
    )
    from dashboard_api.dashboard.interactions import DashboardInteractionService
    from dashboard_api.dashboard.visualization import DashboardVisualizationService
    interactions = DashboardInteractionService(
        dashboards=dashboard_service, semantics=semantic,
        dispatcher=_DashboardQueryDispatcher(query=query, datasets=datasets, semantics=semantic, store=store),
        query_authorization=_DashboardQueryPolicy(
            semantics=semantic, datasets=datasets, authorization=analytics_authorization,
        ),
    )
    visualizations = DashboardVisualizationService(
        dashboards=dashboard_service, semantics=semantic, interactions=interactions,
        registry=VisualizationRegistry.with_builtins(),
    )
    exports = DashboardExportService(
        dashboards=dashboard_service,
        policy=_ExportPolicy(semantics=semantic, authorization=resource_authorization, dashboards=dashboard_service),
        visualizations=visualizations,
    )
    async def read_sync_status(*, scope, sync_id: str):
        dataset = await datasets.resolve_dataset(
            scope=scope, source_id="synthetic-postgres", dataset_id=sync_id
        )
        return await store.read_sync_status(scope=scope, dataset=dataset, control=_control(1))

    mapping_service = MappingService(
        catalog=catalog,
        targets=_SemanticTargetAuthorization(engine=metadata_engine, resource_authorization=resource_authorization),
        repository=mappings,
        decision_authorizer=PostgresMappingDecisionAuthorizer(metadata_engine),
    )
    lifecycle = SourceLifecycle(
        repository=source_repository, credential_authorizer=credential_authorizer,
    )
    sources = PostgresSourceApiService(
        configurations=source_repository, lifecycle=lifecycle,
        connector_factory=connector_factory, catalog_recorder=catalog,
        mappings=mapping_service, sync=sync, dataset_resolver=datasets,
        sync_status_reader=read_sync_status,
    )
    session_store = PostgresOpaqueSessionStore(metadata_engine)
    return RuntimeServices(
        metadata_engine=metadata_engine, analytics_engine=analytics_engine,
        authenticator=OpaqueBearerAuthenticator(session_store), session_store=session_store,
        memberships=PostgresTenantMembershipStore(metadata_engine), semantic=semantic,
        dashboards=DashboardServices(
            dashboards=dashboard_service, interactions=interactions,
            visualizations=visualizations, exports=exports,
        ),
        sources=sources,
    )
