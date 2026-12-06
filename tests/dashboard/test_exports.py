"""Synthetic P06-T05 export authorization/bounds cases; authored, NOT_RUN."""

import asyncio
import csv
import io
import json
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

import pytest
from pydantic import ValidationError

from dashboard_api.analytics.contracts import (
    AnalyticsCell,
    AnalyticsQueryStatus,
    AnalyticsValueState,
    QueryIssue,
)
from dashboard_api.analytics.semantic_result import SemanticProvenance
from dashboard_api.dashboard.exports import (
    DashboardExportConflict,
    DashboardExportDenied,
    DashboardExportFormat,
    DashboardExportGrant,
    DashboardExportRequest,
    DashboardExportService,
    DashboardExportUnavailable,
)
from dashboard_api.dashboard.layout import (
    DashboardLayout,
    DashboardPlacement,
    DashboardRecord,
    DashboardTile,
)
from dashboard_api.dashboard.service import DashboardAction, DashboardService
from dashboard_api.dashboard.visualization import (
    DashboardBoundVisualization,
    DashboardVisualizationRequest,
    TableColumn,
    TableRow,
    TableWidgetView,
)
from dashboard_api.security.tenant_authorization import TenantScope

SCOPE = TenantScope(tenant_id=UUID(int=875), subject="synthetic-exporter")
AS_OF = datetime(2026, 12, 6, 11, tzinfo=timezone.utc)


def _run(awaitable):
    return asyncio.run(awaitable)


def lineage(**overrides: object) -> SemanticProvenance:
    values: dict[str, object] = {
        "model_id": "model.synthetic",
        "model_revision": 3,
        "dataset_id": "dataset.synthetic",
        "dataset_revision": 7,
        "source_id": "source.synthetic",
        "source_revision": 5,
        "field_id": "dashboard_value",
        "lineage_ids": ("lineage.orders", "lineage.measure"),
        "observed_at": AS_OF,
        "freshness_checked_at": AS_OF,
    }
    values.update(overrides)
    return SemanticProvenance(**values)


def table_view(*, secret: str = "do-not-export", rows: tuple[TableRow, ...] | None = None) -> TableWidgetView:
    return TableWidgetView(
        widget_id="tile.orders",
        kpi_id="kpi.orders",
        kpi_version=4,
        label_key="kpi.orders",
        dataset_id="dataset.synthetic",
        source_id="source.synthetic",
        dataset_revision=7,
        source_revision=5,
        status=AnalyticsQueryStatus.PARTIAL,
        issues=(QueryIssue.INCOMPLETE_SOURCE,),
        as_of=AS_OF,
        next_cursor="opaque.cursor.synthetic",
        columns=(
            TableColumn(field_id="dashboard_value", label_key="measure.orders"),
            TableColumn(field_id="field.secret", label_key="internal.secret"),
        ),
        rows=rows
        if rows is not None
        else (
            TableRow(
                row_id="row.synthetic",
                cells=(
                    AnalyticsCell(state=AnalyticsValueState.VALUE, value=0),
                    AnalyticsCell(
                        state=AnalyticsValueState.VALUE,
                        value=secret,
                    ),
                ),
            ),
            TableRow(
                row_id="row.missing",
                cells=(
                    AnalyticsCell(state=AnalyticsValueState.MISSING),
                    AnalyticsCell(state=AnalyticsValueState.NULL),
                ),
            ),
        ),
    )


def dashboard_record(*, kpi_version: int = 4) -> DashboardRecord:
    return DashboardRecord(
        revision=9,
        layout=DashboardLayout(
            dashboard_id="dashboard.synthetic",
            title_key="dashboard.orders",
            tiles=(
                DashboardTile(
                    tile_id="tile.orders",
                    kpi_id="kpi.orders",
                    kpi_version=kpi_version,
                    visualization_key="table",
                    placement=DashboardPlacement(column=0, row=0, column_span=12, row_span=4),
                ),
            ),
        ),
    )


class AllowedDashboardPolicy:
    async def is_allowed(self, *, scope, resource_type, resource_id, action):
        return (
            scope == SCOPE
            and resource_type == "dashboard"
            and resource_id == "dashboard.synthetic"
            and action is DashboardAction.READ
        )


