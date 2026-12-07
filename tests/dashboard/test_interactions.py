"""Synthetic dashboard interaction bounds, binding and authorization cases; NOT_RUN."""

import asyncio
from datetime import datetime, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from dashboard_api.analytics.contracts import (
    AccessAction,
    AccessGrant,
    AggregateOperation,
    AnalyticsCell,
    AnalyticsDataset,
    AnalyticsFieldValue,
    AnalyticsQuery,
    AnalyticsQueryPage,
    AnalyticsQueryStatus,
    AnalyticsValueState,
    FilterOperator,
    OrderDirection,
    QueryIssue,
    SortField,
    StoredAnalyticsRow,
)
from dashboard_api.analytics.kpi import (
    KpiDefinition,
    KpiFilter,
    KpiOwner,
    KpiOwnerKind,
    KpiUnit,
    KpiUnitKind,
    KpiCompatibilityPolicy,
)
from dashboard_api.analytics.semantic import (
    SemanticDimension,
    SemanticEntity,
    SemanticMeasure,
    SemanticModel,
    SemanticScalarType,
    SemanticTypeDefinition,
)
from dashboard_api.analytics.semantic_api import SemanticApiService
from dashboard_api.dashboard.interactions import (
    DashboardInteractionCancelled,
    DashboardInteractionConflict,
    DashboardInteractionDenied,
    DashboardInteractionLimitExceeded,
    DashboardInteractionLimits,
    DashboardInteractionRequest,
    DashboardInteractionService,
    DashboardQueryDispatchResult,
)
from dashboard_api.dashboard.layout import (
    DashboardLayout,
    DashboardPlacement,
    DashboardRecord,
    DashboardTile,
)
from dashboard_api.dashboard.service import DashboardService
from dashboard_api.security.tenant_authorization import TenantScope

SCOPE = TenantScope(tenant_id=UUID(int=808), subject="synthetic-dashboard-user")
NOW = datetime(2026, 12, 6, 12, tzinfo=timezone.utc)


class NeverCancelled:
    def is_set(self):
        return False


class Cancelled:
    def is_set(self):
        return True


def definition() -> KpiDefinition:
    return KpiDefinition(
        kpi_id="kpi.orders",
        version=3,
        semantic_model_id="model.sales",
        semantic_model_revision=7,
        label_key="kpi.orders",
        owner=KpiOwner(kind=KpiOwnerKind.SYSTEM, owner_id="system.dashboard"),
        measure_id="measure.orders",
        aggregation=AggregateOperation.SUM,
        unit=KpiUnit(kind=KpiUnitKind.COUNT),
        filters=(
            KpiFilter(
                dimension_id="dimension.active",
                value_type=SemanticScalarType.BOOLEAN,
                operator=FilterOperator.EQ,
                value=True,
            ),
        ),
        compatibility_policy=KpiCompatibilityPolicy.BREAKING,
    )


def model(revision: int = 7) -> SemanticModel:
    return SemanticModel(
        model_id="model.sales",
        revision=revision,
        label_key="model.sales",
        entities=(
            SemanticEntity(
                entity_id="entity.orders",
                label_key="entity.orders",
                dimensions=(
                    SemanticDimension(
                        dimension_id="dimension.region",
                        label_key="dimension.region",
                        field_id="field.region",
                        data_type=SemanticTypeDefinition(kind=SemanticScalarType.TEXT),
                    ),
                    SemanticDimension(
                        dimension_id="dimension.active",
                        label_key="dimension.active",
                        field_id="field.active",
                        data_type=SemanticTypeDefinition(kind=SemanticScalarType.BOOLEAN),
                    ),
                ),
                measures=(
                    SemanticMeasure(
                        measure_id="measure.orders",
                        label_key="measure.orders",
                        field_id="field.order_count",
                        operation=AggregateOperation.SUM,
                        result_type=SemanticTypeDefinition(kind=SemanticScalarType.INTEGER),
                    ),
                ),
            ),
        ),
    )


def layout() -> DashboardLayout:
    return DashboardLayout(
        dashboard_id="dashboard.sales",
        title_key="dashboard.sales",
        tiles=(
            DashboardTile(
                tile_id="tile.orders",
                kpi_id="kpi.orders",
                kpi_version=3,
                visualization_key="chart",
                chart_category_dimension_id="dimension.region",
                filter_dimension_id="dimension.region",
                drilldown_dimension_ids=("dimension.region",),
                placement=DashboardPlacement(column=0, row=0, column_span=6, row_span=4),
            ),
        ),
    )


def request(**overrides) -> DashboardInteractionRequest:
    values = {
        "widget_id": "tile.orders",
        "kpi_id": "kpi.orders",
        "kpi_version": 3,
        "semantic_model_id": "model.sales",
        "semantic_model_revision": 7,
        "filters": (
            KpiFilter(
                dimension_id="dimension.region",
                value_type=SemanticScalarType.TEXT,
                operator=FilterOperator.EQ,
                value="west",
            ),
        ),
        "drilldown": ("dimension.region",),
        "page_size": 25,
        "cursor": None,
    }
    return DashboardInteractionRequest(**(values | overrides))


