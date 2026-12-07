"""Lossless scalar and chart-projection specifications; authored, NOT_RUN."""

import asyncio
import json
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest
from pydantic import ValidationError

from dashboard_api.analytics.contracts import (
    AnalyticsCell,
    AnalyticsDataset,
    AnalyticsQueryPage,
    AnalyticsQueryStatus,
    AnalyticsValueState,
    FieldComparison,
    FilterOperator,
    StoredAnalyticsRow,
    AnalyticsFieldValue,
)
from dashboard_api.analytics.semantic_result import (
    SemanticFreshness,
    SemanticProvenance,
    SemanticResult,
    SemanticValueState,
)
from dashboard_api.dashboard.exports import (
    DashboardExportFormat,
    DashboardExportGrant,
    DashboardExportRequest,
    DashboardExportService,
)
from dashboard_api.dashboard.layout import (
    DashboardLayout,
    DashboardPlacement,
    DashboardRecord,
    DashboardTile,
)
from dashboard_api.dashboard.service import DashboardAction, DashboardService
from dashboard_api.dashboard.visualization import (
    ChartPoint,
    ChartStyle,
    ChartWidgetView,
    DashboardBoundVisualization,
    DashboardVisualizationRequest,
    TableColumn,
    TableRow,
    TableWidgetView,
)
from dashboard_api.security.tenant_authorization import TenantScope

SCOPE = TenantScope(tenant_id=UUID(int=920), subject="synthetic-scalar-owner")
AS_OF = datetime(2026, 12, 6, 12, tzinfo=timezone.utc)
EXACT_DECIMAL = Decimal("12345678901234567890.000000000000000001")


def provenance() -> SemanticProvenance:
    return SemanticProvenance(
        model_id="model.synthetic",
        model_revision=7,
        dataset_id="dataset.synthetic",
        dataset_revision=11,
        source_id="source.synthetic",
        source_revision=4,
        field_id="field.amount",
        lineage_ids=("lineage.amount",),
        observed_at=AS_OF,
        freshness_checked_at=AS_OF,
    )


def semantic_result(value: object) -> SemanticResult:
    return SemanticResult(
        kpi_id="kpi.amount",
        kpi_version=3,
        state=SemanticValueState.VALUE,
        value=value,
        freshness=SemanticFreshness.CURRENT,
        provenance=provenance(),
    )


def page_with_scalar(value: object) -> AnalyticsQueryPage:
    cell = AnalyticsCell(state=AnalyticsValueState.VALUE, value=value)
    row = StoredAnalyticsRow(
        row_id="row.synthetic",
        fields=(AnalyticsFieldValue(field_id="field.amount", cell=cell),),
    )
    page = AnalyticsQueryPage(
        dataset=AnalyticsDataset(
            dataset_id="dataset.synthetic",
            source_id="source.synthetic",
            source_revision=4,
            dataset_revision=11,
        ),
        columns=("field.amount",),
        rows=(row,),
        status=AnalyticsQueryStatus.COMPLETE,
        encoded_bytes=0,
        as_of=AS_OF,
    )
    return page.model_copy(update={"encoded_bytes": page.canonical_payload_bytes()})


@pytest.mark.parametrize(
    "value",
    [
        False,
        0,
        -0.0,
        EXACT_DECIMAL,
        "12345678901234567890.000000000000000001",
        date(2026, 12, 6),
        datetime(2026, 12, 6, 12, 30, 45, 123456, tzinfo=timezone.utc),
    ],
)
def test_semantic_result_and_cell_json_round_trip_preserves_scalar_type_and_value(value):
    result = semantic_result(value)
    restored_result = SemanticResult.model_validate_json(result.model_dump_json())
    assert type(restored_result.value) is type(value)
    assert restored_result.value == value
    if type(value) is Decimal:
        assert restored_result.value.as_tuple() == value.as_tuple()

    cell = AnalyticsCell(state=AnalyticsValueState.VALUE, value=value)
    restored_cell = AnalyticsCell.model_validate_json(cell.model_dump_json())
    assert type(restored_cell.value) is type(value)
    assert restored_cell.value == value


def test_decimal_wire_is_tagged_exact_and_text_that_looks_numeric_stays_text():
    encoded = AnalyticsCell(
        state=AnalyticsValueState.VALUE,
        value=EXACT_DECIMAL,
    ).model_dump_json()
    wire = json.loads(encoded)
    assert wire["value"] == {
        "$scalar": "decimal",
        "value": "12345678901234567890.000000000000000001",
    }

    numeric_text = AnalyticsCell(
        state=AnalyticsValueState.VALUE,
        value="12345678901234567890.000000000000000001",
    )
    restored_text = AnalyticsCell.model_validate_json(numeric_text.model_dump_json())
    assert type(restored_text.value) is str
    assert restored_text.value == numeric_text.value

    typed_decimal = AnalyticsCell.model_validate_json(
        '{"state":"value","value":{"$scalar":"decimal",'
        '"value":"12345678901234567890.000000000000000001"}}'
    )
    assert type(typed_decimal.value) is Decimal
    assert typed_decimal.value.as_tuple() == EXACT_DECIMAL.as_tuple()


