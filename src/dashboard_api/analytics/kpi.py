"""Immutable, engine-neutral definitions for versioned analytical KPIs."""

from __future__ import annotations

import math
import re
from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, model_validator

from dashboard_api.analytics.contracts import AggregateOperation, FilterOperator
from dashboard_api.analytics.semantic import SemanticScalarType

_OPAQUE_ID = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"
_MESSAGE_KEY = r"^[A-Za-z][A-Za-z0-9_.-]{0,127}$"
_FilterScalar = str | int | float | bool | Decimal | date | datetime


class _FrozenModel(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class KpiOwnerKind(StrEnum):
    SYSTEM = "system"
    TENANT = "tenant"
    USER = "user"


class KpiOwner(_FrozenModel):
    """Definition attribution metadata; this is not an authorization grant."""

    kind: KpiOwnerKind
    owner_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)


class KpiUnitKind(StrEnum):
    DIMENSIONLESS = "dimensionless"
    COUNT = "count"
    PERCENT = "percent"
    CURRENCY = "currency"
    DURATION = "duration"
    CUSTOM = "custom"


class KpiUnit(_FrozenModel):
    """Machine-readable unit; localized presentation belongs to consumers."""

    kind: KpiUnitKind
    code: str | None = None

    @model_validator(mode="after")
    def validate_code(self) -> KpiUnit:
        if self.kind is KpiUnitKind.CURRENCY:
            if self.code is None or not re.fullmatch(r"[A-Z]{3}", self.code):
                raise ValueError("currency unit requires a three-letter uppercase code")
        elif self.kind is KpiUnitKind.CUSTOM:
            if self.code is None or not re.fullmatch(_MESSAGE_KEY, self.code):
                raise ValueError("custom unit requires a stable unit key")
        elif self.code is not None:
            raise ValueError("only currency and custom units accept a code")
        return self


class KpiFilter(_FrozenModel):
    """Typed, bounded default predicate over a stable semantic dimension ID."""

    dimension_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    value_type: SemanticScalarType
    operator: FilterOperator
    value: _FilterScalar | tuple[_FilterScalar, ...] | None = None

    @model_validator(mode="before")
    @classmethod
    def decode_json_scalar(cls, data: object, info: ValidationInfo) -> object:
        """Resolve JSON wire scalars by the declared type, not union ordering.

        Python-mode domain construction remains strict. Dates and timestamps
        use ISO wire strings; decimals accept finite JSON numbers or exact
        decimal strings (including the canonical serialized Decimal form).
        """
        if info.mode != "json" or not isinstance(data, dict):
            return data
        kind = data.get("value_type")
        value = data.get("value")
        if value is None:
            return data
        if kind not in ("date", "datetime", "decimal"):
            # JSON arrays reach this before-validator as lists. Preserve the
            # strict Python tuple contract without coercing scalar elements.
            return {**data, "value": tuple(value)} if isinstance(value, list) else data

        def decode(item: object) -> object:
            if kind == "date":
                if type(item) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", item):
                    raise ValueError("date filter requires an ISO date string")
                return date.fromisoformat(item)
            if kind == "datetime":
                if type(item) is not str or not re.fullmatch(
                    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})", item
                ):
                    raise ValueError("datetime filter requires an ISO timestamp with offset")
                return datetime.fromisoformat(item.replace("Z", "+00:00"))
            if type(item) not in (str, int, float) or not re.fullmatch(
                r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?", str(item)
            ):
                raise ValueError("decimal filter requires a finite decimal number")
            number = Decimal(str(item))
            if not number.is_finite():
                raise ValueError("decimal filter requires a finite decimal number")
            return number

        try:
            decoded = tuple(decode(item) for item in value) if isinstance(value, (list, tuple)) else decode(value)
        except (ValueError, ArithmeticError):
            raise ValueError("invalid typed KPI filter value") from None
        return {**data, "value": decoded}

    @model_validator(mode="after")
    def validate_typed_value(self) -> KpiFilter:
        if self.operator in {FilterOperator.IS_NULL, FilterOperator.IS_NOT_NULL}:
            if self.value is not None:
                raise ValueError("null-check KPI filters take no value")
            return self

        if self.value is None:
            raise ValueError("KPI filter requires a value")
        if self.operator in {FilterOperator.IN, FilterOperator.NOT_IN}:
            if not isinstance(self.value, tuple) or not self.value:
                raise ValueError("membership KPI filters require a non-empty tuple")
            values = self.value
        else:
            if isinstance(self.value, tuple):
                raise ValueError("scalar KPI filter operator requires one value")
            values = (self.value,)

        if self.value_type is SemanticScalarType.DATE:
            valid = all(type(item) is date for item in values)
        elif self.value_type is SemanticScalarType.DATETIME:
            valid = all(
                type(item) is datetime
                and item.tzinfo is not None
                and item.utcoffset() is not None
                for item in values
            )
        elif self.value_type is SemanticScalarType.TEXT:
            valid = all(type(item) is str for item in values)
        elif self.value_type is SemanticScalarType.BOOLEAN:
            valid = all(type(item) is bool for item in values)
        elif self.value_type is SemanticScalarType.INTEGER:
            valid = all(type(item) is int for item in values)
        elif self.value_type is SemanticScalarType.DECIMAL:
            valid = all(
                type(item) in {int, float, Decimal}
                and (not isinstance(item, float) or math.isfinite(item))
                and (not isinstance(item, Decimal) or item.is_finite())
                for item in values
            )
        else:
            valid = False
        if not valid:
            raise ValueError("KPI filter value does not match its declared scalar type")
        return self