class DashboardOperations:
    def __init__(self, record: DashboardRecord | None = None):
        self.record = record or dashboard_record()

    async def read_dashboard(self, *, scope, dashboard_id):
        assert scope == SCOPE
        assert dashboard_id == self.record.layout.dashboard_id
        return self.record

    async def create_dashboard(self, **kwargs):
        raise AssertionError("export cannot create a dashboard")

    async def update_dashboard(self, **kwargs):
        raise AssertionError("export cannot modify a dashboard")


class ExportPolicy:
    def __init__(self, grant: DashboardExportGrant | None = None):
        self.grant = grant or DashboardExportGrant(
            dashboard_id="dashboard.synthetic",
            allowed_field_ids=("dashboard_value",),
            allowed_metadata=frozenset(
                {
                    "dashboard_revision",
                    "kpi_id",
                    "kpi_version",
                    "model_id",
                    "model_revision",
                    "dataset_revision",
                    "source_revision",
                    "as_of",
                    "lineage_ids",
                    "result_status",
                    "has_more",
                }
            ),
        )

    async def authorize_export(self, *, scope, dashboard_id):
        assert scope == SCOPE
        assert dashboard_id == "dashboard.synthetic"
        return self.grant


def exporter(*, export_policy=None, record=None, view=None, view_lineage=None) -> DashboardExportService:
    dashboard_service = DashboardService(
        authorization=AllowedDashboardPolicy(),
        operations=DashboardOperations(record),
    )
    selected_record = record or dashboard_record()
    selected_view = view or table_view()
    selected_lineage = view_lineage or lineage()

    class TrustedVisualization:
        async def render(self, *, scope, dashboard_id, request, cancellation, expected_dashboard_revision=None):
            assert isinstance(request, DashboardVisualizationRequest)
            return DashboardBoundVisualization(
                scope=scope, dashboard_id=dashboard_id,
                dashboard_revision=selected_record.revision,
                widget_id=selected_view.widget_id, kpi_id=selected_view.kpi_id,
                kpi_version=selected_view.kpi_version,
                semantic_model_id=selected_lineage.model_id,
                semantic_model_revision=selected_lineage.model_revision,
                view=selected_view,
                provenance_by_field=(("dashboard_value", selected_lineage),),
            )

    return DashboardExportService(
        dashboards=dashboard_service,
        policy=export_policy or ExportPolicy(),
        visualizations=TrustedVisualization(),
    )


def export_request() -> DashboardExportRequest:
    return DashboardExportRequest(widget_id="tile.orders")


def test_export_grant_rejects_sensitive_metadata_and_duplicate_field_allowlists():
    with pytest.raises(ValidationError):
        DashboardExportGrant(
            dashboard_id="dashboard.synthetic",
            allowed_field_ids=("dashboard_value",),
            allowed_metadata=frozenset({"tenant_id"}),
        )
    with pytest.raises(ValidationError):
        DashboardExportGrant(
            dashboard_id="dashboard.synthetic",
            allowed_field_ids=("field.measure", "field.measure"),
        )


def test_json_export_filters_fields_and_preserves_state_revision_and_lineage():
    artifact = _run(exporter(view=table_view(secret="private synthetic value")).export_table(
        scope=SCOPE,
        dashboard_id="dashboard.synthetic",
        request=export_request(),
        format=DashboardExportFormat.JSON,
        expected_dashboard_revision=9,
    ))

    body = json.loads(artifact.content)
    assert body["metadata"]["dashboard_revision"] == 9
    assert body["metadata"]["kpi_version"] == 4
    assert body["metadata"]["model_revision"] == 3
    assert body["metadata"]["source_revision"] == 5
    assert body["metadata"]["lineage_ids"] == ["lineage.orders", "lineage.measure"]
    assert body["metadata"]["has_more"] is True
    assert [column["field_id"] for column in body["columns"]] == ["dashboard_value"]
    assert "private synthetic value" not in artifact.content.decode()
    assert body["rows"][0]["values"][0]["value"] == {"$scalar": "integer", "value": 0}
    assert body["rows"][1]["values"][0]["state"] == "missing"


