"""Synthetic renderer registry/state/security cases for P06-T02-L01; NOT_RUN."""

import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest
from pydantic import BaseModel, ValidationError

from dashboard_api.analytics.contracts import (
    AnalyticsCell,
    AnalyticsDataset,
    AnalyticsFieldValue,
    AnalyticsQueryPage,
    AnalyticsQueryStatus,
    AnalyticsValueState,
    QueryIssue,
    StoredAnalyticsRow,
)
from dashboard_api.analytics.contracts import AggregateOperation
from dashboard_api.analytics.kpi import (
    KpiCompatibilityPolicy, KpiDefinition, KpiOwner, KpiOwnerKind, KpiUnit, KpiUnitKind,
)
from dashboard_api.analytics.semantic import (
    SemanticEntity, SemanticMeasure, SemanticModel, SemanticScalarType, SemanticTypeDefinition,
)
from dashboard_api.analytics.semantic_result import (
    SemanticFreshness,
    SemanticProvenance,
    SemanticResult,
    SemanticValueState,
)
from dashboard_api.dashboard.layout import (
    DashboardLayout,
    DashboardPlacement,
    DashboardRecord,
    DashboardTile,
)
from dashboard_api.dashboard.service import (
    DashboardAction,
    DashboardDenied,
    DashboardService,
)
from dashboard_api.dashboard.visualization import (
    ChartRenderRequest,
    ChartStyle,
    ChartWidgetView,
    DashboardVisualizationService,
    DashboardVisualizationRequest,
    FieldLabel,
    KpiRenderRequest,
    KpiRenderer,
    KpiWidgetView,
    RenderLimits,
    TableRenderRequest,
    TableWidgetView,
    VisualizationCancelled,
    VisualizationLimitExceeded,
    VisualizationRegistry,
    VisualizationUnavailable,
)
from dashboard_api.security.tenant_authorization import TenantScope


SCOPE = TenantScope(tenant_id=UUID(int=941), subject="synthetic-visual-author")
OBSERVED = datetime(2026, 12, 6, 10, tzinfo=timezone.utc)
CHECKED = datetime(2026, 12, 6, 11, tzinfo=timezone.utc)


class NeverCancelled:
    def is_set(self) -> bool:
        return False


class Cancelled:
    def is_set(self) -> bool:
        return True


def provenance() -> SemanticProvenance:
    return SemanticProvenance(
        model_id="model.synthetic",
        model_revision=3,
        dataset_id="dataset.synthetic",
        dataset_revision=7,
        source_id="source.synthetic",
        source_revision=5,
        field_id="field.synthetic",
        lineage_ids=("lineage.synthetic",),
        observed_at=OBSERVED,
        freshness_checked_at=CHECKED,
    )


def semantic_result(
    state: SemanticValueState = SemanticValueState.VALUE,
    *, stale: bool = False,
) -> SemanticResult:
    if stale:
        freshness, value, invalid_code = SemanticFreshness.STALE, 0, None
    elif state is SemanticValueState.VALUE:
        freshness, value, invalid_code = SemanticFreshness.CURRENT, 0, None
    elif state is SemanticValueState.UNAVAILABLE:
        freshness, value, invalid_code = SemanticFreshness.UNAVAILABLE, None, None
    elif state is SemanticValueState.INVALID:
        freshness, value, invalid_code = SemanticFreshness.UNKNOWN, None, "invalid.source_value"
    else:
        freshness, value, invalid_code = SemanticFreshness.UNKNOWN, None, None
    return SemanticResult(
        kpi_id="kpi.synthetic",
        kpi_version=4,
        state=state,
        value=value,
        freshness=freshness,
        invalid_code=invalid_code,
        provenance=provenance(),
    )


