"""Extensible, engine-neutral rendering contracts for dashboard tiles.

Renderers transform already-authorized semantic results into typed view data.
They do not issue queries, infer KPI meaning, localize labels, or choose a chart
library. Values remain tagged with their original state and provenance.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from types import MappingProxyType
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field, model_validator

from dashboard_api.analytics.contracts import (
    AnalyticsCell,
    AnalyticsQueryPage,
    AnalyticsQueryStatus,
    CancellationSignal,
    QueryIssue,
)
from dashboard_api.analytics.semantic_result import SemanticResult
from dashboard_api.dashboard.layout import DashboardRecord
from dashboard_api.dashboard.service import (
    DashboardDenied,
    DashboardNotFound,
    DashboardService,
)
from dashboard_api.security.tenant_authorization import TenantScope

_OPAQUE_ID = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"
_MESSAGE_KEY = r"^[A-Za-z][A-Za-z0-9_.-]{0,127}$"
_VISUALIZATION_KEY = r"^[a-z][a-z0-9_.-]{0,63}$"
_MAX_RENDER_ITEMS = 1_000
_MAX_RENDER_BYTES = 10 * 1024 * 1024

KPI_VISUALIZATION = "kpi"
CHART_VISUALIZATION = "chart"
TABLE_VISUALIZATION = "table"


class _Contract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class ChartStyle(StrEnum):
    BAR = "bar"
    LINE = "line"


class RenderLimits(_Contract):
    """Server-supplied per-render ceilings, no greater than query hard limits."""

    max_items: int = Field(default=1_000, ge=1, le=_MAX_RENDER_ITEMS)
    max_bytes: int = Field(default=_MAX_RENDER_BYTES, ge=1, le=_MAX_RENDER_BYTES)


class FieldLabel(_Contract):
    field_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    label_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)


class KpiRenderRequest(_Contract):
    visualization_key: str = Field(default=KPI_VISUALIZATION, pattern=_VISUALIZATION_KEY)
    widget_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    kpi_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    kpi_version: int = Field(ge=1)
    label_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)
    result: SemanticResult
    limits: RenderLimits = RenderLimits()

    @model_validator(mode="after")
    def bind_result_revision(self) -> KpiRenderRequest:
        if self.result.kpi_id != self.kpi_id or self.result.kpi_version != self.kpi_version:
            raise ValueError("KPI result must match the selected immutable revision")
        return self


class ChartRenderRequest(_Contract):
    visualization_key: str = Field(default=CHART_VISUALIZATION, pattern=_VISUALIZATION_KEY)
    widget_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    kpi_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    kpi_version: int = Field(ge=1)
    label_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)
    category_field_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    category_label_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)
    value_field_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    value_label_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)
    style: ChartStyle
    page: AnalyticsQueryPage
    limits: RenderLimits = RenderLimits()

    @model_validator(mode="after")
    def bind_projection(self) -> ChartRenderRequest:
        if self.category_field_id == self.value_field_id:
            raise ValueError("chart category and measure fields must differ")
        if self.category_field_id not in self.page.columns or self.value_field_id not in self.page.columns:
            raise ValueError("chart fields must be present in the semantic result")
        return self


class TableRenderRequest(_Contract):
    visualization_key: str = Field(default=TABLE_VISUALIZATION, pattern=_VISUALIZATION_KEY)
    widget_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    kpi_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    kpi_version: int = Field(ge=1)
    label_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)
    field_labels: tuple[FieldLabel, ...] = ()
    page: AnalyticsQueryPage
    limits: RenderLimits = RenderLimits()


class KpiWidgetView(_Contract):
    visualization_key: str = KPI_VISUALIZATION
    widget_id: str = Field(pattern=_OPAQUE_ID)
    kpi_id: str = Field(pattern=_OPAQUE_ID)
    kpi_version: int = Field(ge=1)
    label_key: str = Field(pattern=_MESSAGE_KEY)
    result: SemanticResult


class ChartPoint(_Contract):
    row_id: str = Field(pattern=_OPAQUE_ID)
    category: AnalyticsCell
    value: AnalyticsCell


class ChartWidgetView(_Contract):
    visualization_key: str = CHART_VISUALIZATION
    widget_id: str = Field(pattern=_OPAQUE_ID)
    kpi_id: str = Field(pattern=_OPAQUE_ID)
    kpi_version: int = Field(ge=1)
    label_key: str = Field(pattern=_MESSAGE_KEY)
    category_label_key: str = Field(pattern=_MESSAGE_KEY)
    value_label_key: str = Field(pattern=_MESSAGE_KEY)
    category_field_id: str = Field(pattern=_OPAQUE_ID)
    value_field_id: str = Field(pattern=_OPAQUE_ID)
    style: ChartStyle
    dataset_id: str = Field(pattern=_OPAQUE_ID)
    source_id: str = Field(pattern=_OPAQUE_ID)
    dataset_revision: int = Field(ge=0)
    source_revision: int = Field(ge=1)
    status: AnalyticsQueryStatus
    issues: tuple[QueryIssue, ...]
    as_of: datetime | None
    next_cursor: str | None
    points: tuple[ChartPoint, ...]


class TableColumn(_Contract):
    field_id: str = Field(pattern=_OPAQUE_ID)
    label_key: str = Field(pattern=_MESSAGE_KEY)


class TableRow(_Contract):
    row_id: str = Field(pattern=_OPAQUE_ID)
    cells: tuple[AnalyticsCell, ...]


class TableWidgetView(_Contract):
    visualization_key: str = TABLE_VISUALIZATION
    widget_id: str = Field(pattern=_OPAQUE_ID)
    kpi_id: str = Field(pattern=_OPAQUE_ID)
    kpi_version: int = Field(ge=1)
    label_key: str = Field(pattern=_MESSAGE_KEY)
    dataset_id: str = Field(pattern=_OPAQUE_ID)
    source_id: str = Field(pattern=_OPAQUE_ID)
    dataset_revision: int = Field(ge=0)
    source_revision: int = Field(ge=1)
    status: AnalyticsQueryStatus
    issues: tuple[QueryIssue, ...]
    as_of: datetime | None
    next_cursor: str | None
    columns: tuple[TableColumn, ...]
    rows: tuple[TableRow, ...]


class VisualizationUnavailable(Exception):
    """Safe failure for missing renderers or invalid semantic result shapes."""


class VisualizationLimitExceeded(Exception):
    """A result exceeds the caller's bounded rendering contract."""


