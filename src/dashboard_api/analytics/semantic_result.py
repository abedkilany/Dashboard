"""Engine-neutral semantic values with explicit state and result lineage.

This is an additive presentation contract. It keeps an actual scalar distinct
from missing, null, invalid and unavailable states, and carries the revisions
and timestamps needed to explain where the value came from and how fresh it is.
Its scalar field uses the shared tagged JSON boundary so Decimal/date/datetime
values retain their original types across DTO revalidation.
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from dashboard_api.analytics.contracts import AnalyticsScalar

_OPAQUE_ID = r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$"
_INVALID_CODE = r"^[a-z][a-z0-9_.-]{0,63}$"


class SemanticValueState(StrEnum):
    VALUE = "value"
    MISSING = "missing"
    NULL = "null"
    INVALID = "invalid"
    UNAVAILABLE = "unavailable"


class SemanticFreshness(StrEnum):
    CURRENT = "current"
    STALE = "stale"
    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"


class _Contract(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)


class SemanticProvenance(_Contract):
    """Stable identifiers and source observation metadata for one result."""

    model_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    model_revision: int = Field(ge=1)
    dataset_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    dataset_revision: int = Field(ge=0)
    source_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    source_revision: int = Field(ge=1)
    field_id: str = Field(min_length=1, max_length=128, pattern=_OPAQUE_ID)
    lineage_ids: tuple[str, ...] = Field(min_length=1)
    observed_at: datetime | None = None
    freshness_checked_at: datetime

    @field_validator("observed_at", "freshness_checked_at")
    @classmethod
    def timestamps_are_utc(cls, value: datetime | None) -> datetime | None:
        if value is not None and (
            value.tzinfo is None or value.utcoffset() != timezone.utc.utcoffset(value)
        ):
            raise ValueError("provenance timestamps must be timezone-aware UTC")
        return value

    @model_validator(mode="after")
    def valid_lineage(self) -> SemanticProvenance:
        if any(not re.fullmatch(_OPAQUE_ID, item) for item in self.lineage_ids):
            raise ValueError("lineage IDs must be opaque identifiers")
        if len(self.lineage_ids) != len(set(self.lineage_ids)):
            raise ValueError("lineage IDs must be unique")
        if self.observed_at is not None and self.observed_at > self.freshness_checked_at:
            raise ValueError("source observation cannot be newer than its freshness check")
        return self


class SemanticResult(_Contract):
    """One semantic value without collapsing non-values into numeric zero."""

    kpi_id: str | None = Field(default=None, min_length=1, max_length=128, pattern=_OPAQUE_ID)
    kpi_version: int | None = Field(default=None, ge=1)
    state: SemanticValueState
    value: AnalyticsScalar | None = None
    freshness: SemanticFreshness
    invalid_code: str | None = Field(default=None, pattern=_INVALID_CODE)
    provenance: SemanticProvenance

    @field_validator("value")
    @classmethod
    def finite_scalar(cls, value: AnalyticsScalar | None) -> AnalyticsScalar | None:
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("non-finite floating point values are unsupported")
        if isinstance(value, Decimal) and not value.is_finite():
            raise ValueError("non-finite decimal values are unsupported")
        return value

    @model_validator(mode="after")
    def validate_state(self) -> SemanticResult:
        if (self.kpi_id is None) != (self.kpi_version is None):
            raise ValueError("KPI result identity requires both ID and version")
        if self.state is SemanticValueState.VALUE:
            if self.value is None:
                raise ValueError("value state requires a scalar, including zero when applicable")
            if self.freshness is SemanticFreshness.UNAVAILABLE:
                raise ValueError("available value cannot have unavailable freshness")
            if self.invalid_code is not None:
                raise ValueError("value state cannot carry an invalid code")
        else:
            if self.value is not None:
                raise ValueError("non-value state cannot carry a scalar")
            if self.state is SemanticValueState.INVALID:
                if self.invalid_code is None:
                    raise ValueError("invalid state requires a stable invalid code")
            elif self.invalid_code is not None:
                raise ValueError("only invalid state can carry an invalid code")

        if self.state is SemanticValueState.UNAVAILABLE:
            if self.freshness is not SemanticFreshness.UNAVAILABLE:
                raise ValueError("unavailable state requires unavailable freshness")
        elif self.freshness is SemanticFreshness.UNAVAILABLE:
            raise ValueError("unavailable freshness requires unavailable state")

        if self.freshness is SemanticFreshness.STALE and self.provenance.observed_at is None:
            raise ValueError("stale result requires its source observation timestamp")
        if self.freshness is SemanticFreshness.CURRENT and self.provenance.observed_at is None:
            raise ValueError("current result requires its source observation timestamp")
        return self