def query_page() -> AnalyticsQueryPage:
    rows = []
    measure_cells = (
        AnalyticsCell(state=AnalyticsValueState.VALUE, value=0),
        AnalyticsCell(state=AnalyticsValueState.MISSING),
        AnalyticsCell(state=AnalyticsValueState.NULL),
        AnalyticsCell(
            state=AnalyticsValueState.STALE,
            value=Decimal("4.25"),
            observed_at=OBSERVED,
        ),
        AnalyticsCell(
            state=AnalyticsValueState.UNAVAILABLE,
            issue=QueryIssue.SOURCE_UNAVAILABLE,
        ),
        AnalyticsCell(
            state=AnalyticsValueState.UNSUPPORTED,
            issue=QueryIssue.UNSUPPORTED_CAPABILITY,
        ),
    )
    for index, cell in enumerate(measure_cells):
        rows.append(
            StoredAnalyticsRow(
                row_id=f"row.{index}",
                fields=(
                    AnalyticsFieldValue(
                        field_id="field.category",
                        cell=AnalyticsCell(
                            state=AnalyticsValueState.VALUE,
                            value=f"category-{index}",
                        ),
                    ),
                    AnalyticsFieldValue(field_id="field.measure", cell=cell),
                ),
            )
        )
    page = AnalyticsQueryPage(
        dataset=AnalyticsDataset(
            dataset_id="dataset.synthetic",
            source_id="source.synthetic",
            source_revision=5,
            dataset_revision=7,
        ),
        columns=("field.category", "field.measure"),
        rows=tuple(rows),
        status=AnalyticsQueryStatus.PARTIAL,
        issues=(QueryIssue.INCOMPLETE_SOURCE,),
        next_cursor="cursor.synthetic.2",
        encoded_bytes=0,
        as_of=CHECKED,
    )
    return page.model_copy(update={"encoded_bytes": page.canonical_payload_bytes()})


def render_registry() -> VisualizationRegistry:
    return VisualizationRegistry.with_builtins()


def trusted_semantic_services():
    definition = KpiDefinition(
        kpi_id="kpi.synthetic", version=4, semantic_model_id="model.synthetic",
        semantic_model_revision=3, label_key="kpi.synthetic",
        owner=KpiOwner(kind=KpiOwnerKind.SYSTEM, owner_id="system.synthetic"),
        measure_id="measure.synthetic", aggregation=AggregateOperation.SUM,
        unit=KpiUnit(kind=KpiUnitKind.COUNT), filters=(),
        compatibility_policy=KpiCompatibilityPolicy.BREAKING,
    )
    model = SemanticModel(
        model_id="model.synthetic", revision=3, label_key="model.synthetic",
        entities=(SemanticEntity(
            entity_id="entity.synthetic", label_key="entity.synthetic",
            measures=(SemanticMeasure(
                measure_id="measure.synthetic", label_key="measure.synthetic",
                field_id="field.synthetic", operation=AggregateOperation.SUM,
                result_type=SemanticTypeDefinition(kind=SemanticScalarType.INTEGER),
            ),),
        ),),
    )

    class Semantics:
        async def read_kpi(self, **kwargs):
            return definition

        async def read_model(self, **kwargs):
            return model

        async def execute_kpi(self, **kwargs):
            return semantic_result()

    class Interactions:
        async def execute(self, **kwargs):
            raise AssertionError("KPI rendering must not dispatch an interaction")

    return Semantics(), Interactions()


def test_default_registry_dispatches_kpi_and_preserves_zero_and_provenance():
    result = semantic_result()
    request = KpiRenderRequest(
        widget_id="tile.revenue",
        kpi_id="kpi.synthetic",
        kpi_version=4,
        label_key="kpi.synthetic",
        result=result,
    )

    rendered = render_registry().render(
        visualization_key="kpi", request=request, cancellation=NeverCancelled()
    )

    assert isinstance(rendered, KpiWidgetView)
    assert rendered.widget_id == "tile.revenue"
    assert rendered.kpi_id == "kpi.synthetic"
    assert rendered.kpi_version == 4
    assert rendered.result.value == 0
    assert rendered.result.provenance == result.provenance


@pytest.mark.parametrize(
    "state,stale",
    [
        (SemanticValueState.MISSING, False),
        (SemanticValueState.NULL, False),
        (SemanticValueState.INVALID, False),
        (SemanticValueState.VALUE, True),
        (SemanticValueState.UNAVAILABLE, False),
    ],
)
def test_kpi_renderer_preserves_non_value_and_stale_semantic_states(state, stale):
    result = semantic_result(state, stale=stale)
    rendered = render_registry().render(
        visualization_key="kpi",
        request=KpiRenderRequest(
            widget_id="tile.revenue",
            kpi_id="kpi.synthetic",
            kpi_version=4,
            label_key="kpi.synthetic",
            result=result,
        ),
        cancellation=NeverCancelled(),
    )

    assert isinstance(rendered, KpiWidgetView)
    assert rendered.result.state is state
    assert rendered.result.value == (0 if stale else None)
    assert rendered.result.freshness is result.freshness
    assert rendered.result.provenance == result.provenance