class VisualizationCancelled(Exception):
    """Rendering was cancelled before a complete view could be returned."""


class VisualizationRenderer(Protocol):
    """Renderer contract; custom implementations honor request limits/cancel."""

    visualization_key: str

    def render(
        self, request: BaseModel, cancellation: CancellationSignal
    ) -> BaseModel: ...


def _revalidate_request(request: object, expected: type[BaseModel]) -> BaseModel:
    if not isinstance(request, expected):
        raise VisualizationUnavailable
    try:
        return expected.model_validate_json(request.model_dump_json())
    except Exception:
        raise VisualizationUnavailable from None


def _cancelled(signal: CancellationSignal) -> bool:
    try:
        value = signal.is_set()
        if type(value) is not bool:
            raise VisualizationUnavailable
        return value
    except Exception:
        raise VisualizationUnavailable from None


def _validate_page(page: AnalyticsQueryPage, limits: RenderLimits) -> None:
    if page.encoded_bytes != page.canonical_payload_bytes():
        raise VisualizationUnavailable
    if page.encoded_bytes > limits.max_bytes:
        raise VisualizationLimitExceeded


def _validate_output(view: BaseModel, limits: RenderLimits) -> BaseModel:
    if len(view.model_dump_json().encode("utf-8")) > limits.max_bytes:
        raise VisualizationLimitExceeded
    return view


class KpiRenderer:
    visualization_key = KPI_VISUALIZATION

    def render(self, request: BaseModel, cancellation: CancellationSignal) -> KpiWidgetView:
        data = _revalidate_request(request, KpiRenderRequest)
        assert isinstance(data, KpiRenderRequest)
        if _cancelled(cancellation):
            raise VisualizationCancelled
        view = KpiWidgetView(
            widget_id=data.widget_id,
            kpi_id=data.kpi_id,
            kpi_version=data.kpi_version,
            label_key=data.label_key,
            result=data.result,
        )
        if _cancelled(cancellation):
            raise VisualizationCancelled
        return _validate_output(view, data.limits)  # type: ignore[return-value]


