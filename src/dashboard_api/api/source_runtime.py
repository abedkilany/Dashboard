"""Server-side source API orchestration for the authenticated pilot.

No client-controlled credential value is passed to connectors. Credential
resolution remains the injected, tenant/source/revision-bound resolver used by
the PostgreSQL connector, while lifecycle, mapping, and sync policies enforce
their own current grants.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Protocol
from uuid import uuid4

from dashboard_api.analytics.contracts import (
    AnalyticsDataset,
    AnalyticsOperationControl,
    AnalyticsOperationLimits,
)
from dashboard_api.analytics.sync import IncrementalSync, SyncOutcome
from dashboard_api.api.sources import (
    MappingDecisionResponse,
    RegisteredSourceResponse,
    SourceApiService,
)
from dashboard_api.connectors.contract import SourceIdentity
from dashboard_api.connectors.limits import ConnectorLimits, PoolConfig
from dashboard_api.connectors.postgresql import PostgresConnector, TableReadPolicy
from dashboard_api.connectors.source_lifecycle import (
    SourceConfigurationRepository,
    SourceLifecycle,
)
from dashboard_api.discovery.catalog import CatalogDiscovery, CatalogPage
from dashboard_api.discovery.catalog_contract import CatalogRequest
from dashboard_api.discovery.mapping import MappingAction, MappingService
from dashboard_api.discovery.mapping import MappingSnapshot, MappingState
from dashboard_api.security.tenant_authorization import TenantScope


class SourceConnectorFactory(Protocol):
    """Build a connector whose secret resolver reauthorizes every operation."""

    def __call__(self, *, scope: TenantScope, source_id: str, source_revision: int): ...


class ApprovedDatasetResolver(Protocol):
    """Resolve a dataset only from current, tenant-owned approved mappings."""

    async def __call__(
        self, *, scope: TenantScope, source_id: str, dataset_id: str
    ) -> AnalyticsDataset: ...


class SyncStatusReader(Protocol):
    """Read a persisted sync receipt under current tenant/resource policy."""

    async def __call__(self, *, scope: TenantScope, sync_id: str) -> SyncOutcome: ...


class CatalogRecorder(Protocol):
    """Persist sanitized catalog pages under tenant/source/revision scope."""

    async def record_page(self, *, scope: TenantScope, page: CatalogPage) -> None: ...


class _NeverCancelled:
    def is_set(self) -> bool:
        return False


def create_synthetic_postgres_connector_factory(
    *, secrets, credential_authorizer,
) -> SourceConnectorFactory:
    """Create the one explicitly enabled synthetic pilot connector profile.

    The server allowlist fixes the source database surface to the seeded
    ``public.orders`` table and its primary key. Other registered source IDs or
    table names are denied until an operator provisions a separate profile.
    The resolver/authorizer must bind each secret reference to the tenant,
    source ID and exact source revision on every connector operation.
    """
    def create(*, scope: TenantScope, source_id: str, source_revision: int) -> PostgresConnector:
        del scope  # Each operation receives and validates the actual scope.
        if source_id != "synthetic-postgres" or source_revision < 1:
            raise PermissionError("source profile unavailable")
        return PostgresConnector(
            secrets=secrets,
            credential_authorizer=credential_authorizer,
            allowed_schemas=frozenset({"public"}),
            discovery_schema_grants=frozenset(),
            discovery_objects=frozenset({("public", "orders")}),
            allowed_tables={
                ("public", "orders"): TableReadPolicy(
                    columns=frozenset({"order_id", "ordered_at", "region", "amount"}),
                    unique_key=("order_id",),
                ),
            },
            pool=PoolConfig(max_concurrency=2, pool_size=2, max_overflow=0),
        )

    return create


class PostgresSourceApiService(SourceApiService):
    """Compose lifecycle, catalog, mapping and sync policies without fake data.

    Dataset and status resolution are mandatory injected adapters. Missing or
    unavailable ports raise safe errors; the implementation never fabricates a
    successful discovery, mapping, sync, or result.
    """

    def __init__(
        self,
        *,
        configurations: SourceConfigurationRepository,
        lifecycle: SourceLifecycle,
        connector_factory: SourceConnectorFactory,
        catalog_recorder: CatalogRecorder,
        mappings: MappingService,
        sync: IncrementalSync,
        dataset_resolver: ApprovedDatasetResolver,
        sync_status_reader: SyncStatusReader,
    ) -> None:
        self._configurations = configurations
        self._lifecycle = lifecycle
        self._connector_factory = connector_factory
        self._catalog_recorder = catalog_recorder
        self._mappings = mappings
        self._sync = sync
        self._dataset_resolver = dataset_resolver
        self._sync_status_reader = sync_status_reader

    async def register_source(
        self, *, scope: TenantScope, source_id: str, display_name: str,
        engine: str, secret_ref: str, read_only: bool,
    ) -> RegisteredSourceResponse:
        if engine != "postgresql" or read_only is not True:
            raise ValueError("unsupported source registration")
        identity = SourceIdentity(
            source_id=source_id,
            engine=engine,
            secret_ref=secret_ref,
            read_only=True,
        )
        configuration = await self._lifecycle.create(
            scope=scope, identity=identity, display_name=display_name
        )
        return RegisteredSourceResponse(
            source_id=configuration.identity.source_id,
            display_name=configuration.display_name,
            engine="postgresql",
            revision=configuration.revision,
            read_only=True,
        )

    async def discover(
        self, *, scope: TenantScope, source_id: str,
        request: CatalogRequest, page_token: str | None,
    ) -> CatalogPage:
        configuration = await self._owned_source(scope=scope, source_id=source_id)
        connector = self._connector_factory(
            scope=scope, source_id=source_id,
            source_revision=configuration.revision,
        )
        page = await CatalogDiscovery(connector).page(
            configuration.identity,
            scope=scope,
            source_revision=configuration.revision,
            request=request,
            page_token=page_token,
            limits=ConnectorLimits(),
        )
        await self._catalog_recorder.record_page(scope=scope, page=page)
        return page

    async def decide_mapping(
        self, *, scope: TenantScope, mapping_id: str,
        expected_revision: int, expected_token: str, approve: bool,
    ) -> MappingDecisionResponse:
        if approve is not True:
            raise ValueError("only explicit approval is supported by this route")
        decision = await self._mappings.decide(
            scope=scope,
            mapping_id=mapping_id,
            expected_revision=expected_revision,
            expected_decision_token=expected_token,
            action=MappingAction.APPROVE,
            request_id=str(uuid4()),
        )
        return MappingDecisionResponse(
            mapping_id=decision.mapping_id,
            revision=decision.revision,
            state=decision.resulting_state.value,
            expected_token=decision.expected_token,
        )

    async def create_mapping(
        self, *, scope: TenantScope, source_id: str, source_revision: int,
        object_id: str, field_id: str, schema_fingerprint: str,
        target_id: str, request_id: str,
    ) -> MappingDecisionResponse:
        revision = await self._mappings.create_manual_draft(
            scope=scope,
            source_id=source_id,
            source_revision=source_revision,
            object_id=object_id,
            field_id=field_id,
            schema_fingerprint=schema_fingerprint,
            target_id=target_id,
            request_id=request_id,
        )
        snapshot = MappingSnapshot(revision=revision, state=MappingState.DRAFT)
        return MappingDecisionResponse(
            mapping_id=revision.mapping_id,
            revision=revision.revision,
            state=MappingState.DRAFT.value,
            expected_token=snapshot.decision_token,
        )

    async def sync_dataset(
        self, *, scope: TenantScope, source_id: str, dataset_id: str,
    ) -> SyncOutcome:
        dataset = await self._dataset_resolver(
            scope=scope, source_id=source_id, dataset_id=dataset_id
        )
        if dataset.source_id != source_id or dataset.dataset_id != dataset_id:
            raise PermissionError("dataset access denied")
        return await self._sync.run(
            scope=scope,
            dataset=dataset,
            control=AnalyticsOperationControl(
                limits=AnalyticsOperationLimits(
                    deadline_seconds=10,
                    max_rows=10_000,
                    max_bytes=10 * 1024 * 1024,
                    max_page_size=1_000,
                    max_fields=128,
                    max_filters=32,
                ),
                cancellation=_NeverCancelled(),
            ),
        )

    async def sync_status(self, *, scope: TenantScope, sync_id: str) -> SyncOutcome:
        return await self._sync_status_reader(scope=scope, sync_id=sync_id)

    async def _owned_source(self, *, scope: TenantScope, source_id: str):
        configuration = await self._configurations.get(
            tenant_id=scope.tenant_id, source_id=source_id
        )
        if configuration is None:
            raise LookupError("source not found")
        if configuration.tenant_id != scope.tenant_id:
            raise LookupError("source not found")
        return configuration