def test_kpi_request_rejects_a_result_from_another_immutable_revision():
    with pytest.raises(ValidationError):
        KpiRenderRequest(
            widget_id="tile.revenue",
            kpi_id="kpi.synthetic",
            kpi_version=5,
            label_key="kpi.synthetic",
            result=semantic_result(),
        )


def test_user_visible_labels_are_stable_message_keys_not_backend_copy():
    with pytest.raises(ValidationError):
        KpiRenderRequest(
            widget_id="tile.revenue",
            kpi_id="kpi.synthetic",
            kpi_version=4,
            label_key="Revenue for this month",
            result=semantic_result(),
        )


def test_chart_renderer_preserves_partial_status_provenance_and_tagged_cells():
    page = query_page()
    request = ChartRenderRequest(
        widget_id="tile.chart",
        kpi_id="kpi.synthetic",
        kpi_version=4,
        label_key="chart.synthetic",
        category_field_id="field.category",
        category_dimension_id="dimension.category",
        category_label_key="dimension.category",
        value_field_id="field.measure",
        value_label_key="measure.amount",
        style=ChartStyle.BAR,
        page=page,
    )

    rendered = render_registry().render(
        visualization_key="chart", request=request, cancellation=NeverCancelled()
    )

    assert isinstance(rendered, ChartWidgetView)
    assert rendered.widget_id == "tile.chart"
    assert (rendered.kpi_id, rendered.kpi_version) == ("kpi.synthetic", 4)
    assert rendered.status is AnalyticsQueryStatus.PARTIAL
    assert rendered.issues == page.issues
    assert rendered.dataset_id == page.dataset.dataset_id
    assert rendered.dataset_revision == page.dataset.dataset_revision
    assert rendered.source_id == page.dataset.source_id
    assert rendered.source_revision == page.dataset.source_revision
    assert rendered.as_of == page.as_of
    assert rendered.next_cursor == page.next_cursor
    assert [point.value.state for point in rendered.points] == [
        cell.state
        for cell in (row.fields[1].cell for row in page.rows)
    ]
    assert rendered.points[0].value.value == 0
    assert rendered.points[1].value.value is None


def test_chart_renderer_rejects_inaccurate_canonical_page_byte_accounting():
    page = query_page().model_copy(update={"encoded_bytes": 1})
    request = ChartRenderRequest(
        widget_id="tile.chart",
        kpi_id="kpi.synthetic",
        kpi_version=4,
        label_key="chart.synthetic",
        category_field_id="field.category",
        category_dimension_id="dimension.category",
        category_label_key="dimension.category",
        value_field_id="field.measure",
        value_label_key="measure.amount",
        style=ChartStyle.BAR,
        page=page,
    )

    with pytest.raises(VisualizationUnavailable):
        render_registry().render(
            visualization_key="chart", request=request, cancellation=NeverCancelled()
        )


def test_table_renderer_preserves_column_order_labels_cells_and_result_state():
    page = query_page()
    request = TableRenderRequest(
        widget_id="tile.table",
        kpi_id="kpi.synthetic",
        kpi_version=4,
        label_key="table.synthetic",
        field_labels=(
            FieldLabel(field_id="field.category", label_key="dimension.category"),
            FieldLabel(field_id="field.measure", label_key="measure.amount"),
        ),
        page=page,
    )

    rendered = render_registry().render(
        visualization_key="table", request=request, cancellation=NeverCancelled()
    )

    assert isinstance(rendered, TableWidgetView)
    assert [column.field_id for column in rendered.columns] == list(page.columns)
    assert [column.label_key for column in rendered.columns] == [
        "dimension.category",
        "measure.amount",
    ]
    assert rendered.status is page.status
    assert rendered.issues == page.issues
    assert rendered.next_cursor == page.next_cursor
    assert [row.cells[1].state for row in rendered.rows] == [
        row.fields[1].cell.state for row in page.rows
    ]
    assert rendered.rows[0].cells[1].value == 0


