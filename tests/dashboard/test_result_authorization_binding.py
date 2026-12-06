"""Synthetic authorization binding regressions; NOT_RUN by assignment."""

from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from dashboard_api.analytics.contracts import AnalyticsCell, AnalyticsValueState
from dashboard_api.dashboard.exports import (
    CSV_COLUMNS,
    DashboardExportRequest,
    _cell_value,
    _scalar_kind,
)
from dashboard_api.dashboard.visualization import DashboardVisualizationRequest


def test_visualization_request_cannot_supply_identity_or_result_claims():
    with pytest.raises(ValidationError):
        DashboardVisualizationRequest.model_validate(
            {
                "widget_id": "tile-a",
                "kpi_id": "kpi-from-caller",
                "kpi_version": 999,
                "result": {"state": "value", "value": 1},
                "provenance": {"tenant_id": "other-tenant"},
            }
        )


def test_export_request_cannot_supply_table_rows_or_lineage():
    with pytest.raises(ValidationError):
        DashboardExportRequest.model_validate(
            {
                "widget_id": "tile-a",
                "table": {"rows": [{"cells": ["forged"]}]},
                "lineage": {"model_id": "caller-model", "field_id": "caller-field"},
            }
        )


def test_chart_selection_uses_field_selector_not_page_identity():
    request = DashboardVisualizationRequest(
        widget_id="tile-a", chart_category_field_id="region-code"
    )
    assert request.chart_category_field_id == "region-code"
    assert not hasattr(request, "page")


@pytest.mark.parametrize(
    ("value", "expected_kind"),
    [
        (Decimal("12.50"), "decimal"),
        ("12.50", "text"),
        (date(2026, 12, 6), "date"),
        (datetime(2026, 12, 6, tzinfo=timezone.utc), "datetime"),
        (True, "boolean"),
        (12, "integer"),
        (12.5, "float"),
    ],
)
def test_csv_value_kind_disambiguates_scalar_values(value, expected_kind):
    assert "value_kind" in CSV_COLUMNS
    assert _scalar_kind(value) == expected_kind


def test_json_export_cells_remain_nested_and_scalar_typed():
    decimal_cell = AnalyticsCell(
        state=AnalyticsValueState.VALUE, value=Decimal("12.50")
    )
    text_cell = AnalyticsCell(state=AnalyticsValueState.VALUE, value="12.50")
    decimal_encoded = _cell_value(decimal_cell)
    text_encoded = _cell_value(text_cell)
    assert decimal_encoded["state"] == text_encoded["state"] == "value"
    assert decimal_encoded["value"] == {"$scalar": "decimal", "value": "12.50"}
    assert text_encoded["value"] == {"$scalar": "text", "value": "12.50"}