def test_stale_dashboard_revision_stops_before_visualization_and_export():
    with pytest.raises(DashboardExportConflict):
        _run(exporter().export_table(
            scope=SCOPE,
            dashboard_id="dashboard.synthetic",
            request=export_request(),
            format=DashboardExportFormat.JSON,
            expected_dashboard_revision=8,
        ))


def test_csv_export_neutralizes_formula_strings_and_preserves_negative_numbers():
    rows = (
        TableRow(
            row_id="row.formula",
            cells=(
                AnalyticsCell(state=AnalyticsValueState.VALUE, value="  =1+1"),
                AnalyticsCell(state=AnalyticsValueState.VALUE, value="not-exported"),
            ),
        ),
        TableRow(
            row_id="row.negative",
            cells=(
                AnalyticsCell(state=AnalyticsValueState.VALUE, value=Decimal("-12.5")),
                AnalyticsCell(state=AnalyticsValueState.VALUE, value="not-exported"),
            ),
        ),
    )
    artifact = _run(exporter(view=table_view(rows=rows)).export_table(
        scope=SCOPE,
        dashboard_id="dashboard.synthetic",
        request=export_request(),
        format=DashboardExportFormat.CSV,
    ))
    records = list(csv.reader(io.StringIO(artifact.content.decode("utf-8"))))
    exported_values = [row[2] for row in records if row[0] == "value"]
    assert "'  =1+1" in exported_values
    assert "-12.5" in exported_values
    assert [row[3] for row in records if row[0] == "value"] == ["text", "decimal"]
    assert "not-exported" not in artifact.content.decode("utf-8")


def test_export_denies_missing_policy_and_kpi_revision_mismatch():
    no_policy = DashboardExportService(
        dashboards=DashboardService(
            authorization=AllowedDashboardPolicy(),
            operations=DashboardOperations(),
        ),
        policy=None,
        visualizations=object(),
    )
    with pytest.raises(DashboardExportDenied):
        _run(no_policy.export_table(
            scope=SCOPE,
            dashboard_id="dashboard.synthetic",
            request=export_request(),
            format=DashboardExportFormat.JSON,
        ))

    with pytest.raises(DashboardExportDenied):
        _run(exporter().export_table(
            scope=TenantScope(tenant_id=UUID(int=876), subject="synthetic-outsider"),
            dashboard_id="dashboard.synthetic",
            request=export_request(),
            format=DashboardExportFormat.JSON,
        ))

    with pytest.raises(DashboardExportDenied):
        _run(exporter(record=dashboard_record(kpi_version=5)).export_table(
            scope=SCOPE,
            dashboard_id="dashboard.synthetic",
            request=export_request(),
            format=DashboardExportFormat.JSON,
        ))

    with pytest.raises(DashboardExportDenied):
        _run(exporter(export_policy=ExportPolicy(DashboardExportGrant(
            dashboard_id="dashboard.synthetic", allowed_field_ids=("field.secret",)
        ))).export_table(
            scope=SCOPE,
            dashboard_id="dashboard.synthetic",
            request=export_request(),
            format=DashboardExportFormat.JSON,
        ))


def test_export_rejects_cross_revision_lineage_and_policy_row_or_byte_overflow():
    service = exporter(view_lineage=lineage(source_revision=6))
    with pytest.raises(DashboardExportUnavailable):
        _run(service.export_table(
            scope=SCOPE,
            dashboard_id="dashboard.synthetic",
            request=export_request(),
            format=DashboardExportFormat.JSON,
        ))

    small_grant = DashboardExportGrant(
        dashboard_id="dashboard.synthetic",
        allowed_field_ids=("dashboard_value",),
        allowed_metadata=frozenset(),
        max_rows=1,
        max_bytes=1,
    )
    bounded = exporter(export_policy=ExportPolicy(small_grant))
    with pytest.raises(DashboardExportUnavailable):
        _run(bounded.export_table(
            scope=SCOPE,
            dashboard_id="dashboard.synthetic",
            request=export_request(),
            format=DashboardExportFormat.JSON,
        ))

    one_row = table_view(rows=table_view().rows[:1])
    with pytest.raises(DashboardExportUnavailable):
        _run(exporter(export_policy=ExportPolicy(small_grant), view=one_row).export_table(
            scope=SCOPE,
            dashboard_id="dashboard.synthetic",
            request=export_request(),
            format=DashboardExportFormat.JSON,
        ))
