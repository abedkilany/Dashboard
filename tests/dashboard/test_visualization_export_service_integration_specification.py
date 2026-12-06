"""Synthetic visualization/export service integration regressions; NOT_RUN.

These cases compose the real DashboardVisualizationService,
DashboardInteractionService, DashboardExportService and renderer registry from
the shared W06 synthetic service fixture. Only storage, policy, semantic and
query ports are in-memory fakes; no success-only service is mocked.
"""

import pytest

from dashboard_api.dashboard.visualization import (
    ChartWidgetView,
    DashboardVisualizationRequest,
)
from dashboard_api.dashboard.interactions import DashboardInteractionDenied
from dashboard_api.dashboard.layout import DashboardLayout, DashboardRecord, DashboardTile
from dashboard_api.dashboard.service import DashboardDenied
from dashboard_api.dashboard.exports import DashboardExportFormat, DashboardExportRequest
from dashboard_api.analytics.kpi import KpiFilter
from dashboard_api.analytics.contracts import FilterOperator
from dashboard_api.analytics.semantic import SemanticScalarType
from dashboard_api.analytics.semantic_result import SemanticResult, SemanticValueState, SemanticFreshness

from test_w06_integration_specification import (
    NeverCancelled,
    SCOPE,
    build_services,
    interaction_request,
    layout,
    semantic_provenance,
    run,
)


def test_chart_category_comes_from_saved_tile_and_is_resolved_by_actual_services():
    _, _, dispatcher, _, visualizations, _ = build_services()

    bound = run(
        visualizations.render(
            scope=SCOPE,
            dashboard_id="dashboard.sales",
            request=DashboardVisualizationRequest(
                widget_id="tile.trend",
                filters=interaction_request().filters,
                drilldown=(),
                page_size=10,
                cursor=None,
            ),
            cancellation=NeverCancelled(),
            expected_dashboard_revision=5,
        )
    )

    assert isinstance(bound.view, ChartWidgetView)
    assert bound.view.category_dimension_id == "dimension.region"
    assert bound.view.category_field_id == "field.region"
    assert dispatcher.calls[-1][1].group_by == ("field.region",)
    assert dispatcher.calls[-1][1].page_size == 10


def test_chart_without_saved_category_binding_fails_closed_without_disabling_layout_read():
    original = layout()
    tiles = list(original.tiles)
    tiles[2] = DashboardTile.model_validate(
        tiles[2].model_dump(mode="python") | {"chart_category_dimension_id": None}
    )
    saved_layout = DashboardLayout.model_validate(
        original.model_dump(mode="python") | {"tiles": tuple(tiles)}
    )
    saved_record = DashboardRecord(revision=5, layout=saved_layout)
    result = SemanticResult(kpi_id="kpi.total", kpi_version=1,
                            state=SemanticValueState.VALUE, value=0,
                            freshness=SemanticFreshness.CURRENT,
                            provenance=semantic_provenance(field_id="field.order_count"))
    _, _, dispatcher, _, visualizations, _ = build_services(
        dashboard_record=saved_record, kpi_result=result)

    with pytest.raises(DashboardDenied):
        run(
            visualizations.render(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=DashboardVisualizationRequest(
                    widget_id="tile.trend",
                    filters=(),
                    drilldown=(),
                    page_size=10,
                    cursor=None,
                ),
                cancellation=NeverCancelled(),
                expected_dashboard_revision=5,
            )
        )

    assert saved_record.revision == 5
    assert dispatcher.calls == []
    kpi = run(
        visualizations.render(
            scope=SCOPE,
            dashboard_id="dashboard.sales",
            request=DashboardVisualizationRequest(widget_id="tile.total"),
            cancellation=NeverCancelled(),
            expected_dashboard_revision=5,
        )
    )
    assert kpi.widget_id == "tile.total"