def test_renderers_reject_over_limit_pages_without_silent_truncation():
    page = query_page()
    request = TableRenderRequest(
        widget_id="tile.table",
        kpi_id="kpi.synthetic",
        kpi_version=4,
        label_key="table.synthetic",
        field_labels=(
            FieldLabel(field_id="field.category", label_key="dimension.category"),
            FieldLabel(field_id="field.measure", label_key="measure.amount"),
        ),
        page=page,
        limits=RenderLimits(max_items=2),
    )

    with pytest.raises(VisualizationLimitExceeded):
        render_registry().render(
            visualization_key="table", request=request, cancellation=NeverCancelled()
        )


def test_registry_rejects_request_bytes_above_the_render_budget():
    request = KpiRenderRequest(
        widget_id="tile.revenue",
        kpi_id="kpi.synthetic",
        kpi_version=4,
        label_key="kpi.synthetic",
        result=semantic_result(),
        limits=RenderLimits(max_bytes=1),
    )

    with pytest.raises(VisualizationLimitExceeded):
        render_registry().render(
            visualization_key="kpi", request=request, cancellation=NeverCancelled()
        )


def test_renderers_honor_cancellation_before_work():
    with pytest.raises(VisualizationCancelled):
        render_registry().render(
            visualization_key="table",
            request=TableRenderRequest(
                widget_id="tile.table",
                kpi_id="kpi.synthetic",
                kpi_version=4,
                label_key="table.synthetic",
                field_labels=(
                    FieldLabel(field_id="field.category", label_key="dimension.category"),
                    FieldLabel(field_id="field.measure", label_key="measure.amount"),
                ),
                page=query_page(),
            ),
            cancellation=Cancelled(),
        )


def test_chart_renderer_honors_cancellation_during_row_iteration():
    class CancelAfterFirstRow:
        def __init__(self):
            self.checks = 0

        def is_set(self):
            self.checks += 1
            return self.checks >= 3

    request = ChartRenderRequest(
        widget_id="tile.chart",
        kpi_id="kpi.synthetic",
        kpi_version=4,
        label_key="chart.synthetic",
        category_field_id="field.category",
        category_dimension_id="dimension.category",
        category_label_key="dimension.category",
        value_field_id="field.measure",
        value_label_key="measure.amount",
        style=ChartStyle.LINE,
        page=query_page(),
    )

    with pytest.raises(VisualizationCancelled):
        render_registry().render(
            visualization_key="chart",
            request=request,
            cancellation=CancelAfterFirstRow(),
        )


def test_unknown_or_duplicate_renderer_keys_fail_closed():
    registry = VisualizationRegistry.with_builtins()
    with pytest.raises(VisualizationUnavailable):
        registry.render(
            visualization_key="plugin.unknown",
            request=KpiRenderRequest(
                widget_id="tile.revenue",
                kpi_id="kpi.synthetic",
                kpi_version=4,
                label_key="kpi.synthetic",
                result=semantic_result(),
            ),
            cancellation=NeverCancelled(),
        )
    with pytest.raises(ValueError):
        VisualizationRegistry((KpiRenderer(), KpiRenderer()))


def test_registry_dispatches_extensions_by_stable_visualization_key():
    class ExtensionView(BaseModel):
        visualization_key: str
        widget_id: str
        kpi_id: str
        kpi_version: int

    class ExtensionRenderer:
        visualization_key = "plugin.sparkline"

        def render(self, request, cancellation):
            assert not cancellation.is_set()
            return ExtensionView(
                visualization_key=request.visualization_key,
                widget_id=request.widget_id,
                kpi_id=request.kpi_id,
                kpi_version=request.kpi_version,
            )

    registry = VisualizationRegistry.with_builtins((ExtensionRenderer(),))
    request = KpiRenderRequest(
        visualization_key="plugin.sparkline",
        widget_id="tile.custom",
        kpi_id="kpi.synthetic",
        kpi_version=4,
        label_key="kpi.synthetic",
        result=semantic_result(),
    )

    rendered = registry.render(
        visualization_key="plugin.sparkline",
        request=request,
        cancellation=NeverCancelled(),
    )

    assert isinstance(rendered, ExtensionView)
    assert rendered.widget_id == "tile.custom"


