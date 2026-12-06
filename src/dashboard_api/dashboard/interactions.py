"""Bounded, revision-bound dashboard filter and drill-down interactions.

This module turns a user's typed interaction into an engine-neutral query plan.
It never accepts SQL, source identifiers, arbitrary expressions, or tenant IDs
from the interaction payload. Current dashboard and semantic authorization is
resolved before the query dispatcher is called.
"""

from __future__ import annotations

import re
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from dashboard_api.analytics.contracts import (
    AggregateField,
    AnalyticsQueryPage,
    CancellationSignal,
    FieldComparison,
    AuthorizationDenied as AnalyticsAuthorizationDenied,
)
from dashboard_api.analytics.kpi import KpiDefinition, KpiFilter
from dashboard_api.analytics.semantic import SemanticDimension, SemanticModel
from dashboard_api.analytics.semantic_api import (
    SemanticApiDenied,
    SemanticApiService,
)
from dashboard_api.dashboard.layout import DashboardRecord, DashboardTile
from dashboard_api.dashboard.service import (
    DashboardConflict,
    DashboardDenied,
    DashboardNotFound,
    DashboardService,
    DashboardUnavailable,
)
from dashboard_api.security.tenant_authorization import TenantScope

_OPAQUE_ID = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"
_MAX_FILTERS = 20
_MAX_MEMBERSHIP_VALUES = 50
_MAX_DRILL_DEPTH = 5
_MAX_PAGE_SIZE = 1_000
_MAX_CURSOR_LENGTH = 4_096
_MAX_REQUEST_BYTES = 64 * 1024
_MAX_RESULT_BYTES = 10 * 1024 * 1024


class _Contract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class DashboardInteractionRequest(_Contract):
    """One dashboard filter/pivot request bound to exact immutable revisions."""

    widget_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    kpi_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    kpi_version: int = Field(ge=1)
    semantic_model_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    semantic_model_revision: int = Field(ge=1)
    filters: tuple[KpiFilter, ...] = Field(max_length=_MAX_FILTERS)
    drilldown: tuple[str, ...] = Field(max_length=_MAX_DRILL_DEPTH)
    page_size: int = Field(ge=1, le=_MAX_PAGE_SIZE)
    cursor: str | None = Field(default=None, max_length=_MAX_CURSOR_LENGTH)

    @model_validator(mode="after")
    def validate_interaction_shape(self) -> DashboardInteractionRequest:
        filter_ids = tuple(item.dimension_id for item in self.filters)
        if len(filter_ids) != len(set(filter_ids)):
            raise ValueError("interaction filters must use unique dimensions")
        if len(self.drilldown) != len(set(self.drilldown)):
            raise ValueError("drill-down dimensions must not repeat")
        if any(not isinstance(item, str) or not re.fullmatch(_OPAQUE_ID, item) for item in self.drilldown):
            raise ValueError("drill-down dimensions must be opaque identifiers")
        for item in self.filters:
            values = item.value if isinstance(item.value, tuple) else (item.value,)
            if len(values) > _MAX_MEMBERSHIP_VALUES:
                raise ValueError("filter membership list exceeds its bound")
            if any(type(value) is str and len(value) > 4_096 for value in values):
                raise ValueError("filter string exceeds its bound")
        if len(self.model_dump_json().encode("utf-8")) > _MAX_REQUEST_BYTES:
            raise ValueError("interaction request exceeds its byte bound")
        return self


class DashboardInteractionLimits(_Contract):
    """Server-owned ceilings; callers may not raise analytical hard limits."""

    max_filters: int = Field(default=_MAX_FILTERS, ge=0, le=_MAX_FILTERS)
    max_filter_values: int = Field(default=_MAX_MEMBERSHIP_VALUES, ge=1, le=_MAX_MEMBERSHIP_VALUES)
    max_drill_depth: int = Field(default=_MAX_DRILL_DEPTH, ge=0, le=_MAX_DRILL_DEPTH)
    max_page_size: int = Field(default=_MAX_PAGE_SIZE, ge=1, le=_MAX_PAGE_SIZE)
    max_request_bytes: int = Field(default=_MAX_REQUEST_BYTES, ge=1, le=_MAX_REQUEST_BYTES)
    max_result_bytes: int = Field(default=_MAX_RESULT_BYTES, ge=1, le=_MAX_RESULT_BYTES)


