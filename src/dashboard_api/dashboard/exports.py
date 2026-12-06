"""Bounded, tenant-authorized exports of rendered dashboard table pages.

The exporter obtains its table and provenance through the trusted visualization
facade, asks current server-side policy for an export grant, and emits an
explicit allowlist of values and metadata. It does not follow pagination
cursors.
"""

from __future__ import annotations

import csv
import io
import json
import re
from collections.abc import Iterable
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field, model_validator

from dashboard_api.analytics.kpi import KpiFilter
from dashboard_api.analytics.semantic_result import SemanticProvenance
from dashboard_api.dashboard.layout import DashboardRecord
from dashboard_api.dashboard.service import (
    DashboardDenied,
    DashboardNotFound,
    DashboardService,
)
from dashboard_api.dashboard.visualization import (
    DashboardVisualizationRequest, DashboardVisualizationService, TableWidgetView,
)
from dashboard_api.security.tenant_authorization import TenantScope

_OPAQUE_ID = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"
MAX_EXPORT_ROWS = 1_000
MAX_EXPORT_BYTES = 10 * 1024 * 1024
MAX_EXPORT_LINEAGE_IDS = 256
CSV_COLUMNS = ("record_type", "field_or_key", "value", "value_kind", "state", "observed_at")
EXPORTABLE_METADATA = frozenset(
    {
        "dashboard_revision",
        "kpi_id",
        "kpi_version",
        "model_id",
        "model_revision",
        "dataset_id",
        "dataset_revision",
        "source_id",
        "source_revision",
        "as_of",
        "lineage_ids",
        "result_status",
        "has_more",
    }
)


class _Contract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class DashboardExportFormat(StrEnum):
    CSV = "csv"
    JSON = "json"


class DashboardExportRequest(_Contract):
    """Caller choices only; result rows and lineage are composed server-side."""

    widget_id: str = Field(pattern=_OPAQUE_ID)
    filters: tuple[KpiFilter, ...] = Field(default=(), max_length=20)
    drilldown: tuple[str, ...] = Field(default=(), max_length=5)
    page_size: int = Field(default=100, ge=1, le=MAX_EXPORT_ROWS)
    cursor: str | None = Field(default=None, max_length=4_096)


class DashboardExportGrant(_Contract):
    """Short-lived policy result; only the server-side policy may issue one."""

    dashboard_id: str = Field(pattern=_OPAQUE_ID)
    allowed_field_ids: tuple[str, ...] = Field(max_length=128)
    allowed_metadata: frozenset[str] = frozenset()
    max_rows: int = Field(default=MAX_EXPORT_ROWS, ge=1, le=MAX_EXPORT_ROWS)
    max_bytes: int = Field(default=MAX_EXPORT_BYTES, ge=1, le=MAX_EXPORT_BYTES)

    @model_validator(mode="after")
    def validate_allowlists(self) -> DashboardExportGrant:
        if len(self.allowed_field_ids) != len(set(self.allowed_field_ids)):
            raise ValueError("export field allowlist must be unique")
        if any(
            re.fullmatch(_OPAQUE_ID, item) is None
            for item in self.allowed_field_ids
        ):
            raise ValueError("export field IDs must be opaque identifiers")
        if not self.allowed_metadata <= EXPORTABLE_METADATA:
            raise ValueError("export metadata contains a non-allowlisted field")
        return self


class DashboardExportPolicy(Protocol):
    """Current server-side policy. Missing, stale, or failing policy denies."""

    async def authorize_export(
        self, *, scope: TenantScope, dashboard_id: str
    ) -> DashboardExportGrant | None: ...


class DashboardExportDenied(Exception):
    """Safe authorization failure without policy or resource details."""


class DashboardExportConflict(Exception):
    """The caller's dashboard revision is no longer current."""


class DashboardExportUnavailable(Exception):
    """Safe failure for malformed, stale, oversized, or unavailable export data."""


class DashboardExportArtifact(_Contract):
    filename: str
    content_type: str
    content: bytes


class _NeverCancelled:
    """Export has no external cancellation request; bounded query limits apply."""

    @staticmethod
    def is_set() -> bool:
        return False


def _safe_revalidate(value: object, expected: type[BaseModel]) -> BaseModel:
    if not isinstance(value, expected):
        raise DashboardExportUnavailable
    try:
        return expected.model_validate_json(value.model_dump_json())
    except Exception:
        raise DashboardExportUnavailable from None


