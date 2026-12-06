"""Synthetic composed semantic/KPI/API security specifications; not executed."""

import asyncio
from datetime import datetime, timezone
from uuid import UUID

import pytest

from dashboard_api.analytics.contracts import AggregateOperation
from dashboard_api.analytics.kpi import (
    KpiCompatibilityPolicy,
    KpiDefinition,
    KpiDefinitionCatalog,
    KpiOwner,
    KpiOwnerKind,
    KpiUnit,
    KpiUnitKind,
)
from dashboard_api.analytics.kpi_compatibility import validate_kpi_compatibility
from dashboard_api.analytics.semantic import (
    SemanticDimension,
    SemanticEntity,
    SemanticMeasure,
    SemanticModel,
    SemanticScalarType,
    SemanticTypeDefinition,
)
from dashboard_api.analytics.semantic_api import (
    SemanticAction,
    SemanticApiDenied,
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

SCOPE = TenantScope(tenant_id=UUID(int=41), subject="synthetic-analyst")
OBSERVED_AT = datetime(2026, 12, 5, 10, tzinfo=timezone.utc)
CHECKED_AT = datetime(2026, 12, 5, 11, tzinfo=timezone.utc)


def sample_model() -> SemanticModel:
    return SemanticModel(
        model_id="sales-model-v3",
        revision=3,
        label_key="model.sales",
        entities=(
            SemanticEntity(
                entity_id="sales",
                label_key="entity.sales",
                dimensions=(
                    SemanticDimension(
                        dimension_id="sales.region",
                        label_key="dimension.region",
                        field_id="field-sales-region-v2",
                        data_type=SemanticTypeDefinition(
                            kind=SemanticScalarType.TEXT, nullable=False
                        ),
                    ),
                ),
                measures=(
                    SemanticMeasure(
                        measure_id="measure.revenue",
                        label_key="measure.revenue",
                        field_id="field-order-total-v3",
                        operation=AggregateOperation.SUM,
                        result_type=SemanticTypeDefinition(
                            kind=SemanticScalarType.DECIMAL,
                            nullable=False,
                            precision=12,
                            scale=2,
                        ),
                    ),
                ),
            ),
        ),
    )


def sample_kpi(
    *,
    version: int = 1,
    policy: KpiCompatibilityPolicy = KpiCompatibilityPolicy.INITIAL,
    compatible_with: tuple[int, ...] = (),
) -> KpiDefinition:
    return KpiDefinition(
        kpi_id="kpi.revenue",
        version=version,
        semantic_model_id="sales-model-v3",
        semantic_model_revision=3,
        label_key="kpi.revenue",
        owner=KpiOwner(kind=KpiOwnerKind.TENANT, owner_id=str(SCOPE.tenant_id)),
        measure_id="measure.revenue",
        aggregation=AggregateOperation.SUM,
        unit=KpiUnit(kind=KpiUnitKind.CURRENCY, code="USD"),
        compatibility_policy=policy,
        compatible_with_versions=compatible_with,
    )


def sample_result(
    *,
    state: SemanticValueState = SemanticValueState.VALUE,
    value: object = 0,
    freshness: SemanticFreshness = SemanticFreshness.CURRENT,
    observed_at: datetime | None = OBSERVED_AT,
    invalid_code: str | None = None,
) -> SemanticResult:
    return SemanticResult(
        kpi_id="kpi.revenue",
        kpi_version=1,
        state=state,
        value=value,
        freshness=freshness,
        invalid_code=invalid_code,
        provenance=SemanticProvenance(
            model_id="sales-model-v3",
            model_revision=3,
            dataset_id="sales-dataset-v5",
            dataset_revision=5,
            source_id="sales-source-v2",
            source_revision=2,
            field_id="field-order-total-v3",
            lineage_ids=("lineage.order-total", "lineage.orders-source"),
            observed_at=observed_at,
            freshness_checked_at=CHECKED_AT,
        ),
    )


class SyntheticAuthorization:
    def __init__(self, *, allowed: object = True, raises: bool = False) -> None:
        self.allowed = allowed
        self.raises = raises
        self.calls: list[tuple[str, str, SemanticAction]] = []

    async def is_allowed(
        self,
        *,
        scope: TenantScope,
        resource_type: str,
        resource_id: str,
        action: SemanticAction,
    ) -> bool:
        self.calls.append((resource_type, resource_id, action))
        if self.raises:
            raise RuntimeError("synthetic policy outage")
        return self.allowed  # type: ignore[return-value]


class SyntheticOperations:
    def __init__(self, *, result: SemanticResult | None = None) -> None:
        self.calls: list[tuple[str, str]] = []
        self.result = result or sample_result()
        self.definition = sample_kpi()

    async def read_model(self, *, scope: TenantScope, model_id: str) -> SemanticModel:
        self.calls.append(("read_model", model_id))
        return sample_model()

    async def define_model(
        self, *, scope: TenantScope, model: SemanticModel
    ) -> SemanticModel:
        self.calls.append(("define_model", model.model_id))
        return model

    async def read_kpi(
        self, *, scope: TenantScope, kpi_id: str, version: int
    ) -> KpiDefinition:
        self.calls.append(("read_kpi", kpi_id))
        return self.definition

    async def define_kpi(
        self, *, scope: TenantScope, definition: KpiDefinition
    ) -> KpiDefinition:
        self.calls.append(("define_kpi", definition.kpi_id))
        return definition

    async def execute_kpi(
        self, *, scope: TenantScope, kpi_id: str, version: int
    ) -> SemanticResult:
        self.calls.append(("execute_kpi", kpi_id))
        return self.result


def service(
    *, authorization: SyntheticAuthorization, operations: SyntheticOperations
) -> SemanticApiService:
    return SemanticApiService(
        authorization=authorization,
        operations=operations,
        compatibility_validator=validate_kpi_compatibility,
    )


def test_compatible_kpi_versions_remain_bound_to_semantic_measure() -> None:
    model = sample_model()
    catalog = KpiDefinitionCatalog(
        definitions=(
            sample_kpi(),
            sample_kpi(
                version=2,
                policy=KpiCompatibilityPolicy.COMPATIBLE,
                compatible_with=(1,),
            ),
        )
    )

    for definition in catalog.definitions:
        validate_kpi_compatibility(
            definition=definition, model=model, model_revision=model.revision
        )
    assert catalog.definitions[1].measure_id == "measure.revenue"
    assert catalog.definitions[0].aggregation is model.entities[0].measures[0].operation


def test_cross_definition_spec_rejects_a_kpi_aggregation_mismatch() -> None:
    mismatched_kpi = sample_kpi().model_copy(
        update={"aggregation": AggregateOperation.AVERAGE}
    )
    catalog = KpiDefinitionCatalog(definitions=(mismatched_kpi,))

    from dashboard_api.analytics.kpi_compatibility import KpiSemanticCompatibilityError

    with pytest.raises(KpiSemanticCompatibilityError) as error:
        validate_kpi_compatibility(
            definition=mismatched_kpi, model=sample_model(), model_revision=3
        )
    assert error.value.code.value == "KPI_SEMANTIC_AGGREGATION_MISMATCH"


@pytest.mark.parametrize(
    ("state", "value", "freshness", "observed_at", "invalid_code"),
    [
        (SemanticValueState.VALUE, 0, SemanticFreshness.CURRENT, OBSERVED_AT, None),
        (SemanticValueState.MISSING, None, SemanticFreshness.UNKNOWN, None, None),
        (SemanticValueState.NULL, None, SemanticFreshness.CURRENT, OBSERVED_AT, None),
        (SemanticValueState.INVALID, None, SemanticFreshness.CURRENT, OBSERVED_AT, "invalid_decimal"),
        (SemanticValueState.UNAVAILABLE, None, SemanticFreshness.UNAVAILABLE, None, None),
        (SemanticValueState.VALUE, 0, SemanticFreshness.STALE, OBSERVED_AT, None),
    ],
)
def test_kpi_execution_result_preserves_value_state_and_lineage(
    state: SemanticValueState,
    value: object,
    freshness: SemanticFreshness,
    observed_at: datetime | None,
    invalid_code: str | None,
) -> None:
    result = sample_result(
        state=state,
        value=value,
        freshness=freshness,
        observed_at=observed_at,
        invalid_code=invalid_code,
    )
    authorization = SyntheticAuthorization()
    operations = SyntheticOperations(result=result)

    observed = asyncio.run(
        service(authorization=authorization, operations=operations).execute_kpi(
            scope=SCOPE, kpi_id="kpi.revenue", version=1
        )
    )

    assert observed.state is state
    assert observed.value == value
    assert observed.freshness is freshness
    assert observed.provenance.observed_at == observed_at
    assert observed.provenance.dataset_revision == 5
    assert observed.provenance.source_revision == 2
    assert observed.provenance.lineage_ids == ("lineage.order-total", "lineage.orders-source")
    assert operations.calls == [
        ("read_kpi", "kpi.revenue"),
        ("read_model", "sales-model-v3"),
        ("execute_kpi", "kpi.revenue"),
    ]


@pytest.mark.parametrize("operation", ["define", "execute"])
def test_incompatible_kpi_is_rejected_before_persistence_or_execution(
    operation: str,
) -> None:
    authorization = SyntheticAuthorization()
    operations = SyntheticOperations()
    incompatible = sample_kpi().model_copy(update={"measure_id": "measure.unknown"})
    operations.definition = incompatible

    with pytest.raises(SemanticApiUnavailable):
        if operation == "define":
            asyncio.run(
                service(authorization=authorization, operations=operations).define_kpi(
                    scope=SCOPE, definition=incompatible
                )
            )
        else:
            asyncio.run(
                service(authorization=authorization, operations=operations).execute_kpi(
                    scope=SCOPE, kpi_id="kpi.revenue", version=1
                )
            )

    assert operations.calls == (
        [("read_model", "sales-model-v3")]
        if operation == "define"
        else [
            ("read_kpi", "kpi.revenue"),
            ("read_model", "sales-model-v3"),
        ]
    )
    assert all(name not in {"define_kpi", "execute_kpi"} for name, _ in operations.calls)


@pytest.mark.parametrize(
    ("method", "action", "resource_type"),
    [
        ("read_model", SemanticAction.READ, "semantic_model"),
        ("read_kpi", SemanticAction.READ, "kpi"),
        ("define_model", SemanticAction.DEFINE, "semantic_model"),
        ("define_kpi", SemanticAction.DEFINE, "kpi"),
        ("execute_kpi", SemanticAction.EXECUTE, "kpi"),
    ],
)
def test_denied_semantic_actions_make_zero_operation_provider_calls(
    method: str,
    action: SemanticAction,
    resource_type: str,
) -> None:
    authorization = SyntheticAuthorization(allowed=False)
    operations = SyntheticOperations()
    api = service(authorization=authorization, operations=operations)
    arguments_by_method = {
        "read_model": {"scope": SCOPE, "model_id": "sales-model-v3"},
        "read_kpi": {"scope": SCOPE, "kpi_id": "kpi.revenue", "version": 1},
        "define_model": {"scope": SCOPE, "model": sample_model()},
        "define_kpi": {"scope": SCOPE, "definition": sample_kpi()},
        "execute_kpi": {"scope": SCOPE, "kpi_id": "kpi.revenue", "version": 1},
    }

    with pytest.raises(SemanticApiDenied):
        asyncio.run(getattr(api, method)(**arguments_by_method[method]))

    assert authorization.calls == [(resource_type, "sales-model-v3" if method.endswith("model") else "kpi.revenue", action)]
    assert operations.calls == []


def test_mismatched_owner_metadata_fails_before_definition_provider_call() -> None:
    authorization = SyntheticAuthorization()
    operations = SyntheticOperations()
    mismatched = sample_kpi().model_copy(
        update={"owner": KpiOwner(kind=KpiOwnerKind.TENANT, owner_id="other-tenant")}
    )

    with pytest.raises(SemanticApiDenied):
        asyncio.run(
            service(authorization=authorization, operations=operations).define_kpi(
                scope=SCOPE, definition=mismatched
            )
        )

    assert authorization.calls == [("kpi", "kpi.revenue", SemanticAction.DEFINE)]
    assert operations.calls == []


@pytest.mark.parametrize("denial_mode", ["policy_outage", "non_boolean_allow"])
def test_authorization_failure_or_malformed_allow_fails_closed_before_provider_call(
    denial_mode: str,
) -> None:
    authorization = SyntheticAuthorization(
        allowed="yes" if denial_mode == "non_boolean_allow" else True,
        raises=denial_mode == "policy_outage",
    )
    operations = SyntheticOperations()

    with pytest.raises(SemanticApiDenied):
        asyncio.run(
            service(authorization=authorization, operations=operations).execute_kpi(
                scope=SCOPE, kpi_id="kpi.revenue", version=1
            )
        )

    assert operations.calls == []


def test_invalid_scope_fails_before_authorization_and_operation_providers() -> None:
    authorization = SyntheticAuthorization()
    operations = SyntheticOperations()

    with pytest.raises(SemanticApiDenied):
        asyncio.run(
            service(authorization=authorization, operations=operations).read_kpi(
                scope=object(), kpi_id="kpi.revenue", version=1  # type: ignore[arg-type]
            )
        )

    assert authorization.calls == []
    assert operations.calls == []
