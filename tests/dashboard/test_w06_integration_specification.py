"""Synthetic W06 UI/API boundary specifications; authored, NOT_RUN."""

import asyncio
import json
from datetime import datetime, timezone
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from dashboard_api.analytics.contracts import (
    AggregateOperation,
    AccessAction,
    AccessGrant,
    AnalyticsQuery,
    AnalyticsCell,
    AnalyticsDataset,
    AnalyticsFieldValue,
    AnalyticsQueryPage,
    AnalyticsQueryStatus,
    AnalyticsValueState,
    OrderDirection,
    FilterOperator,
    QueryIssue,
    StoredAnalyticsRow,
    SortField,
)
from dashboard_api.analytics.kpi import (
    KpiCompatibilityPolicy,
    KpiDefinition,
    KpiFilter,
    KpiOwner,
    KpiOwnerKind,
    KpiUnit,
    KpiUnitKind,
)
from dashboard_api.analytics.kpi_compatibility import validate_kpi_compatibility
from dashboard_api.analytics.semantic import (
    SemanticDimension,
    SemanticEntity,
    SemanticMeasure,
    SemanticModel,
    SemanticScalarType,
    SemanticTypeDefinition,
)
from dashboard_api.analytics.semantic_api import SemanticApiService
from dashboard_api.analytics.semantic_result import (
    SemanticFreshness,
    SemanticProvenance,
    SemanticResult,
    SemanticValueState,
)
from dashboard_api.config import Settings
from dashboard_api.dashboard.exports import (
    DashboardExportDenied,
    DashboardExportFormat,
    DashboardExportGrant,
    DashboardExportService,
)
from dashboard_api.dashboard.interactions import (
    DashboardQueryDispatchResult,
    DashboardInteractionDenied,
    DashboardInteractionLimitExceeded,
    DashboardInteractionLimits,
    DashboardInteractionRequest,
    DashboardInteractionService,
)
from dashboard_api.dashboard.layout import (
    DashboardLayout,
    DashboardPlacement,
    DashboardRecord,
    DashboardTile,
)
from dashboard_api.dashboard.service import DashboardAction, DashboardService
from dashboard_api.dashboard.visualization import (
    DashboardVisualizationRequest,
    ChartStyle,
    ChartWidgetView,
    DashboardVisualizationService,
    TableWidgetView,
    VisualizationRegistry,
)
from dashboard_api.dashboard.exports import DashboardExportRequest
from dashboard_api.main import create_app
from dashboard_api.security.tenant_authorization import TenantScope

SCOPE = TenantScope(tenant_id=UUID(int=906), subject="synthetic-w06-user")
OTHER_SCOPE = TenantScope(tenant_id=UUID(int=907), subject="synthetic-other-user")
NOW = datetime(2026, 12, 6, 12, tzinfo=timezone.utc)


def run(awaitable):
    return asyncio.run(awaitable)


class NeverCancelled:
    def is_set(self):
        return False


def layout() -> DashboardLayout:
    return DashboardLayout(
        dashboard_id="dashboard.sales",
        title_key="dashboard.sales",
        grid_columns=12,
        tiles=(
            DashboardTile(
                tile_id="tile.orders",
                kpi_id="kpi.orders",
                kpi_version=3,
                visualization_key="table",
                filter_dimension_id="dimension.region",
                drilldown_dimension_ids=("dimension.region",),
                placement=DashboardPlacement(
                    column=0, row=0, column_span=12, row_span=4
                ),
            ),
            DashboardTile(
                tile_id="tile.total",
                kpi_id="kpi.total",
                kpi_version=1,
                visualization_key="kpi",
                placement=DashboardPlacement(
                    column=0, row=4, column_span=6, row_span=3
                ),
            ),
            DashboardTile(
                tile_id="tile.trend",
                kpi_id="kpi.orders",
                kpi_version=3,
                visualization_key="chart",
                chart_category_dimension_id="dimension.region",
                filter_dimension_id="dimension.region",
                drilldown_dimension_ids=("dimension.region",),
                placement=DashboardPlacement(
                    column=6, row=4, column_span=6, row_span=3
                ),
            ),
        ),
    )


