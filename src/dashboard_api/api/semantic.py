"""Stable versioned HTTP routes for semantic models and KPIs."""

from __future__ import annotations

import json
from decimal import Decimal
from datetime import date, datetime
from typing import Annotated, TypeVar

from fastapi import APIRouter, Depends, HTTPException, Path, Request, status
from pydantic import BaseModel, ValidationError, StrictBool, StrictInt, StrictFloat, StrictStr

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
_BodyModel = TypeVar("_BodyModel", bound=BaseModel)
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


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject duplicate JSON keys instead of silently accepting the last value."""
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def _reject_non_json_constant(value: str) -> None:
    """Reject JavaScript NaN/Infinity spellings, which are not JSON values."""
    raise ValueError(f"invalid JSON constant: {value}")


async def _parse_json_body(request: Request, model_type: type[_BodyModel]) -> _BodyModel:
    """Validate raw JSON in Pydantic JSON mode while preserving strict models."""
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json" and not (
        content_type.startswith("application/") and content_type.endswith("+json")
    ):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY)
    raw = await request.body()
    try:
        # The standard decoder is used only to reject ambiguous JSON syntax;
        # domain coercion and validation remain Pydantic JSON-mode behavior.
        parsed = json.loads(
            raw,
            object_pairs_hook=_unique_json_object,
            parse_constant=_reject_non_json_constant,
            parse_float=Decimal,
        )
        # Preserve decimal number lexemes before Pydantic's JSON parser can
        # round them through binary float. Other fields retain their types;
        # unexpected fractional numbers outside decimal predicates fail closed.
        if model_type is KpiDefinition and isinstance(parsed, dict):
            filters = parsed.get("filters")
            if isinstance(filters, list):
                for predicate in filters:
                    if isinstance(predicate, dict) and predicate.get("value_type") == "decimal":
                        value = predicate.get("value")
                        if isinstance(value, Decimal):
                            predicate["value"] = str(value)
                        elif isinstance(value, list):
                            predicate["value"] = [
                                str(item) if isinstance(item, Decimal) else item for item in value
                            ]
        normalized = json.dumps(parsed, allow_nan=False, ensure_ascii=True)
        return model_type.model_validate_json(normalized)
    except (ValueError, TypeError, ArithmeticError, UnicodeDecodeError, ValidationError, RecursionError):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY) from None


def _json_request_body(model_type: type[BaseModel]) -> dict[str, object]:
    """Keep request schemas visible in OpenAPI despite manual JSON parsing."""
    return {
        "requestBody": {
            "required": True,
            "content": {"application/json": {"schema": model_type.model_json_schema()}},
        }
    }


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
    "/semantic/models/{model_id}",
    response_model=SemanticModel,
    responses=ERROR_RESPONSES,
    openapi_extra=_json_request_body(SemanticModel),
)
async def put_semantic_model(
    model_id: str, request: Request, scope: ScopeDep, service: ServiceDep
) -> SemanticModel:
    model = await _parse_json_body(request, SemanticModel)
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
    openapi_extra=_json_request_body(KpiDefinition),
)
async def put_kpi(
    kpi_id: str,
    version: PositiveVersion,
    request: Request,
    scope: ScopeDep,
    service: ServiceDep,
) -> KpiDefinition:
    definition = await _parse_json_body(request, KpiDefinition)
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


class SemanticResultV1(SemanticResult):
    """Original v1 wire shape; internal dashboard DTOs use tagged scalars."""

    value: StrictBool | StrictInt | StrictFloat | StrictStr | Decimal | date | datetime | None = None


@router.post(
    "/kpis/{kpi_id}/versions/{version}/execute",
    response_model=SemanticResultV1,
    responses=ERROR_RESPONSES,
)
async def execute_kpi(
    kpi_id: str, version: PositiveVersion, scope: ScopeDep, service: ServiceDep
) -> SemanticResultV1:
    try:
        result = await service.execute_kpi(scope=scope, kpi_id=kpi_id, version=version)
        return SemanticResultV1.model_validate(result.model_dump(mode="python"))
    except SemanticApiDenied:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN) from None
    except SemanticApiNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND) from None
    except SemanticApiConflict:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT) from None
    except SemanticApiUnavailable:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE) from None