@pytest.mark.parametrize(
    "state,freshness,value,invalid_code",
    [
        (SemanticValueState.VALUE, SemanticFreshness.CURRENT, 0, None),
        (SemanticValueState.MISSING, SemanticFreshness.UNKNOWN, None, None),
        (SemanticValueState.NULL, SemanticFreshness.UNKNOWN, None, None),
        (SemanticValueState.INVALID, SemanticFreshness.UNKNOWN, None, "invalid.synthetic"),
        (SemanticValueState.VALUE, SemanticFreshness.STALE, EXACT_DECIMAL, None),
        (SemanticValueState.UNAVAILABLE, SemanticFreshness.UNAVAILABLE, None, None),
    ],
)
def test_semantic_state_and_freshness_survive_lossless_json_revalidation(
    state, freshness, value, invalid_code
):
    result = SemanticResult(
        kpi_id="kpi.amount",
        kpi_version=3,
        state=state,
        value=value,
        freshness=freshness,
        invalid_code=invalid_code,
        provenance=provenance(),
    )
    restored = SemanticResult.model_validate_json(result.model_dump_json())
    assert restored.state is state
    assert restored.freshness is freshness
    assert restored.invalid_code == invalid_code
    if value is None:
        assert restored.value is None
    else:
        assert type(restored.value) is type(value)
    if isinstance(value, Decimal):
        assert restored.value.as_tuple() == value.as_tuple()


@pytest.mark.parametrize(
    "wire_value",
    [
        {"$scalar": "decimal", "value": 1.25},
        {"$scalar": "integer", "value": True},
        {"$scalar": "float", "value": 1},
        {"$scalar": "date", "value": "2026-12-06T00:00:00"},
        {"$scalar": "unknown", "value": "1"},
        {"$scalar": "decimal", "value": "NaN"},
    ],
)
def test_malformed_or_ambiguous_typed_scalar_wire_is_rejected(wire_value):
    payload = json.dumps({"state": "value", "value": wire_value})
    with pytest.raises(ValidationError):
        AnalyticsCell.model_validate_json(payload)


def test_query_page_and_field_comparison_revalidation_keep_decimal_lexemes():
    page = page_with_scalar(EXACT_DECIMAL)
    encoded_page = page.model_dump_json()
    restored_page = AnalyticsQueryPage.model_validate_json(encoded_page)
    restored_decimal = restored_page.rows[0].fields[0].cell.value
    assert type(restored_decimal) is Decimal
    assert restored_decimal.as_tuple() == EXACT_DECIMAL.as_tuple()
    assert restored_page.canonical_payload_bytes() == page.canonical_payload_bytes()

    comparison = FieldComparison(
        field_id="field.amount",
        operator=FilterOperator.GT,
        operand=EXACT_DECIMAL,
    )
    restored_comparison = FieldComparison.model_validate_json(
        comparison.model_dump_json()
    )
    assert type(restored_comparison.operand) is Decimal
    assert restored_comparison.operand.as_tuple() == EXACT_DECIMAL.as_tuple()

    membership = FieldComparison(
        field_id="field.amount",
        operator=FilterOperator.IN,
        operand=(EXACT_DECIMAL, "12345678901234567890.000000000000000001", False, 0),
    )
    restored_membership = FieldComparison.model_validate_json(
        membership.model_dump_json()
    )
    assert type(restored_membership.operand[0]) is Decimal
    assert type(restored_membership.operand[1]) is str
    assert type(restored_membership.operand[2]) is bool
    assert type(restored_membership.operand[3]) is int


def test_chart_and_export_dtos_keep_decimal_values_typed_and_exact():
    cell = AnalyticsCell(state=AnalyticsValueState.VALUE, value=EXACT_DECIMAL)
    chart = ChartWidgetView(
        widget_id="tile.chart",
        kpi_id="kpi.amount",
        kpi_version=3,
        label_key="kpi.amount",
        category_label_key="dimension.category",
        value_label_key="measure.amount",
        category_field_id="field.category",
        category_dimension_id="dimension.category",
        value_field_id="field.amount",
        style=ChartStyle.BAR,
        dataset_id="dataset.synthetic",
        source_id="source.synthetic",
        dataset_revision=11,
        source_revision=4,
        status=AnalyticsQueryStatus.COMPLETE,
        issues=(),
        as_of=AS_OF,
        next_cursor=None,
        points=(
            ChartPoint(
                row_id="row.synthetic",
                category=AnalyticsCell(
                    state=AnalyticsValueState.VALUE,
                    value="12345678901234567890.000000000000000001",
                ),
                value=cell,
            ),
        ),
    )
    restored_chart = ChartWidgetView.model_validate_json(chart.model_dump_json())
    chart_value = restored_chart.points[0].value.value
    assert type(chart_value) is Decimal
    assert chart_value.as_tuple() == EXACT_DECIMAL.as_tuple()
    assert type(restored_chart.points[0].category.value) is str

    table = TableWidgetView(
        widget_id="tile.table",
        kpi_id="kpi.amount",
        kpi_version=3,
        label_key="kpi.amount",
        dataset_id="dataset.synthetic",
        source_id="source.synthetic",
        dataset_revision=11,
        source_revision=4,
        status=AnalyticsQueryStatus.COMPLETE,
        issues=(),
        as_of=AS_OF,
        next_cursor=None,
        columns=(TableColumn(field_id="dashboard_value", label_key="measure.amount"),),
        rows=(TableRow(row_id="row.synthetic", cells=(cell,)),),
    )
    restored_table = TableWidgetView.model_validate_json(table.model_dump_json())
    assert type(restored_table.rows[0].cells[0].value) is Decimal
    assert restored_table.rows[0].cells[0].value.as_tuple() == EXACT_DECIMAL.as_tuple()


