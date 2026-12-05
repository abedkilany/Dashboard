"""Behavior tests for the FastAPI foundation (authored; execution NOT_RUN)."""

from fastapi.testclient import TestClient
from pydantic import BaseModel, ValidationError
import pytest

from dashboard_api.config import Settings
from dashboard_api.main import create_app


def make_client() -> TestClient:
    return TestClient(create_app(Settings(environment="test")))


def test_health_is_versioned_and_returns_liveness_only() -> None:
    response = make_client().get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["x-request-id"]


def test_unknown_route_uses_stable_error_contract() -> None:
    response = make_client().get("/api/v1/missing")

    assert response.status_code == 404
    body = response.json()
    assert body["error"] == {
        "code": "RESOURCE_NOT_FOUND",
        "message_key": "errors.resource.notFound",
        "params": {},
        "request_id": response.headers["x-request-id"],
        "retryable": False,
    }
    assert "detail" not in body


def test_request_validation_does_not_return_user_input() -> None:
    class Payload(BaseModel):
        count: int

    application = create_app(Settings(environment="test"))

    @application.post("/contract-check")
    async def contract_check(payload: Payload) -> dict[str, int]:
        return {"count": payload.count}

    response = TestClient(application).post("/contract-check", json={"count": "private-value"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_FAILED"
    assert response.json()["error"]["params"] == {}
    assert "private-value" not in response.text
    assert "detail" not in response.json()


def test_unexpected_exception_hides_diagnostic_and_has_request_correlation() -> None:
    application = create_app(Settings(environment="test"))

    @application.get("/contract-check/failure")
    async def fail() -> None:
        raise RuntimeError("secret source diagnostic")

    response = TestClient(application, raise_server_exceptions=False).get("/contract-check/failure")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert response.json()["error"]["message_key"] == "errors.internal"
    assert response.json()["error"]["request_id"] == response.headers["x-request-id"]
    assert "secret source diagnostic" not in response.text


def test_settings_reject_unsupported_environment() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="staging")  # type: ignore[arg-type]


def test_settings_enforce_service_name_boundaries() -> None:
    assert Settings(service_name="x").service_name == "x"
    with pytest.raises(ValidationError):
        Settings(service_name="")
    with pytest.raises(ValidationError):
        Settings(service_name="x" * 65)