class DashboardInteractionPlan(_Contract):
    """Allowlisted field-level plan handed to the bounded query service."""

    dashboard_id: str = Field(pattern=_OPAQUE_ID)
    dashboard_revision: int = Field(ge=1)
    widget_id: str = Field(pattern=_OPAQUE_ID)
    kpi_id: str = Field(pattern=_OPAQUE_ID)
    kpi_version: int = Field(ge=1)
    semantic_model_id: str = Field(pattern=_OPAQUE_ID)
    semantic_model_revision: int = Field(ge=1)
    filters: tuple[FieldComparison, ...] = Field(max_length=_MAX_FILTERS)
    group_by: tuple[str, ...] = Field(max_length=_MAX_DRILL_DEPTH)
    aggregate: AggregateField
    page_size: int = Field(ge=1, le=_MAX_PAGE_SIZE)
    cursor: str | None = Field(default=None, max_length=_MAX_CURSOR_LENGTH)

    @model_validator(mode="after")
    def validate_bound_plan(self) -> DashboardInteractionPlan:
        if len(self.group_by) != len(set(self.group_by)):
            raise ValueError("query dimensions must be unique")
        if len(self.filters) > _MAX_FILTERS:
            raise ValueError("query filter bound exceeded")
        return self


class DashboardInteractionResult(_Contract):
    """Result page tagged with the dashboard and semantic revision it answers."""

    widget_id: str = Field(pattern=_OPAQUE_ID)
    kpi_id: str = Field(pattern=_OPAQUE_ID)
    kpi_version: int = Field(ge=1)
    semantic_model_id: str = Field(pattern=_OPAQUE_ID)
    semantic_model_revision: int = Field(ge=1)
    page: AnalyticsQueryPage


class DashboardInteractionDenied(Exception):
    """Safe authorization or revision-binding denial."""


class DashboardInteractionNotFound(Exception):
    """Safe missing dashboard/widget signal."""


class DashboardInteractionUnavailable(Exception):
    """Safe interaction/query failure without backend diagnostics."""


class DashboardInteractionLimitExceeded(Exception):
    """Request or result exceeded its server-owned resource ceiling."""


class DashboardInteractionCancelled(Exception):
    """The bounded interaction was cancelled before a complete result."""


class DashboardInteractionDispatcher(Protocol):
    """Adapter to a bounded, authorized query service, never a source engine."""

    async def dispatch(
        self,
        *,
        scope: TenantScope,
        plan: DashboardInteractionPlan,
        cancellation: CancellationSignal,
    ) -> AnalyticsQueryPage: ...


def _revalidate(value: object, model_type: type[BaseModel], error_type):
    if not isinstance(value, model_type):
        raise error_type
    try:
        return model_type.model_validate_json(value.model_dump_json())
    except Exception:
        raise error_type from None


def _check_cancelled(signal: CancellationSignal) -> bool:
    try:
        result = signal.is_set()
    except Exception:
        raise DashboardInteractionUnavailable from None
    if type(result) is not bool:
        raise DashboardInteractionUnavailable
    return result


