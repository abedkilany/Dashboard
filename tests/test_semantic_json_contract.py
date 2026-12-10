"""Synthetic HTTP JSON-mode regression specifications; execution NOT_RUN."""

import json
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import Request
from fastapi.testclient import TestClient

from dashboard_api.analytics.kpi_compatibility import validate_kpi_compatibility
from dashboard_api.analytics.semantic import SemanticModel
from dashboard_api.analytics.semantic_api import SemanticAction, SemanticApiService
from dashboard_api.config import Settings
from dashboard_api.main import create_app
from dashboard_api.security.tenant_authorization import TenantScope

TENANT_ID = UUID(int=83)
SCOPE = TenantScope(tenant_id=TENANT_ID, subject="synthetic-kpi-editor")


def semantic_model_json() -> bytes:
    """Wire JSON intentionally uses strings for enums and arrays for tuples."""
    return json.dumps(
        {
            "model_id": "sales-model",
            "revision": 3,
            "label_key": "model.sales",
            "entities": [
                {
                    "entity_id": "sales",
                    "label_key": "entity.sales",
                    "dimensions": [
                        {
                            "dimension_id": "sales.region",
                            "label_key": "dimension.region",
                            "field_id": "field-region-v1",
                            "data_type": {"kind": "text", "nullable": False},
                        },
                        {
                            "dimension_id": "sales.businessDate",
                            "label_key": "dimension.businessDate",
                            "field_id": "field-business-date-v1",
                            "data_type": {"kind": "date", "nullable": False},
                        },
                        {
                            "dimension_id": "sales.observedAt",
                            "label_key": "dimension.observedAt",
                            "field_id": "field-observed-at-v1",
                            "data_type": {"kind": "datetime", "nullable": False},
                        },
                        {
                            "dimension_id": "sales.minimumAmount",
                            "label_key": "dimension.minimumAmount",
                            "field_id": "field-minimum-amount-v1",
                            "data_type": {
                                "kind": "decimal",
                                "nullable": False,
                                "precision": 12,
                                "scale": 2,
                            },
                        },
                    ],
                    "measures": [
                        {
                            "measure_id": "sales.revenue",
                            "label_key": "measure.revenue",
                            "field_id": "field-revenue-v1",
                            "operation": "sum",
                            "result_type": {
                                "kind": "decimal",
                                "nullable": False,
                                "precision": 12,
                                "scale": 2,
                            },
                        }
                    ],
                }
            ],
            "relationships": [],
        },
        separators=(",", ":"),
    ).encode()


def kpi_payload() -> dict[str, object]:
    """Wire JSON representation includes JSON enums, arrays and scalar forms."""
    return {
        "kpi_id": "sales.revenue",
        "version": 1,
        "label_key": "kpi.revenue",
        "description_key": "kpi.revenueDescription",
        "owner": {"kind": "tenant", "owner_id": str(TENANT_ID)},
        "semantic_model_id": "sales-model",
        "semantic_model_revision": 3,
        "measure_id": "sales.revenue",
        "aggregation": "sum",
        "unit": {"kind": "currency", "code": "USD"},
        "filters": [
            {
                "dimension_id": "sales.region",
                "value_type": "text",
                "operator": "in",
                "value": ["east", "west"],
            },
            {
                "dimension_id": "sales.businessDate",
                "value_type": "date",
                "operator": "gte",
                "value": "2026-01-01",
            },
            {
                "dimension_id": "sales.observedAt",
                "value_type": "datetime",
                "operator": "gte",
                "value": "2026-01-01T00:00:00Z",
            },
            {
                "dimension_id": "sales.minimumAmount",
                "value_type": "decimal",
                "operator": "gte",
                "value": 12.5,
            },
        ],
        "compatibility_policy": "initial",
        "compatible_with_versions": [],
    }


class Policy:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, SemanticAction]] = []

    async def is_allowed(self, *, scope, resource_type, resource_id, action):
        self.calls.append((resource_type, resource_id, action))
        return action in {SemanticAction.DEFINE, SemanticAction.READ}


class Operations:
    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []
        self.model = SemanticModel.model_validate_json(semantic_model_json())

    async def read_model(self, *, scope, model_id):
        self.calls.append(("read_model", model_id))
        return self.model

    async def define_model(self, *, scope, model):
        self.calls.append(("define_model", model))
        return model

    async def read_kpi(self, *, scope, kpi_id, version):
        self.calls.append(("read_kpi", kpi_id))
        raise AssertionError("not used by these JSON contract cases")

    async def define_kpi(self, *, scope, definition):
        self.calls.append(("define_kpi", definition))
        return definition

    async def execute_kpi(self, *, scope, kpi_id, version):
        self.calls.append(("execute_kpi", kpi_id))
        raise AssertionError("not used by these JSON contract cases")


def make_client() -> tuple[TestClient, Policy, Operations]:
    application = create_app(Settings(environment="test"))
    policy = Policy()
    operations = Operations()
    application.state.semantic_api_service = SemanticApiService(
        authorization=policy,
        operations=operations,
        compatibility_validator=validate_kpi_compatibility,
    )

    @application.middleware("http")
    async def install_synthetic_scope(request: Request, call_next):
        request.state.tenant_scope = SCOPE
        return await call_next(request)

    return TestClient(application), policy, operations