def record() -> DashboardRecord:
    return DashboardRecord(revision=5, layout=layout())


def kpi_definition() -> KpiDefinition:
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
        filters=(),
        compatibility_policy=KpiCompatibilityPolicy.BREAKING,
    )


def total_kpi_definition() -> KpiDefinition:
    return KpiDefinition(
        kpi_id="kpi.total",
        version=1,
        semantic_model_id="model.sales",
        semantic_model_revision=7,
        label_key="kpi.total",
        owner=KpiOwner(kind=KpiOwnerKind.SYSTEM, owner_id="system.dashboard"),
        measure_id="measure.orders",
        aggregation=AggregateOperation.SUM,
        unit=KpiUnit(kind=KpiUnitKind.COUNT),
        filters=(),
        compatibility_policy=KpiCompatibilityPolicy.INITIAL,
    )


def semantic_model(revision: int = 7) -> SemanticModel:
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
                ),
                measures=(
                    SemanticMeasure(
                        measure_id="measure.orders",
                        label_key="measure.orders",
                        field_id="field.order_count",
                        operation=AggregateOperation.SUM,
                        result_type=SemanticTypeDefinition(
                            kind=SemanticScalarType.INTEGER
                        ),
                    ),
                ),
            ),
        ),
    )


def result_page() -> AnalyticsQueryPage:
    rows = (
        StoredAnalyticsRow(
            row_id="row.zero",
            fields=(
                AnalyticsFieldValue(
                    field_id="field.region",
                    cell=AnalyticsCell(
                        state=AnalyticsValueState.VALUE, value="=HYPERLINK"
                    ),
                ),
                AnalyticsFieldValue(
                    field_id="dashboard_value",
                    cell=AnalyticsCell(state=AnalyticsValueState.VALUE, value=0),
                ),
            ),
        ),
        StoredAnalyticsRow(
            row_id="row.missing",
            fields=(
                AnalyticsFieldValue(
                    field_id="field.region",
                    cell=AnalyticsCell(
                        state=AnalyticsValueState.VALUE, value="synthetic-west"
                    ),
                ),
                AnalyticsFieldValue(
                    field_id="dashboard_value",
                    cell=AnalyticsCell(state=AnalyticsValueState.MISSING),
                ),
            ),
        ),
    )
    page = AnalyticsQueryPage(
        dataset=AnalyticsDataset(
            dataset_id="dataset.synthetic",
            source_id="source.synthetic",
            source_revision=4,
            dataset_revision=11,
        ),
        columns=("field.region", "dashboard_value"),
        rows=rows,
        status=AnalyticsQueryStatus.PARTIAL,
        issues=(QueryIssue.INCOMPLETE_SOURCE,),
        next_cursor="opaque.cursor.synthetic",
        encoded_bytes=0,
        as_of=NOW,
    )
    return page.model_copy(update={"encoded_bytes": page.canonical_payload_bytes()})


def semantic_provenance(field_id="dashboard_value") -> SemanticProvenance:
    return SemanticProvenance(
        model_id="model.sales",
        model_revision=7,
        dataset_id="dataset.synthetic",
        dataset_revision=11,
        source_id="source.synthetic",
        source_revision=4,
        field_id=field_id,
        lineage_ids=("lineage.orders", "lineage.order_count"),
        observed_at=NOW,
        freshness_checked_at=NOW,
    )


class DashboardAuthorization:
    def __init__(self, allowed=True):
        self.allowed = allowed
        self.calls = []

    async def is_allowed(self, *, scope, resource_type, resource_id, action):
        self.calls.append((scope, resource_type, resource_id, action))
        return (
            self.allowed
            and scope == SCOPE
            and resource_type == "dashboard"
            and resource_id == "dashboard.sales"
            and action is DashboardAction.READ
        )