class ChartRenderer:
    visualization_key = CHART_VISUALIZATION

    def render(self, request: BaseModel, cancellation: CancellationSignal) -> ChartWidgetView:
        data = _revalidate_request(request, ChartRenderRequest)
        assert isinstance(data, ChartRenderRequest)
        _validate_page(data.page, data.limits)
        if len(data.page.rows) > data.limits.max_items:
            raise VisualizationLimitExceeded

        points: list[ChartPoint] = []
        for row in data.page.rows:
            if _cancelled(cancellation):
                raise VisualizationCancelled
            fields = {item.field_id: item.cell for item in row.fields}
            if set(fields) != set(data.page.columns):
                raise VisualizationUnavailable
            category = fields.get(data.category_field_id)
            value = fields.get(data.value_field_id)
            if category is None or value is None:
                raise VisualizationUnavailable
            if value.value is not None and (
                type(value.value) not in {int, float, Decimal}
            ):
                raise VisualizationUnavailable
            points.append(
                ChartPoint(row_id=row.row_id, category=category, value=value)
            )

        view = ChartWidgetView(
            widget_id=data.widget_id,
            kpi_id=data.kpi_id,
            kpi_version=data.kpi_version,
            label_key=data.label_key,
            category_label_key=data.category_label_key,
            value_label_key=data.value_label_key,
            category_field_id=data.category_field_id,
            value_field_id=data.value_field_id,
            style=data.style,
            dataset_id=data.page.dataset.dataset_id,
            source_id=data.page.dataset.source_id,
            dataset_revision=data.page.dataset.dataset_revision,
            source_revision=data.page.dataset.source_revision,
            status=data.page.status,
            issues=data.page.issues,
            as_of=data.page.as_of,
            next_cursor=data.page.next_cursor,
            points=tuple(points),
        )
        if _cancelled(cancellation):
            raise VisualizationCancelled
        return _validate_output(view, data.limits)  # type: ignore[return-value]


class TableRenderer:
    visualization_key = TABLE_VISUALIZATION

    def render(self, request: BaseModel, cancellation: CancellationSignal) -> TableWidgetView:
        data = _revalidate_request(request, TableRenderRequest)
        assert isinstance(data, TableRenderRequest)
        _validate_page(data.page, data.limits)
        if len(data.page.rows) > data.limits.max_items:
            raise VisualizationLimitExceeded

        labels = {item.field_id: item.label_key for item in data.field_labels}
        if len(labels) != len(data.field_labels) or set(labels) != set(data.page.columns):
            raise VisualizationUnavailable
        rows: list[TableRow] = []
        for row in data.page.rows:
            if _cancelled(cancellation):
                raise VisualizationCancelled
            fields = {item.field_id: item.cell for item in row.fields}
            if set(fields) != set(data.page.columns):
                raise VisualizationUnavailable
            rows.append(
                TableRow(
                    row_id=row.row_id,
                    cells=tuple(fields[field_id] for field_id in data.page.columns),
                )
            )

        view = TableWidgetView(
            widget_id=data.widget_id,
            kpi_id=data.kpi_id,
            kpi_version=data.kpi_version,
            label_key=data.label_key,
            dataset_id=data.page.dataset.dataset_id,
            source_id=data.page.dataset.source_id,
            dataset_revision=data.page.dataset.dataset_revision,
            source_revision=data.page.dataset.source_revision,
            status=data.page.status,
            issues=data.page.issues,
            as_of=data.page.as_of,
            next_cursor=data.page.next_cursor,
            columns=tuple(
                TableColumn(field_id=field_id, label_key=labels[field_id])
                for field_id in data.page.columns
            ),
            rows=tuple(rows),
        )
        if _cancelled(cancellation):
            raise VisualizationCancelled
        return _validate_output(view, data.limits)  # type: ignore[return-value]


