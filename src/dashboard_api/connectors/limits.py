"""Hard, configurable ceilings shared by every source connector."""

from pydantic import BaseModel, ConfigDict, Field


class ConnectorLimits(BaseModel):
    """Per-operation limits; values may be lowered but never raised over ceilings."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    deadline_seconds: float = Field(default=10.0, gt=0, le=10.0)
    max_rows: int = Field(default=10_000, gt=0, le=10_000)
    max_result_bytes: int = Field(default=10 * 1024 * 1024, gt=0, le=10 * 1024 * 1024)
    page_size: int = Field(default=1_000, gt=0, le=1_000)


def validate_connector_limits(limits: ConnectorLimits) -> ConnectorLimits:
    """Return a fresh, validated limits value, rejecting forged model instances.

    Pydantic's ``model_construct`` can bypass field validation. Revalidating
    the values at the adapter boundary prevents a caller from using that
    escape hatch to raise the inherited operation ceilings.
    """

    if type(limits) is not ConnectorLimits:
        raise ValueError("connector limits must use the validated contract")
    if (
        type(limits.deadline_seconds) not in (int, float)
        or type(limits.max_rows) is not int
        or type(limits.max_result_bytes) is not int
        or type(limits.page_size) is not int
    ):
        raise ValueError("connector limits contain invalid types")
    try:
        return ConnectorLimits.model_validate(
            {
                "deadline_seconds": limits.deadline_seconds,
                "max_rows": limits.max_rows,
                "max_result_bytes": limits.max_result_bytes,
                "page_size": limits.page_size,
            },
            strict=True,
        )
    except (TypeError, ValueError):
        raise ValueError("connector limits exceed the operation ceiling") from None


class PoolConfig(BaseModel):
    """Bounded pool and concurrency settings for an eventual adapter runtime."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    max_concurrency: int = Field(default=8, ge=1, le=32)
    pool_size: int = Field(default=4, ge=1, le=16)
    max_overflow: int = Field(default=0, ge=0, le=16)
    acquire_timeout_seconds: float = Field(default=2.0, gt=0, le=10.0)
