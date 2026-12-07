"""Synthetic provider identity and semantic context checks; authored, NOT_RUN."""

import asyncio
from datetime import datetime, timezone
from uuid import UUID

import pytest

from dashboard_api.analytics.contracts import AggregateOperation
from dashboard_api.analytics.kpi import (
    KpiCompatibilityPolicy,
    KpiDefinition,
    KpiOwner,
    KpiOwnerKind,
    KpiUnit,
    KpiUnitKind,
)
from dashboard_api.analytics.semantic import SemanticEntity, SemanticModel
from dashboard_api.analytics.semantic_api import (
    SemanticAction,
    SemanticApiService,
    SemanticApiUnavailable,
)
from dashboard_api.analytics.semantic_result import (
    SemanticFreshness,
    SemanticProvenance,
    SemanticResult,
    SemanticValueState,
)
from dashboard_api.security.tenant_authorization import TenantScope


SCOPE = TenantScope(tenant_id=UUID(int=501), subject="identity-test-user")
OBSERVED = datetime(2026, 12, 5, 10, tzinfo=timezone.utc)
CHECKED = datetime(2026, 12, 5, 11, tzinfo=timezone.utc)


def model(*, model_id: str = "model.sales", revision: int = 4) -> SemanticModel:
    return SemanticModel(
        model_id=model_id,
        label_key="model.sales",
        entities=(SemanticEntity(entity_id="sales", label_key="entity.sales"),),
        revision=revision,
    )


def kpi(*, kpi_id: str = "kpi.revenue", version: int = 3) -> KpiDefinition:
    return KpiDefinition(
        kpi_id=kpi_id,
        version=version,
        semantic_model_id="model.sales",
        semantic_model_revision=4,
        label_key="kpi.revenue",
        owner=KpiOwner(kind=KpiOwnerKind.TENANT, owner_id=str(SCOPE.tenant_id)),
        measure_id="measure.revenue",
        aggregation=AggregateOperation.SUM,
        unit=KpiUnit(kind=KpiUnitKind.CURRENCY, code="USD"),
        compatibility_policy=(
            KpiCompatibilityPolicy.INITIAL
            if version == 1
            else KpiCompatibilityPolicy.BREAKING
        ),
    )


def result(
    *,
    kpi_id: str = "kpi.revenue",
    kpi_version: int = 3,
    model_id: str = "model.sales",
    model_revision: int = 4,
) -> SemanticResult:
    return SemanticResult(
        kpi_id=kpi_id,
        kpi_version=kpi_version,
        state=SemanticValueState.VALUE,
        value=0,
        freshness=SemanticFreshness.CURRENT,
        provenance=SemanticProvenance(
            model_id=model_id,
            model_revision=model_revision,
            dataset_id="dataset.sales",
            dataset_revision=9,
            source_id="source.sales",
            source_revision=6,
            field_id="field.revenue",
            lineage_ids=("lineage.revenue",),
            observed_at=OBSERVED,
            freshness_checked_at=CHECKED,
        ),
    )


class Authorization:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, SemanticAction]] = []

    async def is_allowed(self, *, scope, resource_type, resource_id, action) -> bool:
        self.calls.append((resource_type, resource_id, action))
        return True


class Operations:
    def __init__(self) -> None:
        self.read_model_value = model()
        self.define_model_value = model()
        self.read_kpi_value = kpi()
        self.define_kpi_value = kpi()
        self.execution_value = result()
        self.calls: list[tuple[str, str, int | None]] = []

    async def read_model(self, *, scope, model_id):
        self.calls.append(("read_model", model_id, None))
        return self.read_model_value

    async def define_model(self, *, scope, model):
        self.calls.append(("define_model", model.model_id, None))
        return self.define_model_value

    async def read_kpi(self, *, scope, kpi_id, version):
        self.calls.append(("read_kpi", kpi_id, version))
        return self.read_kpi_value

    async def define_kpi(self, *, scope, definition):
        self.calls.append(("define_kpi", definition.kpi_id, definition.version))
        return self.define_kpi_value

    async def execute_kpi(self, *, scope, kpi_id, version):
        self.calls.append(("execute_kpi", kpi_id, version))
        return self.execution_value


def validator_calls(calls: list[tuple[str, int]]):
    def validate(*, definition, model, model_revision) -> None:
        calls.append((model.model_id, model_revision))

    return validate


def service(operations: Operations, *, validator=None) -> tuple[SemanticApiService, Authorization]:
    authorization = Authorization()
    return (
        SemanticApiService(
            authorization=authorization,
            operations=operations,
            compatibility_validator=validator,
        ),
        authorization,
    )


@pytest.mark.parametrize(
    "provider_value", [model(model_id="model.other"), model().model_copy(update={"revision": True}), object()]
)
def test_model_read_rejects_wrong_or_malformed_provider_identity(provider_value) -> None:
    operations = Operations()
    operations.read_model_value = provider_value
    api, authorization = service(operations)

    with pytest.raises(SemanticApiUnavailable):
        asyncio.run(api.read_model(scope=SCOPE, model_id="model.sales"))

    assert authorization.calls == [("semantic_model", "model.sales", SemanticAction.READ)]
    assert operations.calls == [("read_model", "model.sales", None)]