class DashboardAuthorization:
    async def is_allowed(self, *, scope, resource_type, resource_id, action):
        return (
            scope == SCOPE
            and resource_type == "dashboard"
            and resource_id == "dashboard.export"
            and action is DashboardAction.READ
        )


class DashboardOperations:
    async def read_dashboard(self, *, scope, dashboard_id):
        assert scope == SCOPE
        assert dashboard_id == "dashboard.export"
        return DashboardRecord(
            revision=2,
            layout=DashboardLayout(
                dashboard_id=dashboard_id,
                title_key="dashboard.export",
                tiles=(
                    DashboardTile(
                        tile_id="tile.export",
                        kpi_id="kpi.amount",
                        kpi_version=3,
                        visualization_key="table",
                        placement=DashboardPlacement(
                            column=0, row=0, column_span=12, row_span=3
                        ),
                    ),
                ),
            ),
        )

    async def create_dashboard(self, **kwargs):
        raise AssertionError("export must not create dashboards")

    async def update_dashboard(self, **kwargs):
        raise AssertionError("export must not modify dashboards")


class ExportPolicy:
    async def authorize_export(self, *, scope, dashboard_id):
        assert scope == SCOPE
        return DashboardExportGrant(
            dashboard_id=dashboard_id,
            allowed_field_ids=("dashboard_value",),
            allowed_metadata=frozenset({"kpi_id", "kpi_version", "lineage_ids"}),
        )


def test_json_export_boundary_emits_tagged_decimal_without_float_coercion():
    table = TableWidgetView(
        widget_id="tile.export",
        kpi_id="kpi.amount",
        kpi_version=3,
        label_key="kpi.amount",
        dataset_id="dataset.synthetic",
        source_id="source.synthetic",
        dataset_revision=11,
        source_revision=4,
        status=AnalyticsQueryStatus.COMPLETE,
        issues=(),
        as_of=AS_OF,
        next_cursor=None,
        # The export boundary joins this policy field to provenance's trusted
        # dashboard_value binding; keep the synthetic column on that same ID.
        columns=(TableColumn(field_id="dashboard_value", label_key="measure.amount"),),
        rows=(
            TableRow(
                row_id="row.synthetic",
                cells=(AnalyticsCell(state=AnalyticsValueState.VALUE, value=EXACT_DECIMAL),),
            ),
        ),
    )
    lineage = provenance().model_copy(update={"field_id": "dashboard_value"})

    class TrustedVisualization:
        async def render(self, *, scope, dashboard_id, request, cancellation,
                         expected_dashboard_revision=None):
            assert scope == SCOPE
            assert dashboard_id == "dashboard.export"
            assert isinstance(request, DashboardVisualizationRequest)
            assert request.widget_id == "tile.export"
            assert expected_dashboard_revision == 2
            return DashboardBoundVisualization(
                scope=scope,
                dashboard_id=dashboard_id,
                dashboard_revision=expected_dashboard_revision,
                widget_id=table.widget_id,
                kpi_id=table.kpi_id,
                kpi_version=table.kpi_version,
                semantic_model_id=lineage.model_id,
                semantic_model_revision=lineage.model_revision,
                view=table,
                provenance_by_field=(("dashboard_value", lineage),),
            )

    service = DashboardExportService(
        dashboards=DashboardService(
            authorization=DashboardAuthorization(),
            operations=DashboardOperations(),
        ),
        policy=ExportPolicy(),
        visualizations=TrustedVisualization(),
    )
    artifact = asyncio.run(
        service.export_table(
            scope=SCOPE,
            dashboard_id="dashboard.export",
            request=DashboardExportRequest(widget_id="tile.export"),
            format=DashboardExportFormat.JSON,
            expected_dashboard_revision=2,
        )
    )
    payload = json.loads(artifact.content)
    assert payload["rows"][0]["values"][0]["value"] == {
        "$scalar": "decimal",
        "value": "12345678901234567890.000000000000000001",
    }