def test_export_service_forwards_filter_drilldown_revision_and_page_cursor():
    _, _, dispatcher, _, _, exports = build_services()
    selection = interaction_request()

    artifact = run(
        exports.export_table(
            scope=SCOPE,
            dashboard_id="dashboard.sales",
            request=DashboardExportRequest(
                widget_id="tile.orders",
                filters=selection.filters,
                drilldown=selection.drilldown,
                page_size=7,
                cursor="cursor.export-page.synthetic",
            ),
            format=DashboardExportFormat.JSON,
            expected_dashboard_revision=5,
        )
    )

    plan = dispatcher.calls[-1][1]
    assert plan.dashboard_revision == 5
    assert plan.filters[0].field_id == "field.region"
    assert plan.group_by == ("field.region",)
    assert plan.page_size == 7
    assert plan.cursor == "cursor.export-page.synthetic"
    # The opaque cursor is used for the selected page but is not serialized as
    # export metadata; lineage and exact revisions remain service-derived.
    assert b"cursor.export-page.synthetic" not in artifact.content
    assert b'"model_revision":7' in artifact.content


def test_interaction_service_denies_unbound_filter_before_query_dispatch():
    _, _, dispatcher, _, visualizations, _ = build_services()
    unauthorized_filter = KpiFilter(
        dimension_id="dimension.active",
        value_type=SemanticScalarType.BOOLEAN,
        operator=FilterOperator.EQ,
        value=True,
    )

    with pytest.raises(DashboardInteractionDenied):
        run(
            visualizations.render(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=DashboardVisualizationRequest(
                    widget_id="tile.orders",
                    filters=(unauthorized_filter,),
                    drilldown=("dimension.region",),
                    page_size=10,
                    cursor=None,
                ),
                cancellation=NeverCancelled(),
                expected_dashboard_revision=5,
            )
        )

    assert dispatcher.calls == []


def test_kpi_visualization_rejects_dashboard_filter_instead_of_silently_dropping_it():
    _, _, dispatcher, _, visualizations, _ = build_services()
    selected_filter = interaction_request().filters

    with pytest.raises(DashboardDenied):
        run(
            visualizations.render(
                scope=SCOPE,
                dashboard_id="dashboard.sales",
                request=DashboardVisualizationRequest(
                    widget_id="tile.total",
                    filters=selected_filter,
                    drilldown=(),
                    page_size=10,
                    cursor=None,
                ),
                cancellation=NeverCancelled(),
                expected_dashboard_revision=5,
            )
        )

    assert dispatcher.calls == []


def test_saved_table_filter_projection_supports_initial_load_filter_and_export():
    # Mirrors the initial gateway projection, resolved only from saved allowed
    # bindings. The real interaction service validates the executed query.
    tile = layout().tiles[0]
    dimension = tile.filter_dimension_id
    assert dimension is not None and dimension in tile.drilldown_dimension_ids
    _, _, dispatcher, _, visualizations, exports = build_services()
    selection = (dimension,)
    initial = run(visualizations.render(
        scope=SCOPE, dashboard_id="dashboard.sales",
        request=DashboardVisualizationRequest(widget_id=tile.tile_id, drilldown=selection),
        cancellation=NeverCancelled(), expected_dashboard_revision=5,
    ))
    assert initial.view.columns[0].dimension_id == dimension
    assert dispatcher.calls[-1][1].group_by == ("field.region",)
    filters = interaction_request().filters
    filtered = run(visualizations.render(
        scope=SCOPE, dashboard_id="dashboard.sales",
        request=DashboardVisualizationRequest(widget_id=tile.tile_id, drilldown=selection, filters=filters),
        cancellation=NeverCancelled(), expected_dashboard_revision=5,
    ))
    assert filtered.view.columns[0].dimension_id == dimension
    filtered_plan = dispatcher.calls[-1][1]
    run(exports.export_table(
        scope=SCOPE, dashboard_id="dashboard.sales",
        request=DashboardExportRequest(widget_id=tile.tile_id, drilldown=selection, filters=filters),
        format=DashboardExportFormat.JSON, expected_dashboard_revision=5,
    ))
    assert dispatcher.calls[-1][1] == filtered_plan
    assert filtered_plan.cursor is None
