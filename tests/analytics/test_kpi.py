"""Synthetic tests for immutable/versioned KPI definitions (not executed)."""

from datetime import date, datetime, timezone
from decimal import Decimal
import json

import pytest
from pydantic import ValidationError

from dashboard_api.analytics.contracts import AggregateOperation, FilterOperator
from dashboard_api.analytics.kpi import (
    KpiCompatibilityPolicy,
    KpiDefinition,
    KpiDefinitionCatalog,
    KpiFilter,
    KpiOwner,
    KpiOwnerKind,
    KpiUnit,
    KpiUnitKind,
)
from dashboard_api.analytics.semantic import SemanticScalarType


def owner(*, kind: KpiOwnerKind = KpiOwnerKind.TENANT, owner_id: str = "tenant-a") -> KpiOwner:
    return KpiOwner(kind=kind, owner_id=owner_id)


def definition(
    *,
    version: int = 1,
    policy: KpiCompatibilityPolicy = KpiCompatibilityPolicy.INITIAL,
    compatible_with: tuple[int, ...] = (),
    owner_metadata: KpiOwner | None = None,
    measure_id: str = "measure.revenue",
    unit: KpiUnit | None = None,
    filters: tuple[KpiFilter, ...] = (),
) -> KpiDefinition:
    return KpiDefinition(
        kpi_id="kpi.revenue",
        version=version,
        semantic_model_id="sales-model",
        semantic_model_revision=1,
        label_key="kpi.revenue",
        description_key="kpi.revenueDescription",
        owner=owner_metadata or owner(),
        measure_id=measure_id,
        aggregation=AggregateOperation.SUM,
        unit=unit or KpiUnit(kind=KpiUnitKind.CURRENCY, code="USD"),
        filters=filters,
        compatibility_policy=policy,
        compatible_with_versions=compatible_with,
    )


def test_kpi_definition_is_typed_immutable_and_localization_ready() -> None:
    current = definition()

    assert current.label_key == "kpi.revenue"
    assert current.unit.code == "USD"
    assert current.version == 1
    with pytest.raises(ValidationError, match="frozen_instance"):
        current.version = 2  # type: ignore[misc]


def test_typed_filters_accept_well_typed_values_and_null_predicates() -> None:
    assert KpiFilter(
        dimension_id="dimension.region",
        value_type=SemanticScalarType.TEXT,
        operator=FilterOperator.IN,
        value=("north", "south"),
    ).value == ("north", "south")
    assert KpiFilter(
        dimension_id="dimension.createdOn",
        value_type=SemanticScalarType.DATE,
        operator=FilterOperator.GTE,
        value=date(2026, 1, 1),
    ).value == date(2026, 1, 1)
    assert KpiFilter(
        dimension_id="dimension.deletedAt",
        value_type=SemanticScalarType.DATETIME,
        operator=FilterOperator.IS_NULL,
    ).value is None
    exact_decimal = Decimal("1234567890.1234567890123456789")
    decimal_filter = KpiFilter(
        dimension_id="dimension.amount",
        value_type=SemanticScalarType.DECIMAL,
        operator=FilterOperator.EQ,
        value=exact_decimal,
    )
    assert type(decimal_filter.value) is Decimal
    assert decimal_filter.value.as_tuple() == exact_decimal.as_tuple()


@pytest.mark.parametrize(
    ("value_type", "operator", "value"),
    [
        (SemanticScalarType.TEXT, FilterOperator.EQ, 7),
        (SemanticScalarType.BOOLEAN, FilterOperator.EQ, 1),
        (SemanticScalarType.INTEGER, FilterOperator.EQ, True),
        (SemanticScalarType.DATE, FilterOperator.EQ, datetime(2026, 1, 1)),
        (SemanticScalarType.DATETIME, FilterOperator.EQ, datetime(2026, 1, 1)),
        (SemanticScalarType.DECIMAL, FilterOperator.EQ, 0.1),
        (SemanticScalarType.DECIMAL, FilterOperator.EQ, 1),
        (SemanticScalarType.TEXT, FilterOperator.IN, ()),
        (SemanticScalarType.TEXT, FilterOperator.IS_NULL, "unexpected"),
        (SemanticScalarType.TEXT, FilterOperator.EQ, ("multiple", "values")),
    ],
)
def test_typed_filters_reject_mismatched_or_malformed_values(
    value_type: SemanticScalarType,
    operator: FilterOperator,
    value: object,
) -> None:
    with pytest.raises(ValidationError):
        KpiFilter(
            dimension_id="dimension.key",
            value_type=value_type,
            operator=operator,
            value=value,  # type: ignore[arg-type]
        )