class DashboardInteractionService:
    """Authorize, bind, bound and dispatch one dashboard interaction."""

    def __init__(
        self,
        *,
        dashboards: DashboardService,
        semantics: SemanticApiService,
        dispatcher: DashboardInteractionDispatcher,
        limits: DashboardInteractionLimits = DashboardInteractionLimits(),
    ) -> None:
        self._dashboards = dashboards
        self._semantics = semantics
        self._dispatcher = dispatcher
        self._limits = _revalidate(limits, DashboardInteractionLimits, ValueError)

    async def execute(
        self,
        *,
        scope: TenantScope,
        dashboard_id: str,
        request: DashboardInteractionRequest,
        cancellation: CancellationSignal,
    ) -> DashboardInteractionResult:
        validated = _revalidate(request, DashboardInteractionRequest, DashboardInteractionUnavailable)
        assert isinstance(validated, DashboardInteractionRequest)
        if (
            not isinstance(dashboard_id, str)
            or len(dashboard_id) > 128
            or re.fullmatch(_OPAQUE_ID, dashboard_id) is None
        ):
            raise DashboardInteractionUnavailable
        if _check_cancelled(cancellation):
            raise DashboardInteractionCancelled
        self._enforce_request_limits(validated)

        try:
            # Dashboard access is current and tenant-scoped before semantic reads.
            record = await self._dashboards.read(scope=scope, dashboard_id=dashboard_id)
            assert isinstance(record, DashboardRecord)
            tile = next((item for item in record.layout.tiles if item.tile_id == validated.widget_id), None)
            if tile is None:
                raise DashboardInteractionNotFound
            if tile.kpi_id != validated.kpi_id or tile.kpi_version != validated.kpi_version:
                raise DashboardInteractionDenied

            definition = await self._semantics.read_kpi(
                scope=scope, kpi_id=tile.kpi_id, version=tile.kpi_version
            )
            if (
                definition.kpi_id != tile.kpi_id
                or definition.version != tile.kpi_version
                or definition.semantic_model_id != validated.semantic_model_id
                or definition.semantic_model_revision != validated.semantic_model_revision
            ):
                raise DashboardInteractionDenied
            model = await self._semantics.read_model(
                scope=scope, model_id=definition.semantic_model_id
            )
            if model.model_id != definition.semantic_model_id or model.revision != definition.semantic_model_revision:
                raise DashboardInteractionDenied
            plan = self._build_plan(record, tile, definition, model, validated)
            if len(plan.filters) > self._limits.max_filters or any(
                isinstance(item.operand, tuple)
                and len(item.operand) > self._limits.max_filter_values
                for item in plan.filters
            ):
                raise DashboardInteractionLimitExceeded
        except (
            DashboardInteractionDenied,
            DashboardInteractionNotFound,
            DashboardInteractionLimitExceeded,
        ):
            raise
        except DashboardDenied:
            raise DashboardInteractionDenied from None
        except DashboardNotFound:
            raise DashboardInteractionNotFound from None
        except (SemanticApiDenied,):
            raise DashboardInteractionDenied from None
        except AnalyticsAuthorizationDenied:
            raise DashboardInteractionDenied from None
        except (DashboardUnavailable, DashboardConflict, ValidationError, ValueError):
            raise DashboardInteractionUnavailable from None
        except Exception:
            raise DashboardInteractionUnavailable from None

        if _check_cancelled(cancellation):
            raise DashboardInteractionCancelled
        try:
            page = await self._dispatcher.dispatch(
                scope=scope, plan=plan, cancellation=cancellation
            )
        except (DashboardInteractionCancelled, DashboardInteractionLimitExceeded):
            raise
        except DashboardInteractionDenied:
            raise
        except Exception:
            raise DashboardInteractionUnavailable from None

        if _check_cancelled(cancellation):
            raise DashboardInteractionCancelled
        validated_page = _revalidate(page, AnalyticsQueryPage, DashboardInteractionUnavailable)
        assert isinstance(validated_page, AnalyticsQueryPage)
        if len(validated_page.rows) > validated.page_size:
            raise DashboardInteractionLimitExceeded
        if validated_page.encoded_bytes != validated_page.canonical_payload_bytes():
            raise DashboardInteractionUnavailable
        if validated_page.encoded_bytes > self._limits.max_result_bytes:
            raise DashboardInteractionLimitExceeded
        return DashboardInteractionResult(
            widget_id=validated.widget_id,
            kpi_id=validated.kpi_id,
            kpi_version=validated.kpi_version,
            semantic_model_id=validated.semantic_model_id,
            semantic_model_revision=validated.semantic_model_revision,
            page=validated_page,
        )

    def _enforce_request_limits(self, request: DashboardInteractionRequest) -> None:
        if (
            len(request.filters) > self._limits.max_filters
            or len(request.drilldown) > self._limits.max_drill_depth
            or request.page_size > self._limits.max_page_size
            or len(request.model_dump_json().encode("utf-8")) > self._limits.max_request_bytes
            or any(
                isinstance(item.value, tuple) and len(item.value) > self._limits.max_filter_values
                for item in request.filters
            )
        ):
            raise DashboardInteractionLimitExceeded

    @staticmethod
    def _build_plan(
        record: DashboardRecord,
        tile: DashboardTile,
        definition: KpiDefinition,
        model: SemanticModel,
        request: DashboardInteractionRequest,
    ) -> DashboardInteractionPlan:
        dimensions: dict[str, tuple[SemanticDimension, str]] = {
            dimension.dimension_id: (dimension, entity.entity_id)
            for entity in model.entities
            for dimension in entity.dimensions
        }
        measure_entry = next(
            (
                (entity, item)
                for entity in model.entities
                for item in entity.measures
                if item.measure_id == definition.measure_id
            ),
            None,
        )
        if measure_entry is None:
            raise DashboardInteractionDenied
        measure_entity, measure = measure_entry
        connected_entities = {measure_entity.entity_id}
        while True:
            reachable = {
                endpoint
                for relationship in model.relationships
                if relationship.from_entity_id in connected_entities
                or relationship.to_entity_id in connected_entities
                for endpoint in (relationship.from_entity_id, relationship.to_entity_id)
            }
            expanded = connected_entities | reachable
            if expanded == connected_entities:
                break
            connected_entities = expanded

        filters: list[FieldComparison] = []
        used_dimensions: set[str] = set()
        for source in (*definition.filters, *request.filters):
            dimension_entry = dimensions.get(source.dimension_id)
            if dimension_entry is None:
                raise DashboardInteractionDenied
            dimension, entity_id = dimension_entry
            if (
                entity_id not in connected_entities
                or dimension.data_type.kind is not source.value_type
            ):
                raise DashboardInteractionDenied
            if source.dimension_id in used_dimensions:
                raise DashboardInteractionDenied
            used_dimensions.add(source.dimension_id)
            filters.append(
                FieldComparison(
                    field_id=dimension.field_id,
                    operator=source.operator,
                    operand=source.value,
                )
            )

        group_by: list[str] = []
        for dimension_id in request.drilldown:
            dimension_entry = dimensions.get(dimension_id)
            if dimension_entry is None or dimension_entry[1] not in connected_entities:
                raise DashboardInteractionDenied
            dimension = dimension_entry[0]
            group_by.append(dimension.field_id)
        if len(filters) > _MAX_FILTERS or any(
            isinstance(item.operand, tuple)
            and len(item.operand) > _MAX_MEMBERSHIP_VALUES
            for item in filters
        ):
            raise DashboardInteractionLimitExceeded
        aggregate = AggregateField(
            output_id="dashboard_value",
            operation=measure.operation,
            field_id=measure.field_id,
        )
        return DashboardInteractionPlan(
            dashboard_id=record.layout.dashboard_id,
            dashboard_revision=record.revision,
            widget_id=tile.tile_id,
            kpi_id=definition.kpi_id,
            kpi_version=definition.version,
            semantic_model_id=model.model_id,
            semantic_model_revision=model.revision,
            filters=tuple(filters),
            group_by=tuple(group_by),
            aggregate=aggregate,
            page_size=request.page_size,
            cursor=request.cursor,
        )
