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
    AccessAction,
    AccessGrant,
    AggregateField,
    AnalyticsQuery,
    AnalyticsQueryPage,
    CancellationSignal,
    FieldComparison,
    OrderDirection,
    SortField,
    assert_authorized,
    AuthorizationDenied as AnalyticsAuthorizationDenied,
)
from dashboard_api.analytics.kpi import KpiDefinition, KpiFilter
from dashboard_api.analytics.semantic import SemanticDimension, SemanticModel
from dashboard_api.analytics.semantic_result import SemanticProvenance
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
    provenance: tuple[SemanticProvenance, ...] = ()


class DashboardQueryDispatchResult(_Contract):
    """Internal dispatcher receipt from one bounded query call."""

    query: AnalyticsQuery
    page: AnalyticsQueryPage
    # Produced only by the trusted query adapter from authoritative lineage.
    provenance: tuple[SemanticProvenance, ...] = Field(default=(), max_length=128)


class DashboardInteractionDenied(Exception):
    """Safe authorization or revision-binding denial."""


class DashboardInteractionConflict(Exception):
    """The caller's dashboard revision is no longer current."""


class DashboardInteractionNotFound(Exception):
    """Safe missing dashboard/widget signal."""


class DashboardInteractionUnavailable(Exception):
    """Safe interaction/query failure without backend diagnostics."""


class DashboardInteractionLimitExceeded(Exception):
    """Request or result exceeded its server-owned resource ceiling."""


class DashboardInteractionCancelled(Exception):
    """The bounded interaction was cancelled before a complete result."""


class DashboardInteractionDispatcher(Protocol):
    """Adapter to a bounded, authorized query service, never a source engine.

    Return the exact structured query used for execution alongside its page.
    The same current server-issued grant is passed into dispatch, then the
    service independently checks query, grant and page bindings.
    """

    async def dispatch(
        self,
        *,
        scope: TenantScope,
        plan: DashboardInteractionPlan,
        grant: AccessGrant,
        cancellation: CancellationSignal,
    ) -> DashboardQueryDispatchResult: ...


