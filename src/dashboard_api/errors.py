"""Stable machine-readable API errors."""

from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict


class ApiErrorDetail(BaseModel):
    """Documented public error fields; params contain localized values only."""

    model_config = ConfigDict(extra="forbid")

    code: str
    message_key: str
    params: dict[str, Any]
    request_id: str
    retryable: bool


class ApiErrorResponse(BaseModel):
    """Versioned API error envelope shared by all routes."""

    model_config = ConfigDict(extra="forbid")

    error: ApiErrorDetail


@dataclass(frozen=True)
class ApiError:
    code: str
    message_key: str
    retryable: bool = False


ERRORS: dict[int, ApiError] = {
    401: ApiError("AUTHENTICATION_REQUIRED", "errors.authentication.required"),
    403: ApiError("ACCESS_DENIED", "errors.access.denied"),
    404: ApiError("RESOURCE_NOT_FOUND", "errors.resource.notFound"),
    409: ApiError("VERSION_CONFLICT", "errors.version.conflict"),
    422: ApiError("VALIDATION_FAILED", "errors.request.validationFailed"),
    429: ApiError("RATE_LIMITED", "errors.rate.limited", retryable=True),
    503: ApiError("SERVICE_UNAVAILABLE", "errors.service.unavailable", retryable=True),
}


def error_envelope(
    *,
    code: str,
    message_key: str,
    request_id: str,
    params: dict[str, Any] | None = None,
    retryable: bool = False,
) -> dict[str, dict[str, Any]]:
    """Build the public error shape without diagnostic text."""
    return {
        "error": {
            "code": code,
            "message_key": message_key,
            "params": params or {},
            "request_id": request_id,
            "retryable": retryable,
        }
    }
