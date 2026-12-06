"""Synthetic authorization binding regressions; NOT_RUN by assignment."""

import pytest
from pydantic import ValidationError

from dashboard_api.dashboard.exports import DashboardExportRequest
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