class DashboardOperations:
    def __init__(self, dashboard_record=None):
        self.dashboard_record = dashboard_record

    async def read_dashboard(self, *, scope, dashboard_id):
        assert scope == SCOPE
        assert dashboard_id == "dashboard.sales"
        return self.dashboard_record or record()

    async def create_dashboard(self, **kwargs):
        raise AssertionError("W06 read flows must not create dashboards")

    async def update_dashboard(self, **kwargs):
        raise AssertionError("W06 read flows must not modify dashboards")


class SemanticAuthorization:
    def __init__(self, allowed=True, execute_allowed=True):
        self.allowed = allowed
        self.execute_allowed = execute_allowed
        self.calls = []

    async def is_allowed(self, **kwargs):
        self.calls.append(kwargs)
        return (self.allowed and kwargs["scope"] == SCOPE
                and (kwargs["action"].value != "execute" or self.execute_allowed))


class SemanticOperations:
    def __init__(self, *, model_revision=7, broken_model_read=False, kpi_result=None):
        self.model_revision = model_revision
        self.broken_model_read = broken_model_read
        self.kpi_result = kpi_result
        self.calls = []

    async def read_kpi(self, *, scope, kpi_id, version):
        self.calls.append(("kpi", scope, kpi_id, version))
        if kpi_id == "kpi.total":
            return total_kpi_definition()
        return kpi_definition()

    async def read_model(self, *, scope, model_id):
        self.calls.append(("model", scope, model_id))
        if self.broken_model_read:
            raise RuntimeError("secret synthetic provider diagnostic")
        return semantic_model(self.model_revision)

    async def define_model(self, **kwargs):
        raise AssertionError("W06 read flows must not define semantic models")

    async def define_kpi(self, **kwargs):
        raise AssertionError("W06 read flows must not define KPIs")

    async def execute_kpi(self, *, scope, kpi_id, version):
        self.calls.append(("execute_kpi", scope, kpi_id, version))
        assert scope == SCOPE
        assert kpi_id == "kpi.total" and version == 1
        assert self.kpi_result is not None
        return self.kpi_result


class Dispatcher:
    def __init__(self, *, page=None):
        self.page = page or result_page()
        self.calls = []
        self.receipts = []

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
        receipt = DashboardQueryDispatchResult(
            query=query, page=self.page,
            provenance=tuple(semantic_provenance(field_id) for field_id in self.page.columns),
        )
        self.receipts.append(receipt)
        return receipt


class QueryAuthorization:
    async def authorize_interaction(self, *, scope, plan, cancellation):
        assert scope == SCOPE
        return AccessGrant(
            scope=scope,
            dataset=AnalyticsDataset(
                dataset_id="dataset.synthetic",
                source_id="source.synthetic",
                source_revision=4,
                dataset_revision=11,
            ),
            actions=frozenset({AccessAction.QUERY}),
            grant_id="synthetic.query.grant",
            authorization_revision=1,
        )


class ExportPolicy:
    def __init__(self, *, allowed_field_ids=("dashboard_value",)):
        self.allowed_field_ids = allowed_field_ids

    async def authorize_export(self, *, scope, dashboard_id):
        assert scope == SCOPE
        assert dashboard_id == "dashboard.sales"
        return DashboardExportGrant(
            dashboard_id=dashboard_id,
            allowed_field_ids=self.allowed_field_ids,
            allowed_metadata=frozenset(
                {
                    "dashboard_revision",
                    "kpi_id",
                    "kpi_version",
                    "model_id",
                    "model_revision",
                    "dataset_revision",
                    "source_revision",
                    "lineage_ids",
                    "result_status",
                }
            ),
        )