def _metadata(
    record: DashboardRecord,
    table: TableWidgetView,
    lineage: SemanticProvenance,
    allowed: Iterable[str],
) -> dict[str, object]:
    values: dict[str, object] = {
        "dashboard_revision": record.revision,
        "kpi_id": table.kpi_id,
        "kpi_version": table.kpi_version,
        "model_id": lineage.model_id,
        "model_revision": lineage.model_revision,
        "dataset_id": table.dataset_id,
        "dataset_revision": table.dataset_revision,
        "source_id": table.source_id,
        "source_revision": table.source_revision,
        "as_of": table.as_of.isoformat() if table.as_of else None,
        "lineage_ids": list(lineage.lineage_ids),
        "result_status": table.status.value,
        # Do not disclose the opaque continuation token itself.
        "has_more": table.next_cursor is not None,
    }
    return {key: values[key] for key in sorted(EXPORTABLE_METADATA.intersection(allowed))}


def _cell_value(cell: object) -> object:
    """Keep value states explicit; never turn absence into a numeric zero."""
    return cell.model_dump(mode="json")  # type: ignore[attr-defined,no-any-return]


def _scalar_kind(value: object) -> str:
    """CSV companion tag disambiguating values after their text encoding."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "float"
    if isinstance(value, Decimal):
        return "decimal"
    if isinstance(value, datetime):
        return "datetime"
    if isinstance(value, date):
        return "date"
    if isinstance(value, str):
        return "text"
    return ""


def _spreadsheet_safe(value: object) -> str:
    """Neutralize CSV formula prefixes while preserving ordinary scalar text."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float, Decimal)):
        return str(value)
    text = str(value)
    probe = re.sub(r"^[\s\x00-\x20]+", "", text)
    if probe.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