def test_unit_codes_are_required_only_for_currency_and_custom_units() -> None:
    assert KpiUnit(kind=KpiUnitKind.CURRENCY, code="EUR").kind is KpiUnitKind.CURRENCY
    assert KpiUnit(kind=KpiUnitKind.CUSTOM, code="unit.ordersPerHour").code == "unit.ordersPerHour"
    with pytest.raises(ValidationError, match="three-letter uppercase"):
        KpiUnit(kind=KpiUnitKind.CURRENCY, code="usd")
    with pytest.raises(ValidationError, match="only currency and custom"):
        KpiUnit(kind=KpiUnitKind.PERCENT, code="%")


def test_catalog_accepts_explicit_compatible_revision_without_mutating_prior() -> None:
    first = definition()
    second = definition(
        version=2,
        policy=KpiCompatibilityPolicy.COMPATIBLE,
        compatible_with=(1,),
    )

    catalog = KpiDefinitionCatalog(definitions=(first, second))

    assert catalog.definitions[0].version == 1
    assert catalog.definitions[1].compatible_with_versions == (1,)
    assert catalog.definitions[0] == first


def test_compatible_revision_cannot_change_semantics_or_owner() -> None:
    first = definition()
    changed_measure = definition(
        version=2,
        policy=KpiCompatibilityPolicy.COMPATIBLE,
        compatible_with=(1,),
        measure_id="measure.netRevenue",
    )
    changed_owner = definition(
        version=2,
        policy=KpiCompatibilityPolicy.COMPATIBLE,
        compatible_with=(1,),
        owner_metadata=owner(owner_id="tenant-b"),
    )
    changed_model = definition(
        version=2,
        policy=KpiCompatibilityPolicy.COMPATIBLE,
        compatible_with=(1,),
    ).model_copy(update={"semantic_model_revision": 2})
    changed_model_id = definition(
        version=2,
        policy=KpiCompatibilityPolicy.COMPATIBLE,
        compatible_with=(1,),
    ).model_copy(update={"semantic_model_id": "another-model"})

    for candidate in (changed_measure, changed_owner, changed_model, changed_model_id):
        with pytest.raises(ValidationError, match="preserve owner and KPI semantics"):
            KpiDefinitionCatalog(definitions=(first, candidate))


def test_catalog_rejects_duplicate_and_missing_revision_references() -> None:
    first = definition()
    duplicate = definition()
    missing_reference = definition(
        version=3,
        policy=KpiCompatibilityPolicy.COMPATIBLE,
        compatible_with=(2,),
    )

    with pytest.raises(ValidationError, match="must be unique in a catalog"):
        KpiDefinitionCatalog(definitions=(first, duplicate))
    with pytest.raises(ValidationError, match="must exist in the same KPI catalog"):
        KpiDefinitionCatalog(definitions=(first, missing_reference))


def test_breaking_revision_is_explicit_and_cannot_claim_compatibility() -> None:
    first = definition()
    breaking = definition(
        version=2,
        policy=KpiCompatibilityPolicy.BREAKING,
        measure_id="measure.netRevenue",
    )
    assert len(KpiDefinitionCatalog(definitions=(first, breaking)).definitions) == 2

    with pytest.raises(ValidationError, match="cannot claim compatible"):
        definition(
            version=2,
            policy=KpiCompatibilityPolicy.BREAKING,
            compatible_with=(1,),
        )


def test_kpi_models_reject_unmodeled_owner_or_engine_payload_fields() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        KpiOwner(kind=KpiOwnerKind.TENANT, owner_id="tenant-a", access_granted=True)

    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        KpiDefinition(
            **definition().model_dump(),
            sql_expression="SUM(amount)",
        )


@pytest.mark.parametrize(
    ("kind", "wire", "expected", "expected_type"),
    [
        ("date", "2026-01-01", date(2026, 1, 1), date),
        ("datetime", "2026-01-01T00:00:00Z", datetime(2026, 1, 1, tzinfo=timezone.utc), datetime),
        ("decimal", "0.1234567890123456789", Decimal("0.1234567890123456789"), Decimal),
        ("text", "2026-01-01", "2026-01-01", str),
    ],
)
def test_json_filter_uses_declared_scalar_type(kind, wire, expected, expected_type):
    item = KpiFilter.model_validate_json(json.dumps({
        "dimension_id": "dimension.key", "value_type": kind, "operator": "eq", "value": wire
    }))
    assert type(item.value) is expected_type
    assert item.value == expected
    assert KpiFilter.model_validate_json(item.model_dump_json()) == item
    membership = KpiFilter.model_validate_json(json.dumps({
        "dimension_id": "dimension.key", "value_type": kind, "operator": "in", "value": [wire, wire]
    }))
    assert type(membership.value) is tuple
    assert all(type(value) is expected_type and value == expected for value in membership.value)


def test_python_mode_does_not_coerce_date_strings():
    with pytest.raises(ValidationError):
        KpiFilter(dimension_id="dimension.date", value_type=SemanticScalarType.DATE,
                  operator=FilterOperator.EQ, value="2026-01-01")