def build_services(
    *,
    dashboard_allowed=True,
    semantic_allowed=True,
    execute_allowed=True,
    model_revision=7,
    dispatcher=None,
    interaction_limits=None,
    kpi_result=None,
    dashboard_record=None,
    export_allowed_field_ids=("dashboard_value",),
):
    dashboard_authorization = DashboardAuthorization(dashboard_allowed)
    dashboard_service = DashboardService(
        authorization=dashboard_authorization,
        operations=DashboardOperations(dashboard_record),
    )
    semantic_operations = SemanticOperations(
        model_revision=model_revision, kpi_result=kpi_result
    )
    semantic_service = SemanticApiService(
        authorization=SemanticAuthorization(semantic_allowed, execute_allowed),
        operations=semantic_operations,
        compatibility_validator=validate_kpi_compatibility,
    )
    query_dispatcher = dispatcher or Dispatcher()
    interaction_service = DashboardInteractionService(
        dashboards=dashboard_service,
        semantics=semantic_service,
        dispatcher=query_dispatcher,
        query_authorization=QueryAuthorization(),
        limits=interaction_limits or DashboardInteractionLimits(),
    )
    visualization_service = DashboardVisualizationService(
        dashboards=dashboard_service,
        registry=VisualizationRegistry.with_builtins(),
        semantics=semantic_service,
        interactions=interaction_service,
    )
    export_service = DashboardExportService(
        dashboards=dashboard_service,
        policy=ExportPolicy(allowed_field_ids=export_allowed_field_ids),
        visualizations=visualization_service,
    )
    return (
        dashboard_authorization,
        semantic_operations,
        query_dispatcher,
        interaction_service,
        visualization_service,
        export_service,
    )


def interaction_request(**overrides) -> DashboardInteractionRequest:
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
                value="synthetic-west",
            ),
        ),
        "drilldown": ("dimension.region",),
        "page_size": 10,
        "cursor": None,
    }
    return DashboardInteractionRequest(**(values | overrides))


def test_interaction_render_export_preserves_revision_scope_states_and_allowlists():
    _, _, dispatcher, interactions, visualizations, exports = build_services()
    result = run(
        interactions.execute(
            scope=SCOPE,
            dashboard_id="dashboard.sales",
            request=interaction_request(),
            cancellation=NeverCancelled(),
        )
    )
    assert result.widget_id == "tile.orders"
    assert result.kpi_id == "kpi.orders" and result.kpi_version == 3
    assert result.semantic_model_id == "model.sales"
    assert result.semantic_model_revision == 7
    assert result.page.status is AnalyticsQueryStatus.PARTIAL
    assert dispatcher.receipts[0].query.dataset == result.page.dataset
    assert result.provenance == dispatcher.receipts[0].provenance
    assert result.page == dispatcher.receipts[0].page
    assert result.page.rows[0].fields[1].field_id == "dashboard_value"
    assert result.page.rows[0].fields[1].cell.value == 0
    assert result.page.rows[1].fields[1].cell.state is AnalyticsValueState.MISSING
    assert dispatcher.calls[0][0] == SCOPE
    assert AccessAction.QUERY in dispatcher.calls[0][2].actions
    plan = dispatcher.calls[0][1]
    assert plan.dashboard_revision == 5
    assert plan.kpi_version == 3 and plan.semantic_model_revision == 7
    assert plan.filters[0].field_id == "field.region"
    assert plan.group_by == ("field.region",)

    table = run(
        visualizations.render(
            scope=SCOPE,
            dashboard_id="dashboard.sales",
            request=DashboardVisualizationRequest(
                widget_id="tile.orders",
                filters=interaction_request().filters,
                drilldown=("dimension.region",),
                page_size=10,
                cursor=None,
            ),
            cancellation=NeverCancelled(),
        )
    )
    table = table.view
    assert isinstance(table, TableWidgetView)
    assert table.widget_id == "tile.orders"
    assert table.kpi_id == "kpi.orders" and table.kpi_version == 3
    assert tuple(column.field_id for column in table.columns) == ("field.region", "dashboard_value")

    chart = run(
        visualizations.render(
            scope=SCOPE,
            dashboard_id="dashboard.sales",
            request=DashboardVisualizationRequest(
                widget_id="tile.trend",
                filters=interaction_request().filters,
                drilldown=("dimension.region",),
                page_size=10,
                cursor=None,
                chart_style=ChartStyle.BAR,
            ),
            cancellation=NeverCancelled(),
        )
    )
    chart = chart.view
    assert isinstance(chart, ChartWidgetView)
    assert chart.widget_id == "tile.trend"
    assert chart.dataset_revision == 11 and chart.source_revision == 4
    assert chart.points[0].value.value == 0
    assert chart.points[1].value.state is AnalyticsValueState.MISSING

    artifact = run(
        exports.export_table(
            scope=SCOPE,
            dashboard_id="dashboard.sales",
            request=DashboardExportRequest(
                widget_id="tile.orders",
                filters=interaction_request().filters,
                drilldown=("dimension.region",),
                page_size=10,
                cursor=None,
            ),
            format=DashboardExportFormat.JSON,
        )
    )
    exported = json.loads(artifact.content)
    assert [column["field_id"] for column in exported["columns"]] == [
        "dashboard_value"
    ]
    assert "=HYPERLINK" not in artifact.content.decode()
    assert exported["metadata"]["dashboard_revision"] == 5
    assert exported["metadata"]["kpi_version"] == 3
    assert exported["metadata"]["source_revision"] == 4
    assert exported["metadata"]["lineage_ids"] == [
        "lineage.orders",
        "lineage.order_count",
    ]
    assert exported["rows"][0]["values"][0]["value"] == {
        "$scalar": "integer",
        "value": 0,
    }
    assert exported["rows"][1]["values"][0]["state"] == "missing"


