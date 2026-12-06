"""Engine-neutral consistency checks between KPI and semantic revisions."""

from __future__ import annotations

from enum import StrEnum

from dashboard_api.analytics.kpi import KpiDefinition
from dashboard_api.analytics.semantic import SemanticModel


class KpiCompatibilityCode(StrEnum):
    MODEL_CONTEXT_MISMATCH = "KPI_SEMANTIC_MODEL_CONTEXT_MISMATCH"
    MEASURE_NOT_FOUND = "KPI_SEMANTIC_MEASURE_NOT_FOUND"
    AGGREGATION_MISMATCH = "KPI_SEMANTIC_AGGREGATION_MISMATCH"
    DIMENSION_NOT_FOUND = "KPI_SEMANTIC_DIMENSION_NOT_FOUND"
    FILTER_TYPE_MISMATCH = "KPI_SEMANTIC_FILTER_TYPE_MISMATCH"


class KpiSemanticCompatibilityError(ValueError):
    """Stable failure code for a KPI reference that does not fit its model.

    The exception intentionally carries no labels, backend details, tenant
    metadata or source-column information. Callers may map ``code`` to their
    stable public API error contract.
    """

    def __init__(self, code: KpiCompatibilityCode) -> None:
        self.code = code
        super().__init__(code.value)


def validate_kpi_compatibility(
    *,
    definition: KpiDefinition,
    model: SemanticModel,
    model_revision: int,
) -> None:
    """Require exact semantic context and valid measure/filter references.

    The supplied ``model`` must already have been fetched from the
    tenant-scoped, authorized semantic API. This pure validator verifies its
    stable identity and revision, then checks each KPI semantic reference.
    It performs no I/O and never selects or invokes an analytical engine.
    """

    if (
        not isinstance(model, SemanticModel)
        or type(model_revision) is not int
        or model_revision < 1
        or definition.semantic_model_id != model.model_id
        or definition.semantic_model_revision != model_revision
        or model.revision != model_revision
    ):
        raise KpiSemanticCompatibilityError(KpiCompatibilityCode.MODEL_CONTEXT_MISMATCH)

    measures = {
        measure.measure_id: measure
        for entity in model.entities
        for measure in entity.measures
    }
    measure = measures.get(definition.measure_id)
    if measure is None:
        raise KpiSemanticCompatibilityError(KpiCompatibilityCode.MEASURE_NOT_FOUND)
    if measure.operation is not definition.aggregation:
        raise KpiSemanticCompatibilityError(KpiCompatibilityCode.AGGREGATION_MISMATCH)

    dimensions = {
        dimension.dimension_id: dimension
        for entity in model.entities
        for dimension in entity.dimensions
    }
    for filter_definition in definition.filters:
        dimension = dimensions.get(filter_definition.dimension_id)
        if dimension is None:
            raise KpiSemanticCompatibilityError(KpiCompatibilityCode.DIMENSION_NOT_FOUND)
        if dimension.data_type.kind is not filter_definition.value_type:
            raise KpiSemanticCompatibilityError(KpiCompatibilityCode.FILTER_TYPE_MISMATCH)