def page(*, status=AnalyticsQueryStatus.COMPLETE, issues=(), rows=()):
    value = AnalyticsQueryPage(
        dataset=AnalyticsDataset(
            dataset_id="dataset.synthetic",
            source_id="source.synthetic",
            source_revision=4,
            dataset_revision=11,
        ),
        columns=("field.region", "dashboard_value"),
        status=status,
        issues=issues,
        rows=rows,
        as_of=NOW,
        encoded_bytes=0,
    )
    return value.model_copy(update={"encoded_bytes": value.canonical_payload_bytes()})


class DashboardAuthorization:
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.calls = 0

    async def is_allowed(self, **kwargs):
        self.calls += 1
        return self.allowed


class DashboardOperations:
    async def read_dashboard(self, *, scope, dashboard_id):
        assert scope == SCOPE
        assert dashboard_id == "dashboard.sales"
        return DashboardRecord(revision=9, layout=layout())

    async def create_dashboard(self, **kwargs):
        raise AssertionError("interaction must not write dashboards")

    async def update_dashboard(self, **kwargs):
        raise AssertionError("interaction must not write dashboards")


class SemanticAuthorization:
    async def is_allowed(self, **kwargs):
        return True


class SemanticOperations:
    def __init__(self, *, model_revision=7):
        self.model_revision = model_revision
        self.reads = []

    async def read_kpi(self, *, scope, kpi_id, version):
        self.reads.append(("kpi", scope, kpi_id, version))
        return definition()

    async def read_model(self, *, scope, model_id):
        self.reads.append(("model", scope, model_id))
        return model(self.model_revision)

    async def define_kpi(self, **kwargs):
        raise AssertionError("interaction must not define KPIs")

    async def define_model(self, **kwargs):
        raise AssertionError("interaction must not define semantic models")

    async def execute_kpi(self, **kwargs):
        raise AssertionError("interaction must use bounded query dispatch")


class Dispatcher:
    def __init__(self, result=None):
        self.calls = []
        self.result = result or page()

    async def dispatch(self, *, scope, plan, grant, cancellation):
        self.calls.append((scope, plan, grant, cancellation))
        query = AnalyticsQuery(
            dataset=grant.dataset,
            field_ids=plan.group_by,
            group_by=plan.group_by,
            aggregates=(plan.aggregate,),
            filters=plan.filters,
            order_by=tuple(
                SortField(field_id=field_id, direction=OrderDirection.ASC)
                for field_id in plan.group_by
            ),
            page_size=plan.page_size,
            cursor=plan.cursor,
        )
        return DashboardQueryDispatchResult(query=query, page=self.result)


class InteractionQueryAuthorization:
    async def authorize_interaction(self, *, scope, plan, cancellation):
        return AccessGrant(
            scope=scope,
            dataset=AnalyticsDataset(
                dataset_id="dataset.synthetic",
                source_id="source.synthetic",
                source_revision=4,
                dataset_revision=11,
            ),
            actions=frozenset({AccessAction.QUERY}),
            grant_id="grant.synthetic",
            authorization_revision=2,
        )


def service(*, dashboard_allowed=True, model_revision=7, result=None, limits=None):
    dashboard_authorization = DashboardAuthorization(dashboard_allowed)
    semantic_operations = SemanticOperations(model_revision=model_revision)
    dispatcher = Dispatcher(result)
    dashboard_service = DashboardService(
        authorization=dashboard_authorization,
        operations=DashboardOperations(),
    )
    semantic_service = SemanticApiService(
        authorization=SemanticAuthorization(), operations=semantic_operations
    )
    interaction_service = DashboardInteractionService(
        dashboards=dashboard_service,
        semantics=semantic_service,
        dispatcher=dispatcher,
        query_authorization=InteractionQueryAuthorization(),
        limits=limits or DashboardInteractionLimits(),
    )
    return interaction_service, dashboard_authorization, semantic_operations, dispatcher


def test_interaction_maps_typed_filters_drilldown_and_keeps_revision_page_binding():
    async def scenario():
        result_page = page(
            status=AnalyticsQueryStatus.PARTIAL,
            issues=(QueryIssue.INCOMPLETE_SOURCE,),
        )
        component, _, _, dispatcher = service(result=result_page)

        result = await component.execute(
            scope=SCOPE,
            dashboard_id="dashboard.sales",
            request=request(cursor="opaque.cursor.synthetic"),
            cancellation=NeverCancelled(),
            expected_dashboard_revision=9,
        )

        assert len(dispatcher.calls) == 1
        dispatched_scope, plan, grant, _ = dispatcher.calls[0]
        assert dispatched_scope == SCOPE
        assert grant.dataset.dataset_id == "dataset.synthetic"
        assert plan.dashboard_revision == 9
        assert plan.kpi_id == "kpi.orders" and plan.kpi_version == 3
        assert plan.semantic_model_id == "model.sales" and plan.semantic_model_revision == 7
        assert plan.group_by == ("field.region",)
        assert plan.cursor == "opaque.cursor.synthetic" and plan.page_size == 25
        assert {item.field_id for item in plan.filters} == {"field.active", "field.region"}
        assert result.page.dataset.source_revision == 4
        assert result.page.dataset.dataset_revision == 11
        assert result.page.status is AnalyticsQueryStatus.PARTIAL
        assert result.page.issues == (QueryIssue.INCOMPLETE_SOURCE,)

    asyncio.run(scenario())