@pytest.mark.parametrize(
    "state,freshness,scalar,invalid_code",
    [
        (SemanticValueState.VALUE, SemanticFreshness.CURRENT, 0, None),
        (SemanticValueState.MISSING, SemanticFreshness.UNKNOWN, None, None),
        (SemanticValueState.INVALID, SemanticFreshness.UNKNOWN, None, "invalid.synthetic"),
        (SemanticValueState.VALUE, SemanticFreshness.STALE, 12, None),
        (SemanticValueState.UNAVAILABLE, SemanticFreshness.UNAVAILABLE, None, None),
    ],
)
def test_kpi_visualization_keeps_zero_missing_invalid_stale_and_unavailable(
    state, freshness, scalar, invalid_code
):
    result = SemanticResult(
        kpi_id="kpi.total",
        kpi_version=1,
        state=state,
        value=scalar,
        freshness=freshness,
        invalid_code=invalid_code,
        provenance=semantic_provenance(field_id="field.order_count"),
    )
    _, _, _, _, visualizations, _ = build_services(kpi_result=result)
    view = run(
        visualizations.render(
            scope=SCOPE,
            dashboard_id="dashboard.sales",
            request=DashboardVisualizationRequest(
                widget_id="tile.total",
                filters=(),
                drilldown=(),
                page_size=10,
                cursor=None,
            ),
            cancellation=NeverCancelled(),
        )
    )
    assert view.view.widget_id == "tile.total"
    assert view.view.result.state is state
    assert view.view.result.value == scalar
    assert view.view.result.freshness is freshness
    assert view.view.result.provenance.lineage_ids == result.provenance.lineage_ids