class VisualizationRegistry:
    """Immutable renderer lookup that accepts additional registered adapters."""

    def __init__(self, renderers: Iterable[VisualizationRenderer] = ()) -> None:
        registered: dict[str, VisualizationRenderer] = {}
        for renderer in renderers:
            key = getattr(renderer, "visualization_key", None)
            if not isinstance(key, str) or re.fullmatch(_VISUALIZATION_KEY, key) is None:
                raise ValueError("renderer key must be a stable visualization identifier")
            if key in registered:
                raise ValueError("visualization renderer key is already registered")
            registered[key] = renderer
        self._renderers = MappingProxyType(registered)

    @classmethod
    def with_builtins(
        cls, extensions: Iterable[VisualizationRenderer] = ()
    ) -> VisualizationRegistry:
        return cls((KpiRenderer(), ChartRenderer(), TableRenderer(), *tuple(extensions)))

    def render(
        self,
        *,
        visualization_key: str,
        request: BaseModel,
        cancellation: CancellationSignal,
    ) -> BaseModel:
        if re.fullmatch(_VISUALIZATION_KEY, visualization_key) is None:
            raise VisualizationUnavailable
        renderer = self._renderers.get(visualization_key)
        if renderer is None:
            raise VisualizationUnavailable
        limits = getattr(request, "limits", None)
        if not isinstance(limits, RenderLimits):
            raise VisualizationUnavailable
        try:
            request_bytes = len(request.model_dump_json().encode("utf-8"))
        except Exception:
            raise VisualizationUnavailable from None
        if request_bytes > limits.max_bytes:
            raise VisualizationLimitExceeded
        if _cancelled(cancellation):
            raise VisualizationCancelled
        try:
            rendered = renderer.render(request, cancellation)
        except (
            VisualizationCancelled,
            VisualizationLimitExceeded,
            VisualizationUnavailable,
        ):
            raise
        except Exception:
            raise VisualizationUnavailable from None
        if not isinstance(rendered, BaseModel):
            raise VisualizationUnavailable
        if (
            getattr(rendered, "visualization_key", None) != visualization_key
            or getattr(rendered, "widget_id", None) != getattr(request, "widget_id", None)
            or getattr(rendered, "kpi_id", None) != getattr(request, "kpi_id", None)
            or getattr(rendered, "kpi_version", None)
            != getattr(request, "kpi_version", None)
        ):
            raise VisualizationUnavailable
        try:
            response_bytes = len(rendered.model_dump_json().encode("utf-8"))
        except Exception:
            raise VisualizationUnavailable from None
        if response_bytes > limits.max_bytes:
            raise VisualizationLimitExceeded
        if _cancelled(cancellation):
            raise VisualizationCancelled
        return rendered


class DashboardVisualizationService:
    """Read the authorized saved tile before dispatching its renderer."""

    def __init__(
        self, *, dashboards: DashboardService, registry: VisualizationRegistry
    ) -> None:
        self._dashboards = dashboards
        self._registry = registry

    async def render(
        self,
        *,
        scope: TenantScope,
        dashboard_id: str,
        widget_id: str,
        request: BaseModel,
        cancellation: CancellationSignal,
    ) -> BaseModel:
        record: DashboardRecord = await self._dashboards.read(
            scope=scope, dashboard_id=dashboard_id
        )
        tile = next((item for item in record.layout.tiles if item.tile_id == widget_id), None)
        if tile is None:
            raise DashboardNotFound
        if (
            getattr(request, "widget_id", None) != tile.tile_id
            or getattr(request, "kpi_id", None) != tile.kpi_id
            or getattr(request, "kpi_version", None) != tile.kpi_version
            or getattr(request, "visualization_key", None) != tile.visualization_key
        ):
            raise DashboardDenied
        rendered = self._registry.render(
            visualization_key=tile.visualization_key,
            request=request,
            cancellation=cancellation,
        )
        if (
            getattr(rendered, "visualization_key", None) != tile.visualization_key
            or getattr(rendered, "widget_id", None) != tile.tile_id
            or getattr(rendered, "kpi_id", None) != tile.kpi_id
            or getattr(rendered, "kpi_version", None) != tile.kpi_version
        ):
            raise VisualizationUnavailable
        return rendered
