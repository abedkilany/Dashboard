"""Synthetic tests for engine-neutral semantic definitions (not executed)."""

import pytest
from pydantic import ValidationError

from dashboard_api.analytics.contracts import AggregateOperation
from dashboard_api.analytics.semantic import (
    RelationshipCardinality,
    SemanticDimension,
    SemanticEntity,
    SemanticMeasure,
    SemanticModel,
    SemanticRelationship,
    SemanticScalarType,
    SemanticTypeDefinition,
)


def scalar(kind: SemanticScalarType, **overrides: object) -> SemanticTypeDefinition:
    values: dict[str, object] = {"kind": kind}
    if kind is SemanticScalarType.DECIMAL:
        values.update({"precision": 12, "scale": 2})
    values.update(overrides)
    return SemanticTypeDefinition(**values)


def model_fixture() -> SemanticModel:
    customers = SemanticEntity(
        entity_id="customer",
        label_key="entity.customer",
        dimensions=(
            SemanticDimension(
                dimension_id="customer.region",
                label_key="dimension.region",
                field_id="field-customer-region-v1",
                data_type=scalar(SemanticScalarType.TEXT, nullable=False),
            ),
        ),
        measures=(
            SemanticMeasure(
                measure_id="customer.count",
                label_key="measure.customerCount",
                operation=AggregateOperation.COUNT,
                result_type=scalar(SemanticScalarType.INTEGER, nullable=False),
            ),
        ),
    )
    orders = SemanticEntity(
        entity_id="order",
        label_key="entity.order",
        dimensions=(
            SemanticDimension(
                dimension_id="order.region",
                label_key="dimension.region",
                field_id="field-order-region-v3",
                data_type=scalar(SemanticScalarType.TEXT, nullable=False),
            ),
        ),
        measures=(
            SemanticMeasure(
                measure_id="order.revenue",
                label_key="measure.revenue",
                field_id="field-order-amount-v2",
                operation=AggregateOperation.SUM,
                result_type=scalar(SemanticScalarType.DECIMAL, nullable=False),
            ),
        ),
    )
    return SemanticModel(
        model_id="sales-overview-v1",
        revision=1,
        label_key="model.salesOverview",
        entities=(customers, orders),
        relationships=(
            SemanticRelationship(
                relationship_id="customer-order-region",
                label_key="relationship.customerOrders",
                from_entity_id="customer",
                from_dimension_id="customer.region",
                to_entity_id="order",
                to_dimension_id="order.region",
                cardinality=RelationshipCardinality.ONE_TO_MANY,
            ),
        ),
    )


def test_semantic_model_uses_localization_keys_and_stable_field_ids() -> None:
    definition = model_fixture()

    assert definition.entities[0].dimensions[0].label_key == "dimension.region"
    assert definition.revision == 1
    assert definition.entities[0].dimensions[0].field_id == "field-customer-region-v1"
    assert definition.entities[1].measures[0].operation is AggregateOperation.SUM
    assert definition.relationships[0].cardinality is RelationshipCardinality.ONE_TO_MANY

    relabeled = definition.model_copy(update={"label_key": "model.localizedSalesOverview"})
    assert relabeled.model_id == definition.model_id
    assert relabeled.entities[0].dimensions[0].field_id == definition.entities[0].dimensions[0].field_id


def test_semantic_model_revisions_are_positive_and_immutable() -> None:
    definition = model_fixture()

    with pytest.raises(ValidationError):
        SemanticModel.model_validate(definition.model_dump() | {"revision": 0})
    with pytest.raises(ValidationError, match="frozen_instance"):
        definition.revision = 2  # type: ignore[misc]


def test_semantic_model_rejects_unknown_or_mistyped_relationship_endpoint() -> None:
    values = model_fixture().model_dump()
    values["relationships"][0]["to_dimension_id"] = "order.unknown"

    with pytest.raises(ValidationError, match="existing entity dimensions"):
        SemanticModel.model_validate(values)


def test_semantic_model_rejects_incompatible_relationship_key_types() -> None:
    values = model_fixture().model_dump()
    values["entities"][1]["dimensions"][0]["data_type"]["kind"] = SemanticScalarType.INTEGER

    with pytest.raises(ValidationError, match="compatible scalar types"):
        SemanticModel.model_validate(values)


def test_semantic_model_rejects_duplicate_definition_ids_across_entities() -> None:
    values = model_fixture().model_dump()
    values["entities"][1]["dimensions"][0]["dimension_id"] = "customer.region"

    with pytest.raises(ValidationError, match="unique across the model"):
        SemanticModel.model_validate(values)


def test_measure_requires_field_except_for_count_and_numeric_sum_result() -> None:
    with pytest.raises(ValidationError, match="requires an analytical field ID"):
        SemanticMeasure(
            measure_id="order.revenue",
            label_key="measure.revenue",
            operation=AggregateOperation.SUM,
            result_type=scalar(SemanticScalarType.DECIMAL),
        )

    with pytest.raises(ValidationError, match="require numeric result types"):
        SemanticMeasure(
            measure_id="order.revenue",
            label_key="measure.revenue",
            field_id="field-order-amount-v2",
            operation=AggregateOperation.SUM,
            result_type=scalar(SemanticScalarType.TEXT),
        )


def test_semantic_definitions_reject_physical_source_column_labels() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        SemanticDimension(
            dimension_id="customer.region",
            label_key="dimension.region",
            field_id="field-customer-region-v1",
            data_type=scalar(SemanticScalarType.TEXT),
            source_column_label="region_name",
        )


def test_decimal_type_requires_valid_precision_and_scale() -> None:
    with pytest.raises(ValidationError, match="requires precision"):
        SemanticTypeDefinition(kind=SemanticScalarType.DECIMAL)

    with pytest.raises(ValidationError, match="cannot exceed precision"):
        scalar(SemanticScalarType.DECIMAL, scale=13)