class DashboardInteractionQueryAuthorization(Protocol):
    """Resolve semantic context and mint a current QUERY grant before dispatch.

    Implementations resolve the dataset/source revisions from the exact
    semantic model revision in ``plan`` using trusted server metadata, then
    call the current analytics authorization port. The request cannot select
    a dataset independently.
    """

    async def authorize_interaction(
        self,
        *,
        scope: TenantScope,
        plan: DashboardInteractionPlan,
        cancellation: CancellationSignal,
    ) -> AccessGrant: ...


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
        query_authorization: DashboardInteractionQueryAuthorization,
        limits: DashboardInteractionLimits = DashboardInteractionLimits(),
    ) -> None:
        self._dashboards = dashboards
        self._semantics = semantics
        self._dispatcher = dispatcher
        self._query_authorization = query_authorization
        self._limits = _revalidate(limits, DashboardInteractionLimits, ValueError)

    async def execute(
        self,
        *,
        scope: TenantScope,
        dashboard_id: str,
        request: DashboardInteractionRequest,
        cancellation: CancellationSignal,
        expected_dashboard_revision: int | None = None,
    ) -> DashboardInteractionResult:
        validated = _revalidate(request, DashboardInteractionRequest, DashboardInteractionUnavailable)
        assert isinstance(validated, DashboardInteractionRequest)
        if (
            not isinstance(dashboard_id, str)
            or len(dashboard_id) > 128
            or re.fullmatch(_OPAQUE_ID, dashboard_id) is None
        ):
            raise DashboardInteractionUnavailable
        if expected_dashboard_revision is not None and (
            type(expected_dashboard_revision) is not int
            or expected_dashboard_revision < 1
        ):
            raise DashboardInteractionUnavailable
        if _check_cancelled(cancellation):
            raise DashboardInteractionCancelled
        self._enforce_request_limits(validated)

        try:
            # Dashboard access is current and tenant-scoped before semantic reads.
            record = await self._dashboards.read(scope=scope, dashboard_id=dashboard_id)
            assert isinstance(record, DashboardRecord)
            if (
                expected_dashboard_revision is not None
                and record.revision != expected_dashboard_revision
            ):
                raise DashboardInteractionConflict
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
            await self._semantics.authorize_kpi_execution(
                scope=scope, kpi_id=tile.kpi_id, version=tile.kpi_version
            )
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
            DashboardInteractionConflict,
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
            grant = await self._query_authorization.authorize_interaction(
                scope=scope,
                plan=plan,
                cancellation=cancellation,
            )
            grant = _revalidate(grant, AccessGrant, DashboardInteractionDenied)
            assert isinstance(grant, AccessGrant)
            assert_authorized(
                grant=grant,
                scope=scope,
                dataset=grant.dataset,
                action=AccessAction.QUERY,
            )
        except (DashboardInteractionDenied, AnalyticsAuthorizationDenied):
            raise DashboardInteractionDenied from None
        except Exception:
            raise DashboardInteractionUnavailable from None

        if _check_cancelled(cancellation):
            raise DashboardInteractionCancelled
        try:
            dispatch_result = await self._dispatcher.dispatch(
                scope=scope,
                plan=plan,
                grant=grant,
                cancellation=cancellation,
            )
        except (DashboardInteractionCancelled, DashboardInteractionLimitExceeded):
            raise
        except DashboardInteractionDenied:
            raise
        except Exception:
            raise DashboardInteractionUnavailable from None

        if _check_cancelled(cancellation):
            raise DashboardInteractionCancelled
        validated_dispatch = _revalidate(
            dispatch_result,
            DashboardQueryDispatchResult,
            DashboardInteractionUnavailable,
        )
        assert isinstance(validated_dispatch, DashboardQueryDispatchResult)
        validated_page = self._validate_authorized_page(
            scope=scope,
            plan=plan,
            grant=grant,
            dispatch_result=validated_dispatch,
        )
        return DashboardInteractionResult(
            widget_id=validated.widget_id,
            kpi_id=validated.kpi_id,
            kpi_version=validated.kpi_version,
            semantic_model_id=validated.semantic_model_id,
            semantic_model_revision=validated.semantic_model_revision,
            page=validated_page,
            provenance=validated_dispatch.provenance,
        )

    def _validate_authorized_page(
        self,
        *,
        scope: TenantScope,
        plan: DashboardInteractionPlan,
        grant: AccessGrant,
        dispatch_result: DashboardQueryDispatchResult,
    ) -> AnalyticsQueryPage:
        query = dispatch_result.query
        page = dispatch_result.page
        expected_query = AnalyticsQuery(
            dataset=query.dataset,
            field_ids=plan.group_by,
            group_by=plan.group_by,
            aggregates=(plan.aggregate,),
            filters=plan.filters,
            order_by=tuple(
                SortField(field_id=field_id, direction=OrderDirection.ASC)
                for field_id in plan.group_by
            ),
            page_size=plan.page_size,
            cursor=plan.cursor,
        )
        if query != expected_query:
            raise DashboardInteractionDenied
        if query.dataset != grant.dataset:
            raise DashboardInteractionDenied
        try:
            assert_authorized(
                grant=grant,
                scope=scope,
                dataset=query.dataset,
                action=AccessAction.QUERY,
            )
        except Exception:
            raise DashboardInteractionDenied from None

        expected_columns = (*plan.group_by, plan.aggregate.output_id)
        if (
            page.dataset != query.dataset
            or page.columns != expected_columns
        ):
            raise DashboardInteractionUnavailable
        if len(page.rows) > plan.page_size:
            raise DashboardInteractionLimitExceeded
        if page.encoded_bytes != page.canonical_payload_bytes():
            raise DashboardInteractionUnavailable
        if page.encoded_bytes > self._limits.max_result_bytes:
            raise DashboardInteractionLimitExceeded

        provenance_fields: set[str] = set()
        for item in dispatch_result.provenance:
            if (
                item.field_id not in expected_columns
                or item.field_id in provenance_fields
                or item.model_id != plan.semantic_model_id
                or item.model_revision != plan.semantic_model_revision
                or item.dataset_id != page.dataset.dataset_id
                or item.dataset_revision != page.dataset.dataset_revision
                or item.source_id != page.dataset.source_id
                or item.source_revision != page.dataset.source_revision
                or item.observed_at != page.as_of
                or len(item.lineage_ids) > 256
            ):
                raise DashboardInteractionUnavailable
            provenance_fields.add(item.field_id)
        if len(dispatch_result.model_dump_json().encode("utf-8")) > self._limits.max_result_bytes:
            raise DashboardInteractionLimitExceeded

        row_ids: set[str] = set()
        for row in page.rows:
            if row.row_id in row_ids:
                raise DashboardInteractionUnavailable
            row_ids.add(row.row_id)
            field_ids = tuple(item.field_id for item in row.fields)
            if field_ids != expected_columns:
                raise DashboardInteractionUnavailable

        if page.next_cursor is not None and (
            not page.next_cursor
            or not page.rows
            or page.next_cursor == query.cursor
            or not query.order_by
            or page.status.value == "unavailable"
        ):
            raise DashboardInteractionUnavailable
        return page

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
        if measure.operation is not definition.aggregation:
            raise DashboardInteractionDenied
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
        if any(
            item.dimension_id != tile.filter_dimension_id
            for item in request.filters
        ):
            raise DashboardInteractionDenied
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
        allowed_drilldown = set(tile.drilldown_dimension_ids)
        if tile.chart_category_dimension_id is not None:
            allowed_drilldown.add(tile.chart_category_dimension_id)
        if any(item not in allowed_drilldown for item in request.drilldown):
            raise DashboardInteractionDenied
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
