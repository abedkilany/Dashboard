"""Engine-neutral semantic model definitions.

These definitions describe business-facing meaning over stable analytical
field IDs. They deliberately contain no source column names, SQL, or engine
specific expression language; source mapping belongs in a separate layer.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator

from dashboard_api.analytics.contracts import AggregateOperation

_OPAQUE_ID = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"
_MESSAGE_KEY = r"^[A-Za-z][A-Za-z0-9_.-]{0,127}$"


class _Definition(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class SemanticScalarType(StrEnum):
    TEXT = "text"
    INTEGER = "integer"
    DECIMAL = "decimal"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"


class SemanticTypeDefinition(_Definition):
    """Scalar type plus presentation metadata expressed as a localization key."""

    kind: SemanticScalarType
    nullable: bool = True
    precision: int | None = Field(default=None, ge=1, le=38)
    scale: int | None = Field(default=None, ge=0, le=37)
    format_key: str | None = Field(default=None, pattern=_MESSAGE_KEY)

    @model_validator(mode="after")
    def validate_numeric_shape(self) -> SemanticTypeDefinition:
        if self.kind is SemanticScalarType.DECIMAL:
            if self.precision is None:
                raise ValueError("decimal type requires precision")
            if self.scale is not None and self.scale > self.precision:
                raise ValueError("decimal scale cannot exceed precision")
        elif self.precision is not None or self.scale is not None:
            raise ValueError("precision and scale apply only to decimal types")
        return self


class SemanticDimension(_Definition):
    """A groupable/filterable business attribute over an opaque field ID."""

    dimension_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    label_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)
    field_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    data_type: SemanticTypeDefinition


class SemanticMeasure(_Definition):
    """A typed aggregation over an opaque analytical field ID."""

    measure_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    label_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)
    field_id: str | None = Field(default=None, min_length=1, max_length=128, pattern=_OPAQUE_ID)
    operation: AggregateOperation
    result_type: SemanticTypeDefinition

    @model_validator(mode="after")
    def validate_aggregation_type(self) -> SemanticMeasure:
        if self.operation is AggregateOperation.COUNT:
            if self.result_type.kind is not SemanticScalarType.INTEGER:
                raise ValueError("count measure result type must be integer")
        else:
            if self.field_id is None:
                raise ValueError("non-count measure requires an analytical field ID")
            if self.operation in {AggregateOperation.SUM, AggregateOperation.AVERAGE}:
                if self.result_type.kind not in {
                    SemanticScalarType.INTEGER,
                    SemanticScalarType.DECIMAL,
                }:
                    raise ValueError("sum and average measures require numeric result types")
        return self


class SemanticEntity(_Definition):
    entity_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    label_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)
    dimensions: tuple[SemanticDimension, ...] = ()
    measures: tuple[SemanticMeasure, ...] = ()

    @model_validator(mode="after")
    def validate_unique_definitions(self) -> SemanticEntity:
        dimension_ids = [item.dimension_id for item in self.dimensions]
        measure_ids = [item.measure_id for item in self.measures]
        field_ids = [item.field_id for item in self.dimensions]
        field_ids.extend(item.field_id for item in self.measures if item.field_id is not None)
        if len(dimension_ids) != len(set(dimension_ids)):
            raise ValueError("dimension IDs must be unique within an entity")
        if len(measure_ids) != len(set(measure_ids)):
            raise ValueError("measure IDs must be unique within an entity")
        if set(dimension_ids) & set(measure_ids):
            raise ValueError("dimension and measure IDs must not collide")
        if len(field_ids) != len(set(field_ids)):
            raise ValueError("analytical field IDs must be unique within an entity")
        return self


class RelationshipCardinality(StrEnum):
    ONE_TO_ONE = "one_to_one"
    ONE_TO_MANY = "one_to_many"
    MANY_TO_ONE = "many_to_one"
    MANY_TO_MANY = "many_to_many"


class SemanticRelationship(_Definition):
    relationship_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    label_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)
    from_entity_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    from_dimension_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    to_entity_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    to_dimension_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    cardinality: RelationshipCardinality


class SemanticModel(_Definition):
    """One immutable revision of a semantic model and its definitions."""

    model_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    revision: int = Field(ge=1)
    label_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)
    entities: tuple[SemanticEntity, ...] = Field(min_length=1)
    relationships: tuple[SemanticRelationship, ...] = ()

    @model_validator(mode="after")
    def validate_relationships(self) -> SemanticModel:
        entities = {item.entity_id: item for item in self.entities}
        if len(entities) != len(self.entities):
            raise ValueError("entity IDs must be unique within a semantic model")

        dimensions: dict[tuple[str, str], SemanticDimension] = {}
        semantic_ids: set[str] = set()
        for entity in self.entities:
            for item in entity.dimensions:
                dimensions[(entity.entity_id, item.dimension_id)] = item
                semantic_ids.add(item.dimension_id)
            for item in entity.measures:
                semantic_ids.add(item.measure_id)
        if len(semantic_ids) != sum(len(e.dimensions) + len(e.measures) for e in self.entities):
            raise ValueError("semantic definition IDs must be unique across the model")

        relationship_ids: set[str] = set()
        pairs: set[tuple[str, str, str, str]] = set()
        for relationship in self.relationships:
            if relationship.relationship_id in relationship_ids:
                raise ValueError("relationship IDs must be unique within a semantic model")
            relationship_ids.add(relationship.relationship_id)
            pair = (
                relationship.from_entity_id,
                relationship.from_dimension_id,
                relationship.to_entity_id,
                relationship.to_dimension_id,
            )
            if pair in pairs:
                raise ValueError("duplicate semantic relationship")
            pairs.add(pair)
            from_dimension = dimensions.get((relationship.from_entity_id, relationship.from_dimension_id))
            to_dimension = dimensions.get((relationship.to_entity_id, relationship.to_dimension_id))
            if from_dimension is None or to_dimension is None:
                raise ValueError("relationship endpoints must reference existing entity dimensions")
            if from_dimension.data_type.kind is not to_dimension.data_type.kind:
                raise ValueError("relationship key dimensions must have compatible scalar types")
        return self
