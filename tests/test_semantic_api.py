"""Synthetic API contract cases for P05-T04-L01; execution NOT_RUN."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import Request
from fastapi.testclient import TestClient

from dashboard_api.analytics.kpi import (
    KpiCompatibilityPolicy,
    KpiDefinition,
    KpiOwner,
    KpiOwnerKind,
    KpiUnit,
    KpiUnitKind,
)
from dashboard_api.analytics.contracts import AggregateOperation
from dashboard_api.analytics.kpi_compatibility import validate_kpi_compatibility
from dashboard_api.analytics.semantic import (
    SemanticEntity,
    SemanticMeasure,
    SemanticModel,
    SemanticScalarType,
    SemanticTypeDefinition,
)
from dashboard_api.analytics.semantic_api import (
    SemanticAction,
    SemanticApiService,
)
from dashboard_api.analytics.semantic_result import (
    SemanticFreshness,
    SemanticProvenance,
    SemanticResult,
    SemanticValueState,
)
from dashboard_api.config import Settings
from dashboard_api.main import create_app
from dashboard_api.security.tenant_authorization import TenantScope


TENANT_ID = uuid4()
SUBJECT = "synthetic-user-1"
SCOPE = TenantScope(tenant_id=TENANT_ID, subject=SUBJECT)


def sample_model() -> SemanticModel:
    return SemanticModel(
        model_id="orders",
        revision=1,
        label_key="semantic.orders",
        entities=(
            SemanticEntity(
                entity_id="order",
                label_key="semantic.order",
                measures=(
                    SemanticMeasure(
                        measure_id="order.count",
                        label_key="measure.orderCount",
                        operation=AggregateOperation.COUNT,
                        result_type=SemanticTypeDefinition(
                            kind=SemanticScalarType.INTEGER, nullable=False
                        ),
                    ),
                ),
            ),
        ),
    )


def sample_kpi() -> KpiDefinition:
    return KpiDefinition(
        kpi_id="order-count",
        version=1,
        semantic_model_id="orders",
        semantic_model_revision=1,
        label_key="kpi.orderCount",
        owner=KpiOwner(kind=KpiOwnerKind.TENANT, owner_id=str(TENANT_ID)),
        measure_id="order.count",
        aggregation=AggregateOperation.COUNT,
        unit=KpiUnit(kind=KpiUnitKind.COUNT),
        compatibility_policy=KpiCompatibilityPolicy.INITIAL,
    )


def sample_result() -> SemanticResult:
    return SemanticResult(
        kpi_id="order-count",
        kpi_version=1,
        state=SemanticValueState.VALUE,
        value=0,
        freshness=SemanticFreshness.CURRENT,
        provenance=SemanticProvenance(
            model_id="orders",
            model_revision=1,
            dataset_id="orders-synthetic",
            dataset_revision=1,
            source_id="synthetic-source",
            source_revision=1,
            field_id="order.count",
            lineage_ids=("synthetic-load-1",),
            observed_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
            freshness_checked_at=datetime(2026, 1, 2, tzinfo=timezone.utc),
        ),
    )


class Policy:
    def __init__(self, allowed: set[SemanticAction] | None = None) -> None:
        self.allowed = allowed or set()
        self.calls: list[tuple[str, str, SemanticAction, TenantScope]] = []

    async def is_allowed(self, *, scope, resource_type, resource_id, action):
        self.calls.append((resource_type, resource_id, action, scope))
        return action in self.allowed


class Operations:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.calls: list[tuple[str, TenantScope]] = []

    def _record(self, name: str, scope: TenantScope) -> None:
        self.calls.append((name, scope))
        if self.fail:
            raise RuntimeError("synthetic backend diagnostic must remain private")

    async def read_model(self, *, scope, model_id):
        self._record("read_model", scope)
        return sample_model()

    async def define_model(self, *, scope, model):
        self._record("define_model", scope)
        return model

    async def read_kpi(self, *, scope, kpi_id, version):
        self._record("read_kpi", scope)
        return sample_kpi()

    async def define_kpi(self, *, scope, definition):
        self._record("define_kpi", scope)
        return definition

    async def execute_kpi(self, *, scope, kpi_id, version):
        self._record("execute_kpi", scope)
        return sample_result()


def make_client(
    *,
    scope: TenantScope | None = SCOPE,
    allowed: set[SemanticAction] | None = None,
    fail: bool = False,
) -> tuple[TestClient, Policy, Operations]:
    app = create_app(Settings(environment="test"))
    policy = Policy(allowed)
    operations = Operations(fail=fail)
    app.state.semantic_api_service = SemanticApiService(
        authorization=policy,
        operations=operations,
        compatibility_validator=validate_kpi_compatibility,
    )

    @app.middleware("http")
    async def install_synthetic_server_scope(request: Request, call_next):
        if scope is not None:
            request.state.tenant_scope = scope
        return await call_next(request)

    return TestClient(app), policy, operations


def assert_stable_error(response, *, status_code: int, code: str, key: str) -> None:
    assert response.status_code == status_code
    body = response.json()
    assert body["error"] == {
        "code": code,
        "message_key": key,
        "params": {},
        "request_id": response.headers["x-request-id"],
        "retryable": status_code == 503,
    }
    assert "detail" not in body


def test_read_model_uses_server_scope_and_localization_keys() -> None:
    client, policy, operations = make_client(allowed={SemanticAction.READ})

    response = client.get("/api/v1/semantic/models/orders")

    assert response.status_code == 200
    assert response.json()["label_key"] == "semantic.orders"
    assert policy.calls == [("semantic_model", "orders", SemanticAction.READ, SCOPE)]
    assert operations.calls == [("read_model", SCOPE)]


def test_client_tenant_selector_does_not_create_server_scope() -> None:
    client, policy, operations = make_client(scope=None, allowed={SemanticAction.READ})

    response = client.get(
        "/api/v1/semantic/models/orders", headers={"X-Tenant-ID": str(TENANT_ID)}
    )

    assert_stable_error(
        response,
        status_code=401,
        code="AUTHENTICATION_REQUIRED",
        key="errors.authentication.required",
    )
    assert policy.calls == []
    assert operations.calls == []


def test_read_denial_hides_resource_existence_before_storage_access() -> None:
    client, policy, operations = make_client()

    response = client.get("/api/v1/semantic/models/secret-model")

    assert_stable_error(
        response,
        status_code=404,
        code="RESOURCE_NOT_FOUND",
        key="errors.resource.notFound",
    )
    assert policy.calls == [("semantic_model", "secret-model", SemanticAction.READ, SCOPE)]
    assert operations.calls == []


def test_kpi_owner_metadata_does_not_grant_definition_authority() -> None:
    client, policy, operations = make_client()
    definition = sample_kpi().model_dump(mode="json")

    response = client.put(
        "/api/v1/kpis/order-count/versions/1", json=definition
    )

    assert_stable_error(
        response,
        status_code=403,
        code="ACCESS_DENIED",
        key="errors.access.denied",
    )
    assert policy.calls == [("kpi", "order-count", SemanticAction.DEFINE, SCOPE)]
    assert operations.calls == []


def test_define_and_execute_require_distinct_explicit_actions() -> None:
    client, policy, operations = make_client(allowed={SemanticAction.DEFINE})
    response = client.put(
        "/api/v1/semantic/models/orders", json=sample_model().model_dump(mode="json")
    )
    assert response.status_code == 200
    assert operations.calls == [("define_model", SCOPE)]

    response = client.post("/api/v1/kpis/order-count/versions/1/execute")

    assert_stable_error(
        response,
        status_code=403,
        code="ACCESS_DENIED",
        key="errors.access.denied",
    )
    assert policy.calls[-1] == ("kpi", "order-count", SemanticAction.EXECUTE, SCOPE)
    assert operations.calls == [("define_model", SCOPE)]


def test_execution_returns_explicit_state_and_requires_execute_policy() -> None:
    client, policy, operations = make_client(
        allowed={SemanticAction.EXECUTE, SemanticAction.READ}
    )

    response = client.post("/api/v1/kpis/order-count/versions/1/execute")

    assert response.status_code == 200
    assert response.json()["state"] == "value"
    assert response.json()["value"] == 0
    assert policy.calls == [
        ("kpi", "order-count", SemanticAction.EXECUTE, SCOPE),
        ("semantic_model", "orders", SemanticAction.READ, SCOPE),
    ]
    assert operations.calls == [
        ("read_kpi", SCOPE),
        ("read_model", SCOPE),
        ("execute_kpi", SCOPE),
    ]


def test_path_body_version_mismatch_has_stable_validation_error() -> None:
    client, policy, operations = make_client(allowed={SemanticAction.DEFINE})

    response = client.put(
        "/api/v1/kpis/order-count/versions/2", json=sample_kpi().model_dump(mode="json")
    )

    assert_stable_error(
        response,
        status_code=422,
        code="VALIDATION_FAILED",
        key="errors.request.validationFailed",
    )
    assert policy.calls == []
    assert operations.calls == []


def test_backend_diagnostics_are_hidden_in_stable_retryable_error() -> None:
    client, _, _ = make_client(allowed={SemanticAction.READ}, fail=True)

    response = client.get("/api/v1/semantic/models/orders")

    assert_stable_error(
        response,
        status_code=503,
        code="SERVICE_UNAVAILABLE",
        key="errors.service.unavailable",
    )
    assert "synthetic backend diagnostic" not in response.text