def assert_validation_error(response) -> None:
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_FAILED"
    assert body["error"]["message_key"] == "errors.request.validationFailed"
    assert "detail" not in body


def test_model_put_accepts_json_enum_strings_and_arrays_for_tuple_fields() -> None:
    client, policy, operations = make_client()

    response = client.put(
        "/api/v1/semantic/models/sales-model",
        content=semantic_model_json(),
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 200
    assert response.json()["entities"][0]["dimensions"][0]["data_type"]["kind"] == "text"
    assert policy.calls == [("semantic_model", "sales-model", SemanticAction.DEFINE)]
    assert [name for name, _ in operations.calls] == ["define_model"]


def test_kpi_put_accepts_json_enums_arrays_decimal_date_and_datetime() -> None:
    client, policy, operations = make_client()

    response = client.put(
        "/api/v1/kpis/sales.revenue/versions/1",
        content=json.dumps(kpi_payload(), separators=(",", ":")).encode(),
        headers={"Content-Type": "application/json"},
    )

    assert response.status_code == 200
    assert response.json()["unit"] == {"kind": "currency", "code": "USD"}
    assert policy.calls == [
        ("kpi", "sales.revenue", SemanticAction.DEFINE),
        ("semantic_model", "sales-model", SemanticAction.READ),
    ]
    assert [name for name, _ in operations.calls] == ["read_model", "define_kpi"]
    saved = operations.calls[-1][1]
    filters = saved.filters
    assert filters[0].value == ("east", "west")
    assert filters[1].value == date(2026, 1, 1)
    assert filters[2].value == datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert filters[3].value == Decimal("12.5")


def test_malformed_json_is_safe_422_before_policy_or_operation_calls() -> None:
    client, policy, operations = make_client()

    response = client.put(
        "/api/v1/semantic/models/sales-model",
        content=b'{"model_id":',
        headers={"Content-Type": "application/json"},
    )

    assert_validation_error(response)
    assert policy.calls == []
    assert operations.calls == []


def test_non_json_content_type_is_rejected_before_provider_calls() -> None:
    client, policy, operations = make_client()

    response = client.put(
        "/api/v1/semantic/models/sales-model",
        content=semantic_model_json(),
        headers={"Content-Type": "text/plain"},
    )

    assert_validation_error(response)
    assert policy.calls == []
    assert operations.calls == []


def test_duplicate_json_keys_are_rejected_as_ambiguous_before_provider_calls() -> None:
    client, policy, operations = make_client()
    body = b'{"model_id":"sales-model","model_id":"other","label_key":"model.sales","entities":[]}'

    response = client.put(
        "/api/v1/semantic/models/sales-model",
        content=body,
        headers={"Content-Type": "application/json"},
    )

    assert_validation_error(response)
    assert policy.calls == []
    assert operations.calls == []


def test_nonstandard_nan_json_constant_is_rejected_before_provider_calls() -> None:
    client, policy, operations = make_client()
    payload = kpi_payload()
    payload["filters"] = [
        {
            "dimension_id": "sales.minimumAmount",
            "value_type": "decimal",
            "operator": "gte",
            "value": float("nan"),
        }
    ]

    response = client.put(
        "/api/v1/kpis/sales.revenue/versions/1",
        content=json.dumps(payload, allow_nan=True).encode(),
        headers={"Content-Type": "application/json"},
    )

    assert_validation_error(response)
    assert policy.calls == []
    assert operations.calls == []


def test_ambiguous_scalar_type_is_rejected_before_provider_calls() -> None:
    client, policy, operations = make_client()
    payload = kpi_payload()
    payload["filters"] = [
        {
            "dimension_id": "sales.amount",
            "value_type": "integer",
            "operator": "eq",
            "value": True,
        }
    ]

    response = client.put(
        "/api/v1/kpis/sales.revenue/versions/1",
        content=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )

    assert_validation_error(response)
    assert policy.calls == []
    assert operations.calls == []


def test_decimal_json_lexeme_is_preserved_without_binary_float_rounding() -> None:
    client, _, operations = make_client()
    payload = kpi_payload()
    payload["filters"] = [
        {
            "dimension_id": "sales.minimumAmount",
            "value_type": "decimal",
            "operator": "gte",
            "value": "EXACT_DECIMAL",
        }
    ]
    raw = json.dumps(payload).replace('"EXACT_DECIMAL"', "1234567890.1234567890123456789")
    response = client.put(
        "/api/v1/kpis/sales.revenue/versions/1",
        content=raw.encode(),
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 200
    saved = operations.calls[-1][1]
    assert type(saved.filters[0].value) is Decimal
    assert saved.filters[0].value == Decimal("1234567890.1234567890123456789")


def test_date_filter_rejects_timestamp_and_datetime_requires_offset() -> None:
    for kind, dimension, invalid in (
        ("date", "sales.businessDate", "2026-01-01T00:00:00Z"),
        ("datetime", "sales.observedAt", "2026-01-01T00:00:00"),
        ("decimal", "sales.minimumAmount", True),
    ):
        client, policy, operations = make_client()
        payload = kpi_payload()
        payload["filters"] = [
            {"dimension_id": dimension, "value_type": kind, "operator": "eq", "value": invalid}
        ]
        response = client.put("/api/v1/kpis/sales.revenue/versions/1", json=payload)
        assert_validation_error(response)
        assert policy.calls == []
        assert operations.calls == []
