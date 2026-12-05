"""Stable versioned HTTP routes for semantic models and KPIs."""

from __future__ import annotations

from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Path, Request, status

from dashboard_api.analytics.kpi import KpiDefinition
from dashboard_api.analytics.semantic import SemanticModel
from dashboard_api.analytics.semantic_api import (
    SemanticApiDenied,
    SemanticApiConflict,
    SemanticApiNotFound,
    SemanticApiService,
    SemanticApiUnavailable,
)
from dashboard_api.analytics.semantic_result import SemanticResult
from dashboard_api.errors import ApiErrorResponse
from dashboard_api.security.tenant_authorization import TenantScope

router = APIRouter(prefix="/api/v1", tags=["semantic"])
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


async def server_tenant_scope(request: Request) -> TenantScope:
    """Read scope installed by trusted authentication/membership middleware."""
    scope = getattr(request.state, "tenant_scope", None)
    if not isinstance(scope, TenantScope):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)
    return scope


async def semantic_api(request: Request) -> SemanticApiService:
    service = getattr(request.app.state, "semantic_api_service", None)
    if not isinstance(service, SemanticApiService):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE)
    return service


ServiceDep = Annotated[SemanticApiService, Depends(semantic_api)]
ScopeDep = Annotated[TenantScope, Depends(server_tenant_scope)]
PositiveVersion = Annotated[int, Path(ge=1)]


@router.get(
    "/semantic/models/{model_id}", response_model=SemanticModel, responses=ERROR_RESPONSES
)
async def get_semantic_model(model_id: str, scope: ScopeDep, service: ServiceDep) -> SemanticModel:
    try:
        return await service.read_model(scope=scope, model_id=model_id)
    except SemanticApiDenied:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except SemanticApiNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except SemanticApiConflict:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT) from None
    except SemanticApiUnavailable:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None


@router.put(
    "/semantic/models/{model_id}", response_model=SemanticModel, responses=ERROR_RESPONSES
)
async def put_semantic_model(
    model_id: str, model: SemanticModel, scope: ScopeDep, service: ServiceDep
) -> SemanticModel:
    if model.model_id != model_id:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    try:
        return await service.define_model(scope=scope, model=model)
    except SemanticApiDenied:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN) from None
    except SemanticApiConflict:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT) from None
    except SemanticApiNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except SemanticApiUnavailable:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None


@router.get(
    "/kpis/{kpi_id}/versions/{version}",
    response_model=KpiDefinition,
    responses=ERROR_RESPONSES,
)
async def get_kpi(
    kpi_id: str, version: PositiveVersion, scope: ScopeDep, service: ServiceDep
) -> KpiDefinition:
    try:
        return await service.read_kpi(scope=scope, kpi_id=kpi_id, version=version)
    except SemanticApiDenied:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except SemanticApiNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except SemanticApiConflict:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT) from None
    except SemanticApiUnavailable:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None


@router.put(
    "/kpis/{kpi_id}/versions/{version}",
    response_model=KpiDefinition,
    responses=ERROR_RESPONSES,
)
async def put_kpi(
    kpi_id: str,
    version: PositiveVersion,
    definition: KpiDefinition,
    scope: ScopeDep,
    service: ServiceDep,
) -> KpiDefinition:
    if definition.kpi_id != kpi_id or definition.version != version:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    try:
        return await service.define_kpi(scope=scope, definition=definition)
    except SemanticApiDenied:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN) from None
    except SemanticApiConflict:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT) from None
    except SemanticApiNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except SemanticApiUnavailable:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None


@router.post(
    "/kpis/{kpi_id}/versions/{version}/execute",
    response_model=SemanticResult,
    responses=ERROR_RESPONSES,
)
async def execute_kpi(
    kpi_id: str, version: PositiveVersion, scope: ScopeDep, service: ServiceDep
) -> SemanticResult:
    try:
        return await service.execute_kpi(scope=scope, kpi_id=kpi_id, version=version)
    except SemanticApiDenied:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN) from None
    except SemanticApiNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except SemanticApiConflict:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT) from None
    except SemanticApiUnavailable:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None
