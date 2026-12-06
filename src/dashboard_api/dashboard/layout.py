"""Versioned, engine-neutral dashboard composition and layout contracts.

The layout schema version describes the serialized shape. The record revision
describes one immutable persisted edit and is used for optimistic concurrency.
Neither value is a tenant identifier or an authorization grant.
"""

from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

_OPAQUE_ID = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"
_MESSAGE_KEY = r"^[A-Za-z][A-Za-z0-9_.-]{0,127}$"
_VISUALIZATION_KEY = r"^[a-z][a-z0-9_.-]{0,63}$"


class _Contract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class DashboardPlacement(_Contract):
    """A tile's position on the dashboard's column grid."""

    column: int = Field(ge=0)
    row: int = Field(ge=0, le=10_000)
    column_span: int = Field(ge=1, le=24)
    row_span: int = Field(ge=1, le=100)


class DashboardTile(_Contract):
    """A reusable visualization tile bound to one immutable KPI revision."""

    tile_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    kpi_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    kpi_version: int = Field(ge=1)
    visualization_key: str = Field(default="kpi", pattern=_VISUALIZATION_KEY)
    # A chart's category is an immutable saved semantic-dimension binding.
    # It is never inferred from field order or supplied as an arbitrary field.
    chart_category_dimension_id: str | None = Field(
        default=None, min_length=1, max_length=128, pattern=_OPAQUE_ID
    )
    filter_dimension_id: str | None = Field(
        default=None, min_length=1, max_length=128, pattern=_OPAQUE_ID
    )
    drilldown_dimension_ids: tuple[str, ...] = Field(default=(), max_length=5)
    placement: DashboardPlacement

    @model_validator(mode="after")
    def validate_chart_binding(self) -> DashboardTile:
        if self.visualization_key != "chart" and self.chart_category_dimension_id is not None:
            raise ValueError("only chart tiles may bind a category dimension")
        if len(self.drilldown_dimension_ids) != len(set(self.drilldown_dimension_ids)):
            raise ValueError("saved drilldown dimensions must be unique")
        if any(re.fullmatch(_OPAQUE_ID, item) is None for item in self.drilldown_dimension_ids):
            raise ValueError("saved drilldown dimension is invalid")
        return self


class DashboardLayout(_Contract):
    """Portable layout document containing stable references, not query text."""

    schema_version: Literal[1] = 1
    dashboard_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    title_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)
    grid_columns: int = Field(default=12, ge=1, le=24)
    tiles: tuple[DashboardTile, ...] = Field(max_length=100)

    @model_validator(mode="after")
    def validate_composition(self) -> DashboardLayout:
        ids = [tile.tile_id for tile in self.tiles]
        if len(ids) != len(set(ids)):
            raise ValueError("tile IDs must be unique within a dashboard")

        for tile in self.tiles:
            placement = tile.placement
            if placement.column + placement.column_span > self.grid_columns:
                raise ValueError("tile placement exceeds dashboard grid columns")
            if placement.row + placement.row_span > 10_000:
                raise ValueError("tile placement exceeds dashboard grid rows")

        for index, tile in enumerate(self.tiles):
            for other in self.tiles[index + 1 :]:
                if _overlap(tile.placement, other.placement):
                    raise ValueError("dashboard tiles must not overlap")
        return self


class DashboardRecord(_Contract):
    """One immutable persisted revision of a versioned layout document."""

    revision: int = Field(ge=1)
    layout: DashboardLayout


def _overlap(left: DashboardPlacement, right: DashboardPlacement) -> bool:
    return (
        left.column < right.column + right.column_span
        and right.column < left.column + left.column_span
        and left.row < right.row + right.row_span
        and right.row < left.row + left.row_span
    )