def test_render_facade_dispatches_only_the_saved_tile_binding():
    record = DashboardRecord(
        revision=2,
        layout=DashboardLayout(
            dashboard_id="dashboard.synthetic",
            title_key="dashboard.synthetic",
            tiles=(
                DashboardTile(
                    tile_id="tile.revenue",
                    kpi_id="kpi.synthetic",
                    kpi_version=4,
                    visualization_key="kpi",
                    placement=DashboardPlacement(
                        column=0, row=0, column_span=12, row_span=2
                    ),
                ),
            ),
        ),
    )

    class AllowReads:
        async def is_allowed(self, *, scope, resource_type, resource_id, action):
            return (
                scope == SCOPE
                and resource_type == "dashboard"
                and resource_id == "dashboard.synthetic"
                and action is DashboardAction.READ
            )

    class OneDashboard:
        async def read_dashboard(self, *, scope, dashboard_id):
            return record

        async def create_dashboard(self, *, scope, layout):
            raise AssertionError("unexpected create")

        async def update_dashboard(self, *, scope, layout, expected_revision):
            raise AssertionError("unexpected update")

    semantics, interactions = trusted_semantic_services()
    service = DashboardVisualizationService(
        dashboards=DashboardService(
            authorization=AllowReads(), operations=OneDashboard()
        ),
        registry=render_registry(),
        semantics=semantics,
        interactions=interactions,
    )
    request = DashboardVisualizationRequest(widget_id="tile.revenue")

    rendered = asyncio.run(
        service.render(
            scope=SCOPE,
            dashboard_id="dashboard.synthetic",
            request=request,
            cancellation=NeverCancelled(),
        )
    )

    assert rendered.widget_id == "tile.revenue"
    assert rendered.dashboard_revision == 2
    assert isinstance(rendered.view, KpiWidgetView)
    assert rendered.view.kpi_version == 4


def test_render_facade_authorizes_dashboard_read_before_renderer_access():
    record = DashboardRecord(
        revision=1,
        layout=DashboardLayout(
            dashboard_id="dashboard.synthetic",
            title_key="dashboard.synthetic",
            tiles=(
                DashboardTile(
                    tile_id="tile.revenue",
                    kpi_id="kpi.synthetic",
                    kpi_version=4,
                    visualization_key="kpi",
                    placement=DashboardPlacement(
                        column=0, row=0, column_span=12, row_span=2
                    ),
                ),
            ),
        ),
    )

    class DenyReads:
        async def is_allowed(self, *, scope, resource_type, resource_id, action):
            return False

    class NeverOperations:
        calls = 0

        async def read_dashboard(self, *, scope, dashboard_id):
            self.calls += 1
            return record

        async def create_dashboard(self, *, scope, layout):
            raise AssertionError("unexpected create")

        async def update_dashboard(self, *, scope, layout, expected_revision):
            raise AssertionError("unexpected update")

    operations = NeverOperations()
    dashboard_service = DashboardService(
        authorization=DenyReads(), operations=operations
    )
    calls = []

    class UnreachableRenderer:
        visualization_key = "kpi"

        def render(self, request, cancellation):
            calls.append(request)
            return KpiWidgetView(
                widget_id="tile.revenue",
                kpi_id="kpi.synthetic",
                kpi_version=4,
                label_key="kpi.synthetic",
                result=semantic_result(),
            )

    semantics, interactions = trusted_semantic_services()
    visualization_service = DashboardVisualizationService(
        dashboards=dashboard_service,
        registry=VisualizationRegistry((UnreachableRenderer(),)),
        semantics=semantics,
        interactions=interactions,
    )
    request = DashboardVisualizationRequest(widget_id="tile.revenue")

    with pytest.raises(DashboardDenied):
        asyncio.run(
            visualization_service.render(
                scope=SCOPE,
                dashboard_id="dashboard.synthetic",
                request=request,
                cancellation=NeverCancelled(),
            )
        )
    assert operations.calls == 0
    assert calls == []