class KpiCompatibilityPolicy(StrEnum):
    INITIAL = "initial"
    COMPATIBLE = "compatible"
    BREAKING = "breaking"


class KpiDefinition(_FrozenModel):
    """One immutable KPI revision; changes create a new numbered revision."""

    kpi_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    version: int = Field(ge=1)
    semantic_model_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    semantic_model_revision: int = Field(ge=1)
    label_key: str = Field(min_length=1, max_length=128, pattern=_MESSAGE_KEY)
    description_key: str | None = Field(default=None, pattern=_MESSAGE_KEY)
    owner: KpiOwner
    measure_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    aggregation: AggregateOperation
    unit: KpiUnit
    filters: tuple[KpiFilter, ...] = ()
    compatibility_policy: KpiCompatibilityPolicy
    compatible_with_versions: tuple[int, ...] = ()

    @model_validator(mode="after")
    def validate_version_policy(self) -> KpiDefinition:
        if len(self.filters) != len({item.dimension_id for item in self.filters}):
            raise ValueError("KPI filters must use unique semantic dimensions")
        if len(self.compatible_with_versions) != len(set(self.compatible_with_versions)):
            raise ValueError("compatible version references must be unique")
        if any(version < 1 or version >= self.version for version in self.compatible_with_versions):
            raise ValueError("compatible versions must refer to earlier positive versions")
        if self.version == 1:
            if self.compatibility_policy is not KpiCompatibilityPolicy.INITIAL:
                raise ValueError("version 1 must use the initial compatibility policy")
            if self.compatible_with_versions:
                raise ValueError("initial KPI version cannot reference prior versions")
        elif self.compatibility_policy is KpiCompatibilityPolicy.INITIAL:
            raise ValueError("versions after 1 require a compatible or breaking policy")
        elif self.compatibility_policy is KpiCompatibilityPolicy.COMPATIBLE:
            if not self.compatible_with_versions:
                raise ValueError("compatible policy must name prior compatible versions")
        elif self.compatible_with_versions:
            raise ValueError("breaking policy cannot claim compatible prior versions")
        return self


class KpiDefinitionCatalog(_FrozenModel):
    """Immutable collection validating revision references and compatibility claims."""

    definitions: tuple[KpiDefinition, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_catalog(self) -> KpiDefinitionCatalog:
        by_key: dict[tuple[str, int], KpiDefinition] = {}
        for definition in self.definitions:
            key = (definition.kpi_id, definition.version)
            if key in by_key:
                raise ValueError("KPI version must be unique in a catalog")
            by_key[key] = definition

        for definition in self.definitions:
            for prior_version in definition.compatible_with_versions:
                prior = by_key.get((definition.kpi_id, prior_version))
                if prior is None:
                    raise ValueError("compatible version must exist in the same KPI catalog")
                if self._compatibility_signature(definition) != self._compatibility_signature(prior):
                    raise ValueError("compatible versions must preserve owner and KPI semantics")
        return self

    @staticmethod
    def _compatibility_signature(definition: KpiDefinition) -> tuple[object, ...]:
        return (
            definition.owner,
            definition.semantic_model_id,
            definition.semantic_model_revision,
            definition.measure_id,
            definition.aggregation,
            definition.unit,
            definition.filters,
        )
