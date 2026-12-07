"""Synthetic semantic result state and lineage cases; authored, NOT_RUN."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from pydantic import ValidationError

from dashboard_api.analytics.semantic_result import (
    SemanticFreshness,
    SemanticProvenance,
    SemanticResult,
    SemanticValueState,
)


NOW = datetime(2026, 12, 5, 12, tzinfo=timezone.utc)


def provenance(**overrides: object) -> SemanticProvenance:
    values: dict[str, object] = {
        "model_id": "sales-model-v2",
        "model_revision": 2,
        "dataset_id": "sales-dataset",
        "dataset_revision": 4,
        "source_id": "orders-warehouse",
        "source_revision": 7,
        "field_id": "field-order-total-v3",
        "lineage_ids": ("lineage-order-total", "lineage-source-orders"),
        "observed_at": NOW - timedelta(minutes=5),
        "freshness_checked_at": NOW,
    }
    values.update(overrides)
    return SemanticProvenance(**values)


def test_zero_and_false_are_values_with_revisioned_provenance() -> None:
    zero = SemanticResult(
        state=SemanticValueState.VALUE,
        value=0,
        freshness=SemanticFreshness.CURRENT,
        provenance=provenance(),
    )
    false = SemanticResult(
        state=SemanticValueState.VALUE,
        value=False,
        freshness=SemanticFreshness.CURRENT,
        provenance=provenance(),
    )

    assert zero.value == 0 and zero.state is SemanticValueState.VALUE
    assert false.value is False and false.state is SemanticValueState.VALUE
    assert zero.provenance.dataset_revision == 4
    assert zero.provenance.source_revision == 7
    assert zero.provenance.lineage_ids == ("lineage-order-total", "lineage-source-orders")


@pytest.mark.parametrize(
    ("state", "freshness", "invalid_code"),
    [
        (SemanticValueState.MISSING, SemanticFreshness.CURRENT, None),
        (SemanticValueState.NULL, SemanticFreshness.CURRENT, None),
        (SemanticValueState.INVALID, SemanticFreshness.CURRENT, "invalid_decimal"),
        (SemanticValueState.UNAVAILABLE, SemanticFreshness.UNAVAILABLE, None),
    ],
)
def test_non_value_states_are_explicit_and_carry_no_scalar(
    state: SemanticValueState,
    freshness: SemanticFreshness,
    invalid_code: str | None,
) -> None:
    result = SemanticResult(
        state=state,
        freshness=freshness,
        invalid_code=invalid_code,
        provenance=provenance(),
    )

    assert result.value is None
    assert result.state is state


def test_stale_result_preserves_its_value_and_observation_time() -> None:
    observed_at = NOW - timedelta(days=2)
    result = SemanticResult(
        state=SemanticValueState.VALUE,
        value=0,
        freshness=SemanticFreshness.STALE,
        provenance=provenance(observed_at=observed_at),
    )

    assert result.value == 0
    assert result.freshness is SemanticFreshness.STALE
    assert result.provenance.observed_at == observed_at


@pytest.mark.parametrize(
    "values",
    [
        {"state": SemanticValueState.VALUE, "freshness": SemanticFreshness.CURRENT},
        {"state": SemanticValueState.MISSING, "value": 0, "freshness": SemanticFreshness.CURRENT},
        {"state": SemanticValueState.NULL, "value": False, "freshness": SemanticFreshness.CURRENT},
        {"state": SemanticValueState.INVALID, "freshness": SemanticFreshness.CURRENT},
        {"state": SemanticValueState.VALUE, "value": 0, "freshness": SemanticFreshness.UNAVAILABLE},
        {"state": SemanticValueState.UNAVAILABLE, "freshness": SemanticFreshness.CURRENT},
    ],
)
def test_inconsistent_state_value_or_freshness_is_rejected(values: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        SemanticResult(**values, provenance=provenance())


def test_stale_state_requires_known_observation_and_provenance_is_utc() -> None:
    with pytest.raises(ValidationError, match="observation timestamp"):
        SemanticResult(
            state=SemanticValueState.VALUE,
            value=3,
            freshness=SemanticFreshness.STALE,
            provenance=provenance(observed_at=None),
        )

    with pytest.raises(ValidationError, match="timezone-aware UTC"):
        provenance(freshness_checked_at=datetime(2026, 12, 5, 12))


def test_provenance_requires_valid_unique_lineage_ids() -> None:
    with pytest.raises(ValidationError, match="opaque identifiers"):
        provenance(lineage_ids=("valid-id", "source column label with spaces"))

    with pytest.raises(ValidationError, match="must be unique"):
        provenance(lineage_ids=("same-id", "same-id"))


def test_provenance_rejects_observation_newer_than_freshness_check() -> None:
    with pytest.raises(ValidationError, match="newer than its freshness check"):
        provenance(observed_at=NOW + timedelta(seconds=1))


@pytest.mark.parametrize(
    "value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
        Decimal("NaN"),
        Decimal("Infinity"),
        Decimal("-Infinity"),
    ],
)
def test_non_finite_numeric_values_are_rejected(value: float | Decimal) -> None:
    with pytest.raises(ValidationError, match=r"analytics (?:float|decimal) must be finite"):
        SemanticResult(
            state=SemanticValueState.VALUE,
            value=value,
            freshness=SemanticFreshness.CURRENT,
            provenance=provenance(),
        )