def test_stale_dashboard_revision_stops_before_semantics_or_query_dispatch():
    async def scenario():
        component, dashboard_auth, semantic_ops, dispatcher = service()

        with pytest.raises(DashboardInteractionConflict):
            await component.execute(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=request(),
                cancellation=NeverCancelled(),
                expected_dashboard_revision=8,
            )

        assert dashboard_auth.calls == 1
        assert semantic_ops.reads == []
        assert dispatcher.calls == []

    asyncio.run(scenario())


def test_denied_dashboard_read_stops_before_semantics_or_dispatch():
    async def scenario():
        component, dashboard_auth, semantic_ops, dispatcher = service(dashboard_allowed=False)

        with pytest.raises(DashboardInteractionDenied):
            await component.execute(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=request(),
                cancellation=NeverCancelled(),
            )

        assert dashboard_auth.calls == 1
        assert semantic_ops.reads == []
        assert dispatcher.calls == []

    asyncio.run(scenario())


def test_changed_semantic_revision_stops_before_dispatch():
    async def scenario():
        component, _, _, dispatcher = service(model_revision=8)

        with pytest.raises(DashboardInteractionDenied):
            await component.execute(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=request(),
                cancellation=NeverCancelled(),
            )

        assert dispatcher.calls == []

    asyncio.run(scenario())


def test_unknown_filter_or_drill_dimension_fails_closed_before_dispatch():
    async def scenario():
        component, _, _, dispatcher = service()
        unknown_filter = KpiFilter(
            dimension_id="dimension.unknown",
            value_type=SemanticScalarType.TEXT,
            operator=FilterOperator.EQ,
            value="synthetic",
        )
        for invalid_request in (
            request(filters=(unknown_filter,)),
            request(drilldown=("dimension.unknown",)),
        ):
            with pytest.raises(DashboardInteractionDenied):
                await component.execute(
                    scope=SCOPE,
                    dashboard_id="dashboard.sales",
                    request=invalid_request,
                    cancellation=NeverCancelled(),
                )

        assert dispatcher.calls == []

    asyncio.run(scenario())


def test_request_rejects_sqlish_identifiers_excessive_depth_values_and_page_size():
    with pytest.raises(ValidationError):
        request(drilldown=("region; select * from orders",))
    with pytest.raises(ValidationError):
        request(drilldown=tuple(f"dimension.{index}" for index in range(6)))
    with pytest.raises(ValidationError):
        request(page_size=1_001)
    with pytest.raises(ValidationError):
        request(
            filters=(
                KpiFilter(
                    dimension_id="dimension.region",
                    value_type=SemanticScalarType.TEXT,
                    operator=FilterOperator.IN,
                    value=tuple(f"region-{index}" for index in range(51)),
                ),
            )
        )


def test_server_limits_and_cancellation_stop_dispatch_and_oversized_result_is_not_truncated():
    async def scenario():
        component, _, _, dispatcher = service(
            limits=DashboardInteractionLimits(max_page_size=10, max_result_bytes=1)
        )
        with pytest.raises(DashboardInteractionLimitExceeded):
            await component.execute(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=request(page_size=11),
                cancellation=NeverCancelled(),
            )
        assert dispatcher.calls == []

        cancelled_component, _, _, cancelled_dispatcher = service()
        with pytest.raises(DashboardInteractionCancelled):
            await cancelled_component.execute(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=request(),
                cancellation=Cancelled(),
            )
        assert cancelled_dispatcher.calls == []

        bounded_component, _, _, result_dispatcher = service(
            result=page(status=AnalyticsQueryStatus.UNAVAILABLE, issues=(QueryIssue.SOURCE_UNAVAILABLE,)),
            limits=DashboardInteractionLimits(max_result_bytes=1),
        )
        with pytest.raises(DashboardInteractionLimitExceeded):
            await bounded_component.execute(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=request(),
                cancellation=NeverCancelled(),
            )
        assert len(result_dispatcher.calls) == 1
        assert result_dispatcher.calls[0][1].page_size == 25

        row = StoredAnalyticsRow(
            row_id="row.synthetic",
            fields=(
                AnalyticsFieldValue(
                    field_id="field.region",
                    cell=AnalyticsCell(state=AnalyticsValueState.VALUE, value="synthetic-west"),
                ),
                AnalyticsFieldValue(
                    field_id="dashboard_value",
                    cell=AnalyticsCell(state=AnalyticsValueState.VALUE, value=1),
                ),
            ),
        )
        row_component, _, _, _ = service(
            result=page(rows=(row, row.model_copy(update={"row_id": "row.synthetic.2"})))
        )
        with pytest.raises(DashboardInteractionLimitExceeded):
            await row_component.execute(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=request(page_size=1),
                cancellation=NeverCancelled(),
            )

    asyncio.run(scenario())