class DashboardExportService:
    """Authorize and serialize one bounded table page for a dashboard tile."""

    def __init__(
        self,
        *,
        dashboards: DashboardService,
        policy: DashboardExportPolicy | None,
        visualizations: DashboardVisualizationService,
    ) -> None:
        self._dashboards = dashboards
        self._policy = policy
        self._visualizations = visualizations

    async def export_table(
        self,
        *,
        scope: TenantScope,
        dashboard_id: str,
        request: DashboardExportRequest,
        format: DashboardExportFormat,
        expected_dashboard_revision: int | None = None,
    ) -> DashboardExportArtifact:
        if not isinstance(scope, TenantScope) or self._policy is None:
            raise DashboardExportDenied
        if not isinstance(request, DashboardExportRequest):
            raise DashboardExportUnavailable
        try:
            request = DashboardExportRequest.model_validate_json(request.model_dump_json())
        except Exception:
            raise DashboardExportUnavailable from None
        if not isinstance(format, DashboardExportFormat):
            raise DashboardExportUnavailable
        if re.fullmatch(_OPAQUE_ID, dashboard_id) is None:
            raise DashboardExportUnavailable
        if expected_dashboard_revision is not None and (
            type(expected_dashboard_revision) is not int
            or expected_dashboard_revision < 1
        ):
            raise DashboardExportUnavailable
        if request.cursor == "":
            raise DashboardExportUnavailable
        try:
            record = await self._dashboards.read(scope=scope, dashboard_id=dashboard_id)
        except Exception:
            raise DashboardExportDenied from None
        if (
            expected_dashboard_revision is not None
            and record.revision != expected_dashboard_revision
        ):
            raise DashboardExportConflict
        try:
            raw_grant = await self._policy.authorize_export(scope=scope, dashboard_id=dashboard_id)
        except Exception:
            raise DashboardExportDenied from None
        if raw_grant is None:
            raise DashboardExportDenied
        grant = _safe_revalidate(raw_grant, DashboardExportGrant)
        assert isinstance(grant, DashboardExportGrant)
        if grant.dashboard_id != dashboard_id:
            raise DashboardExportDenied
        try:
            bound = await self._visualizations.render(
                scope=scope, dashboard_id=dashboard_id,
                request=DashboardVisualizationRequest(widget_id=request.widget_id, filters=request.filters, drilldown=request.drilldown, page_size=request.page_size, cursor=request.cursor),
                cancellation=_NeverCancelled(), expected_dashboard_revision=record.revision,
            )
        except Exception:
            raise DashboardExportDenied from None
        if bound.scope != scope or bound.dashboard_id != dashboard_id or bound.dashboard_revision != record.revision or bound.widget_id != request.widget_id:
            raise DashboardExportDenied
        checked_table = _safe_revalidate(bound.view, TableWidgetView)
        assert isinstance(checked_table, TableWidgetView)
        checked_lineage = bound.provenance_for_field("dashboard_value")
        if checked_lineage is None:
            raise DashboardExportUnavailable
        column_ids = [column.field_id for column in checked_table.columns]
        if len(set(column_ids)) != len(column_ids) or any(
            len(row.cells) != len(column_ids) for row in checked_table.rows
        ):
            raise DashboardExportUnavailable
        if len(checked_table.rows) > MAX_EXPORT_ROWS:
            raise DashboardExportUnavailable
        if len(checked_table.model_dump_json().encode("utf-8")) > MAX_EXPORT_BYTES:
            raise DashboardExportUnavailable
        if len(checked_lineage.lineage_ids) > MAX_EXPORT_LINEAGE_IDS:
            raise DashboardExportUnavailable
        if (
            checked_lineage.dataset_id != checked_table.dataset_id
            or checked_lineage.dataset_revision != checked_table.dataset_revision
            or checked_lineage.source_id != checked_table.source_id
            or checked_lineage.source_revision != checked_table.source_revision
        ):
            raise DashboardExportUnavailable

        tile = next(
            (
                item
                for item in record.layout.tiles
                if item.tile_id == checked_table.widget_id
            ),
            None,
        )
        if (
            record.layout.dashboard_id != dashboard_id
            or tile is None
            or tile.kpi_id != checked_table.kpi_id
            or tile.kpi_version != checked_table.kpi_version
            or tile.visualization_key != checked_table.visualization_key
            or tile.visualization_key != "table"
        ):
            raise DashboardExportDenied
        if len(checked_table.rows) > grant.max_rows:
            raise DashboardExportUnavailable

        allowed_fields = set(grant.allowed_field_ids)
        if checked_lineage.field_id not in allowed_fields or checked_lineage.field_id not in {
            column.field_id for column in checked_table.columns
        }:
            raise DashboardExportDenied
        columns = [
            column
            for column in checked_table.columns
            if column.field_id in allowed_fields
        ]
        if not columns:
            raise DashboardExportDenied
        source_indexes = [
            checked_table.columns.index(column) for column in columns
        ]
        metadata = _metadata(
            record, checked_table, checked_lineage, grant.allowed_metadata
        )
        exported_rows = [
            {
                "values": [
                    _cell_value(row.cells[index]) for index in source_indexes
                ]
            }
            for row in checked_table.rows
        ]

        if format is DashboardExportFormat.JSON:
            payload = {
                "metadata": metadata,
                "columns": [
                    {"field_id": column.field_id, "label_key": column.label_key}
                    for column in columns
                ],
                "rows": exported_rows,
            }
            content = json.dumps(
                payload, ensure_ascii=False, separators=(",", ":")
            ).encode("utf-8")
            content_type = "application/json; charset=utf-8"
            filename = "dashboard-export.json"
        else:
            stream = io.StringIO(newline="")
            writer = csv.writer(stream, lineterminator="\r\n")
            writer.writerow(CSV_COLUMNS)
            for key, value in metadata.items():
                writer.writerow(
                    ("metadata", _spreadsheet_safe(key), _spreadsheet_safe(value), "", "", "")
                )
            for column, index in zip(columns, source_indexes, strict=True):
                writer.writerow(("column", _spreadsheet_safe(column.field_id), "", "", "", ""))
                for row in checked_table.rows:
                    cell = row.cells[index]
                    raw_value = (
                        cell.value
                        if cell.state.value in {"value", "stale"}
                        else ""
                    )
                    value_kind = _scalar_kind(raw_value) if cell.state.value in {"value", "stale"} else ""
                    writer.writerow(
                        (
                            "value",
                            _spreadsheet_safe(column.field_id),
                            _spreadsheet_safe(raw_value),
                            value_kind,
                            cell.state.value,
                            cell.observed_at.isoformat() if cell.observed_at else "",
                        )
                    )
            content = stream.getvalue().encode("utf-8")
            content_type = "text/csv; charset=utf-8"
            filename = "dashboard-export.csv"

        if len(content) > grant.max_bytes:
            raise DashboardExportUnavailable
        return DashboardExportArtifact(
            filename=filename, content_type=content_type, content=content
        )