def test_tenant_and_revision_denials_and_lowered_page_bounds_prevent_dispatch():
    _, _, dispatcher, interactions, _, _ = build_services(dashboard_allowed=False)
    with pytest.raises(DashboardInteractionDenied) as denied:
        run(
            interactions.execute(
                scope=OTHER_SCOPE,
                dashboard_id="dashboard.sales",
                request=interaction_request(),
                cancellation=NeverCancelled(),
            )
        )
    assert "synthetic" not in str(denied.value)
    assert dispatcher.calls == []

    _, _, denied_dispatcher, denied_interactions, _, _ = build_services(
        semantic_allowed=False
    )
    with pytest.raises(DashboardInteractionDenied):
        run(
            denied_interactions.execute(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=interaction_request(),
                cancellation=NeverCancelled(),
            )
        )
    assert denied_dispatcher.calls == []

    _, _, stale_dispatcher, stale_interactions, _, _ = build_services(
        model_revision=8
    )
    with pytest.raises(DashboardInteractionDenied):
        run(
            stale_interactions.execute(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=interaction_request(),
                cancellation=NeverCancelled(),
            )
        )
    assert stale_dispatcher.calls == []

    _, _, bounded_dispatcher, bounded, _, _ = build_services(
        interaction_limits=DashboardInteractionLimits(max_page_size=1)
    )
    with pytest.raises(DashboardInteractionLimitExceeded):
        run(
            bounded.execute(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=interaction_request(page_size=2),
                cancellation=NeverCancelled(),
            )
        )
    assert bounded_dispatcher.calls == []

    _, _, _, _, export_visualizations, exports = build_services(
        export_allowed_field_ids=()
    )
    with pytest.raises(DashboardExportDenied):
        run(
            exports.export_table(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=DashboardExportRequest(
                    widget_id="tile.orders",
                    filters=interaction_request().filters,
                    drilldown=("dimension.region",),
                    page_size=10,
                    cursor=None,
                ),
                format=DashboardExportFormat.JSON,
            )
        )


def test_semantic_http_denial_and_provider_error_use_stable_safe_envelopes():
    def client(*, allowed, broken=False):
        authorization = SemanticAuthorization(allowed)
        operations = SemanticOperations(broken_model_read=broken)
        application = create_app(Settings(environment="test"))
        application.state.semantic_api_service = SemanticApiService(
            authorization=authorization,
            operations=operations,
        )

        @application.middleware("http")
        async def trusted_synthetic_scope(request, call_next):
            request.state.tenant_scope = SCOPE
            return await call_next(request)

        return TestClient(application)

    denied = client(allowed=False).get("/api/v1/semantic/models/model.sales")
    assert denied.status_code == 404
    assert denied.json()["error"]["code"] == "RESOURCE_NOT_FOUND"
    assert denied.json()["error"]["params"] == {}
    assert "model.sales" not in denied.text

    unavailable = client(allowed=True, broken=True).get(
        "/api/v1/semantic/models/model.sales"
    )
    assert unavailable.status_code == 503
    assert unavailable.json()["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert unavailable.json()["error"]["message_key"] == "errors.service.unavailable"
    assert unavailable.json()["error"]["request_id"] == unavailable.headers["x-request-id"]
    assert "secret synthetic provider diagnostic" not in unavailable.text


def test_semantic_read_without_execute_grant_never_dispatches_interaction():
    _, _, dispatcher, interactions, _, _ = build_services(execute_allowed=False)
    with pytest.raises(DashboardInteractionDenied):
        run(interactions.execute(
            scope=SCOPE, dashboard_id="dashboard.sales",
            request=interaction_request(), cancellation=NeverCancelled(),
        ))
    assert dispatcher.calls == []


def test_aggregate_only_table_has_measure_label_and_trusted_provenance():
    base_page = result_page()
    first = base_page.rows[0]
    row = first.model_copy(update={"fields": (first.fields[1],)})
    page = base_page.model_copy(update={
        "columns": ("dashboard_value",), "rows": (row,), "next_cursor": None,
        "encoded_bytes": 0,
    })
    page = page.model_copy(update={"encoded_bytes": page.canonical_payload_bytes()})
    _, _, _, _, visualizations, _ = build_services(dispatcher=Dispatcher(page=page))
    bound = run(visualizations.render(
        scope=SCOPE, dashboard_id="dashboard.sales",
        request=DashboardVisualizationRequest(widget_id="tile.orders"),
        cancellation=NeverCancelled(),
    ))
    assert isinstance(bound.view, TableWidgetView)
    assert tuple(column.field_id for column in bound.view.columns) == ("dashboard_value",)
    assert bound.provenance_for_field("dashboard_value") == semantic_provenance()
