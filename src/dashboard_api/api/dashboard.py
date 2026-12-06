"""Tenant-scoped HTTP routes for dashboard layouts, views and exports."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Protocol

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request, status
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from dashboard_api.dashboard.exports import (
    DashboardExportConflict,
    DashboardExportDenied,
    DashboardExportFormat,
    DashboardExportRequest,
    DashboardExportService,
    DashboardExportUnavailable,
)
from dashboard_api.dashboard.interactions import (
    DashboardInteractionCancelled,
    DashboardInteractionConflict,
    DashboardInteractionDenied,
    DashboardInteractionLimitExceeded,
    DashboardInteractionNotFound,
    DashboardInteractionRequest,
    DashboardInteractionResult,
    DashboardInteractionService,
    DashboardInteractionUnavailable,
)
from dashboard_api.dashboard.layout import DashboardLayout, DashboardRecord
from dashboard_api.dashboard.service import (
    DashboardConflict,
    DashboardDenied,
    DashboardNotFound,
    DashboardService,
    DashboardUnavailable,
)
from dashboard_api.dashboard.visualization import (
    DashboardBoundVisualization,
    DashboardVisualizationRequest,
    DashboardVisualizationService,
    VisualizationCancelled,
    VisualizationLimitExceeded,
    VisualizationUnavailable,
)
from dashboard_api.errors import ApiErrorResponse
from dashboard_api.security.tenant_authorization import TenantScope
from dashboard_api.api.semantic import (
    _json_request_body,
    _parse_json_body,
    server_tenant_scope,
)


class DashboardApiServices(Protocol):
    """Explicit service ports installed by trusted application composition."""

    dashboards: DashboardService
    interactions: DashboardInteractionService
    visualizations: DashboardVisualizationService
    exports: DashboardExportService


@dataclass(frozen=True, slots=True)
class DashboardServices:
    """Concrete injectable service bundle for production or synthetic adapters."""

    dashboards: DashboardService
    interactions: DashboardInteractionService
    visualizations: DashboardVisualizationService
    exports: DashboardExportService


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class DashboardSaveRequest(_StrictModel):
    """Layout plus optional compare-and-swap revision (absent means create)."""

    layout: DashboardLayout
    expected_revision: int | None = Field(default=None, ge=1)


class DashboardInteractionApiRequest(_StrictModel):
    """Interaction payload tied to the exact layout revision the caller read."""

    expected_revision: int = Field(ge=1)
    request: DashboardInteractionRequest


class DashboardExportApiRequest(_StrictModel):
    """Export payload tied to the exact layout revision the caller read."""

    expected_revision: int = Field(ge=1)
    request: DashboardExportRequest


class DashboardVisualizationResponse(_StrictModel):
    """View with server-attested dashboard and semantic bindings."""

    dashboard_id: str
    dashboard_revision: int = Field(ge=1)
    widget_id: str
    kpi_id: str
    kpi_version: int = Field(ge=1)
    semantic_model_id: str
    semantic_model_revision: int = Field(ge=1)
    view: dict[str, object]
    provenance: tuple[dict[str, object], ...] = ()


router = APIRouter(prefix="/api/v1/dashboards", tags=["dashboards"])
ERROR_RESPONSES = {
    code: {"model": ApiErrorResponse, "description": description}
    for code, description in {
        401: "Trusted authentication and tenant scope are required.",
        403: "The resolved subject is not authorized for this action.",
        404: "The resource is absent or concealed by resource policy.",
        409: "The requested immutable version conflicts with current state.",
        422: "The request contract is invalid.",
        503: "The operation service is unavailable; retryable.",
    }.items()
}


class _NeverCancelled:
    @staticmethod
    def is_set() -> bool:
        return False


async def dashboard_services(request: Request) -> DashboardApiServices:
    """Require explicitly composed services; no implicit development backend."""
    services = getattr(request.app.state, "dashboard_api_services", None)
    if services is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
    required = ("dashboards", "interactions", "visualizations", "exports")
    if any(getattr(services, name, None) is None for name in required):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
    return services


ScopeDep = Annotated[TenantScope, Depends(server_tenant_scope)]
ServicesDep = Annotated[DashboardApiServices, Depends(dashboard_services)]
DashboardId = Annotated[str, Path(min_length=1, max_length=128)]


def _raise_http(error: Exception) -> None:
    if isinstance(error, (DashboardDenied, DashboardInteractionDenied, DashboardExportDenied)):
        code = status.HTTP_403_FORBIDDEN
    elif isinstance(error, (DashboardNotFound, DashboardInteractionNotFound)):
        code = status.HTTP_404_NOT_FOUND
    elif isinstance(
        error,
        (
            DashboardConflict,
            DashboardInteractionConflict,
            DashboardExportConflict,
            DashboardInteractionCancelled,
            VisualizationCancelled,
        ),
    ):
        # Stale bindings and canceled incomplete work share the stable conflict envelope.
        code = status.HTTP_409_CONFLICT
    elif isinstance(error, (DashboardInteractionLimitExceeded, VisualizationLimitExceeded)):
        code = status.HTTP_422_UNPROCESSABLE_ENTITY
    elif isinstance(error, (DashboardUnavailable, DashboardInteractionUnavailable, DashboardExportUnavailable, VisualizationUnavailable)):
        code = status.HTTP_503_SERVICE_UNAVAILABLE
    else:
        code = status.HTTP_503_SERVICE_UNAVAILABLE
    raise HTTPException(status_code=code) from None


@router.get("/{dashboard_id}", response_model=DashboardRecord, responses=ERROR_RESPONSES)
async def get_dashboard(
    dashboard_id: DashboardId, scope: ScopeDep, services: ServicesDep
) -> DashboardRecord:
    try:
        return await services.dashboards.read(scope=scope, dashboard_id=dashboard_id)
    except Exception as exc:
        _raise_http(exc)


@router.put(
    "/{dashboard_id}",
    response_model=DashboardRecord,
    responses=ERROR_RESPONSES,
    openapi_extra=_json_request_body(DashboardSaveRequest),
)
async def save_dashboard(
    dashboard_id: DashboardId,
    http_request: Request,
    scope: ScopeDep,
    services: ServicesDep,
) -> DashboardRecord:
    payload = await _parse_json_body(http_request, DashboardSaveRequest)
    if dashboard_id != payload.layout.dashboard_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    try:
        return await services.dashboards.save(
            scope=scope,
            layout=payload.layout,
            expected_revision=payload.expected_revision,
        )
    except Exception as exc:
        _raise_http(exc)


@router.post(
    "/{dashboard_id}/interactions",
    response_model=DashboardInteractionResult,
    responses=ERROR_RESPONSES,
    openapi_extra=_json_request_body(DashboardInteractionApiRequest),
)
async def interact_with_dashboard(
    dashboard_id: DashboardId,
    http_request: Request,
    scope: ScopeDep,
    services: ServicesDep,
) -> DashboardInteractionResult:
    payload = await _parse_json_body(http_request, DashboardInteractionApiRequest)
    try:
        result = await services.interactions.execute(
            scope=scope,
            dashboard_id=dashboard_id,
            request=payload.request,
            expected_dashboard_revision=payload.expected_revision,
            cancellation=_NeverCancelled(),
        )
        return result
    except Exception as exc:
        _raise_http(exc)


@router.post(
    "/{dashboard_id}/visualizations",
    response_model=DashboardVisualizationResponse,
    responses=ERROR_RESPONSES,
    openapi_extra=_json_request_body(DashboardVisualizationRequest),
)
async def render_dashboard_visualization(
    dashboard_id: DashboardId,
    http_request: Request,
    scope: ScopeDep,
    services: ServicesDep,
    expected_revision: Annotated[int, Query(ge=1)],
) -> DashboardVisualizationResponse:
    payload = await _parse_json_body(http_request, DashboardVisualizationRequest)
    try:
        bound: DashboardBoundVisualization = await services.visualizations.render(
            scope=scope,
            dashboard_id=dashboard_id,
            request=payload,
            cancellation=_NeverCancelled(),
            expected_dashboard_revision=expected_revision,
        )
        if (
            bound.scope != scope
            or bound.dashboard_id != dashboard_id
            or bound.widget_id != payload.widget_id
        ):
            raise DashboardDenied
        provenance = tuple(
            item.model_dump(mode="json") for _, item in bound.provenance_by_field
        )
        return DashboardVisualizationResponse(
            dashboard_id=bound.dashboard_id,
            dashboard_revision=bound.dashboard_revision,
            widget_id=bound.widget_id,
            kpi_id=bound.kpi_id,
            kpi_version=bound.kpi_version,
            semantic_model_id=bound.semantic_model_id,
            semantic_model_revision=bound.semantic_model_revision,
            view=bound.view.model_dump(mode="json"),
            provenance=provenance,
        )
    except Exception as exc:
        _raise_http(exc)


@router.post(
    "/{dashboard_id}/exports",
    responses=ERROR_RESPONSES,
    openapi_extra=_json_request_body(DashboardExportApiRequest),
)
async def export_dashboard(
    dashboard_id: DashboardId,
    http_request: Request,
    scope: ScopeDep,
    services: ServicesDep,
    format: Annotated[DashboardExportFormat, Query()] = DashboardExportFormat.JSON,
) -> Response:
    payload = await _parse_json_body(http_request, DashboardExportApiRequest)
    try:
        artifact = await services.exports.export_table(
            scope=scope,
            dashboard_id=dashboard_id,
            request=payload.request,
            format=format,
            expected_dashboard_revision=payload.expected_revision,
        )
        return Response(
            content=artifact.content,
            media_type=artifact.content_type,
            headers={"Content-Disposition": f'attachment; filename="{artifact.filename}"'},
        )
    except Exception as exc:
        _raise_http(exc)