@pytest.mark.parametrize(
    "provider_value",
    [
        kpi(kpi_id="kpi.other", version=3),
        kpi(kpi_id="kpi.revenue", version=2),
        kpi().model_copy(update={"version": True}),
        object(),
    ],
)
def test_kpi_read_rejects_wrong_id_version_or_malformed_provider(provider_value) -> None:
    operations = Operations()
    operations.read_kpi_value = provider_value
    api, _ = service(operations)

    with pytest.raises(SemanticApiUnavailable):
        asyncio.run(api.read_kpi(scope=SCOPE, kpi_id="kpi.revenue", version=3))


@pytest.mark.parametrize("version", [True, False, 0])
@pytest.mark.parametrize("method", ["read", "execute"])
def test_invalid_requested_kpi_version_fails_before_authorization_or_provider(
    version, method: str
) -> None:
    operations = Operations()
    api, authorization = service(operations, validator=validator_calls([]))

    with pytest.raises(SemanticApiUnavailable):
        if method == "read":
            asyncio.run(api.read_kpi(scope=SCOPE, kpi_id="kpi.revenue", version=version))
        else:
            asyncio.run(api.execute_kpi(scope=SCOPE, kpi_id="kpi.revenue", version=version))

    assert authorization.calls == []
    assert operations.calls == []


@pytest.mark.parametrize(
    "provider_value",
    [
        model(model_id="model.other", revision=4),
        model(revision=5),
        model().model_copy(update={"revision": True}),
    ],
)
def test_model_definition_response_must_match_requested_id_and_revision(provider_value) -> None:
    operations = Operations()
    operations.define_model_value = provider_value
    api, _ = service(operations)

    with pytest.raises(SemanticApiUnavailable):
        asyncio.run(api.define_model(scope=SCOPE, model=model()))


def test_kpi_definition_requires_pinned_model_context_and_exact_saved_identity() -> None:
    operations = Operations()
    calls: list[tuple[str, int]] = []
    api, authorization = service(operations, validator=validator_calls(calls))

    observed = asyncio.run(api.define_kpi(scope=SCOPE, definition=kpi()))

    assert observed.kpi_id == "kpi.revenue" and observed.version == 3
    assert calls == [("model.sales", 4)]
    assert [call[:2] for call in authorization.calls] == [
        ("kpi", "kpi.revenue"),
        ("semantic_model", "model.sales"),
    ]
    assert operations.calls == [
        ("read_model", "model.sales", None),
        ("define_kpi", "kpi.revenue", 3),
    ]


@pytest.mark.parametrize(
    "provider_value",
    [
        kpi(kpi_id="kpi.other", version=3),
        kpi(kpi_id="kpi.revenue", version=2),
        kpi().model_copy(update={"version": True}),
        object(),
    ],
)
def test_kpi_definition_rejects_provider_response_for_another_revision(provider_value) -> None:
    operations = Operations()
    operations.define_kpi_value = provider_value
    api, _ = service(operations, validator=validator_calls([]))

    with pytest.raises(SemanticApiUnavailable):
        asyncio.run(api.define_kpi(scope=SCOPE, definition=kpi()))


@pytest.mark.parametrize(
    "execution_result",
    [
        result(kpi_id="kpi.other"),
        result(kpi_version=2),
        result().model_copy(update={"kpi_version": True}),
        result(model_id="model.other"),
        result(model_revision=5),
        result().model_copy(
            update={
                "provenance": result().provenance.model_copy(
                    update={"model_revision": True}
                )
            }
        ),
        object(),
    ],
)
def test_execution_rejects_wrong_kpi_or_semantic_provenance(execution_result) -> None:
    operations = Operations()
    operations.execution_value = execution_result
    calls: list[tuple[str, int]] = []
    api, authorization = service(operations, validator=validator_calls(calls))

    with pytest.raises(SemanticApiUnavailable):
        asyncio.run(api.execute_kpi(scope=SCOPE, kpi_id="kpi.revenue", version=3))

    assert authorization.calls == [
        ("kpi", "kpi.revenue", SemanticAction.EXECUTE),
        ("semantic_model", "model.sales", SemanticAction.READ),
    ]
    assert calls == [("model.sales", 4)]
    assert operations.calls == [
        ("read_kpi", "kpi.revenue", 3),
        ("read_model", "model.sales", None),
        ("execute_kpi", "kpi.revenue", 3),
    ]


@pytest.mark.parametrize("operation", ["define", "execute"])
def test_missing_compatibility_validator_fails_closed_before_provider_calls(operation: str) -> None:
    operations = Operations()
    api, authorization = service(operations)

    with pytest.raises(SemanticApiUnavailable):
        if operation == "define":
            asyncio.run(api.define_kpi(scope=SCOPE, definition=kpi()))
        else:
            asyncio.run(api.execute_kpi(scope=SCOPE, kpi_id="kpi.revenue", version=3))

    action = SemanticAction.DEFINE if operation == "define" else SemanticAction.EXECUTE
    assert authorization.calls == [("kpi", "kpi.revenue", action)]
    assert operations.calls == []


def test_execution_stops_when_pinned_model_revision_is_not_current() -> None:
    operations = Operations()
    operations.read_model_value = model(revision=5)
    api, _ = service(operations, validator=validator_calls([]))

    with pytest.raises(SemanticApiUnavailable):
        asyncio.run(api.execute_kpi(scope=SCOPE, kpi_id="kpi.revenue", version=3))

    assert operations.calls == [
        ("read_kpi", "kpi.revenue", 3),
        ("read_model", "model.sales", None),
    ]
