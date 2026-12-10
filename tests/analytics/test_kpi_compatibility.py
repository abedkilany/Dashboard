"""Synthetic KPI/semantic revision compatibility cases; execution NOT_RUN."""

import pytest
from pydantic import ValidationError

from dashboard_api.analytics.contracts import AggregateOperation, FilterOperator
from dashboard_api.analytics.kpi import (
    KpiCompatibilityPolicy,
    KpiDefinition,
    KpiFilter,
    KpiOwner,
    KpiOwnerKind,
    KpiUnit,
    KpiUnitKind,
)
from dashboard_api.analytics.kpi_compatibility import (
    KpiCompatibilityCode,
    KpiSemanticCompatibilityError,
    validate_kpi_compatibility,
)
from dashboard_api.analytics.semantic import (
    SemanticDimension,
    SemanticEntity,
    SemanticMeasure,
    SemanticModel,
    SemanticScalarType,
    SemanticTypeDefinition,
)


def model(
    *,
    model_id: str = "sales-model",
    revision: int = 3,
    measure_id: str = "measure.revenue",
    aggregation: AggregateOperation = AggregateOperation.SUM,
    dimension_id: str = "dimension.region",
    dimension_type: SemanticScalarType = SemanticScalarType.TEXT,
) -> SemanticModel:
    return SemanticModel(
        model_id=model_id,
        revision=revision,
        label_key="model.sales",
        entities=(
            SemanticEntity(
                entity_id="sales",
                label_key="entity.sales",
                dimensions=(
                    SemanticDimension(
                        dimension_id=dimension_id,
                        label_key="dimension.region",
                        field_id="field.region",
                        data_type=SemanticTypeDefinition(kind=dimension_type),
                    ),
                ),
                measures=(
                    SemanticMeasure(
                        measure_id=measure_id,
                        label_key="measure.revenue",
                        field_id="field.revenue",
                        operation=aggregation,
                        result_type=SemanticTypeDefinition(
                            kind=SemanticScalarType.DECIMAL, precision=12, scale=2
                        ),
                    ),
                ),
            ),
        ),
    )


def definition(
    *,
    semantic_model_id: str = "sales-model",
    semantic_model_revision: int = 3,
    measure_id: str = "measure.revenue",
    aggregation: AggregateOperation = AggregateOperation.SUM,
    filters: tuple[KpiFilter, ...] = (),
) -> KpiDefinition:
    return KpiDefinition(
        kpi_id="kpi.revenue",
        version=1,
        semantic_model_id=semantic_model_id,
        semantic_model_revision=semantic_model_revision,
        label_key="kpi.revenue",
        owner=KpiOwner(kind=KpiOwnerKind.TENANT, owner_id="tenant-synthetic"),
        measure_id=measure_id,
        aggregation=aggregation,
        unit=KpiUnit(kind=KpiUnitKind.CURRENCY, code="USD"),
        filters=filters,
        compatibility_policy=KpiCompatibilityPolicy.INITIAL,
    )


def test_exact_model_revision_measure_aggregation_and_filter_types_are_accepted() -> None:
    kpi = definition(
        filters=(
            KpiFilter(
                dimension_id="dimension.region",
                value_type=SemanticScalarType.TEXT,
                operator=FilterOperator.EQ,
                value="north",
            ),
        )
    )

    assert validate_kpi_compatibility(
        definition=kpi, model=model(), model_revision=3
    ) is None


@pytest.mark.parametrize(
    ("kpi", "semantic_model", "requested_revision", "code"),
    [
        (
            definition(semantic_model_id="other-model"),
            model(),
            3,
            KpiCompatibilityCode.MODEL_CONTEXT_MISMATCH,
        ),
        (
            definition(semantic_model_revision=2),
            model(),
            3,
            KpiCompatibilityCode.MODEL_CONTEXT_MISMATCH,
        ),
        (
            definition(),
            model(revision=4),
            3,
            KpiCompatibilityCode.MODEL_CONTEXT_MISMATCH,
        ),
        (
            definition(measure_id="measure.unknown"),
            model(),
            3,
            KpiCompatibilityCode.MEASURE_NOT_FOUND,
        ),
        (
            definition(aggregation=AggregateOperation.AVERAGE),
            model(),
            3,
            KpiCompatibilityCode.AGGREGATION_MISMATCH,
        ),
        (
            definition(
                filters=(
                    KpiFilter(
                        dimension_id="dimension.unknown",
                        value_type=SemanticScalarType.TEXT,
                        operator=FilterOperator.EQ,
                        value="north",
                    ),
                )
            ),
            model(),
            3,
            KpiCompatibilityCode.DIMENSION_NOT_FOUND,
        ),
        (
            definition(
                filters=(
                    KpiFilter(
                        dimension_id="dimension.region",
                        value_type=SemanticScalarType.INTEGER,
                        operator=FilterOperator.EQ,
                        value=7,
                    ),
                )
            ),
            model(dimension_type=SemanticScalarType.TEXT),
            3,
            KpiCompatibilityCode.FILTER_TYPE_MISMATCH,
        ),
    ],
)
def test_missing_or_mismatched_semantic_references_fail_closed(
    kpi: KpiDefinition,
    semantic_model: SemanticModel,
    requested_revision: int,
    code: KpiCompatibilityCode,
) -> None:
    with pytest.raises(KpiSemanticCompatibilityError) as error:
        validate_kpi_compatibility(
            definition=kpi,
            model=semantic_model,
            model_revision=requested_revision,
        )

    assert error.value.code is code
    assert str(error.value) == code.value


def test_api_contract_requires_explicit_semantic_revision_reference() -> None:
    payload = definition().model_dump()
    del payload["semantic_model_id"]
    del payload["semantic_model_revision"]

    with pytest.raises(ValidationError):
        KpiDefinition.model_validate(payload)
