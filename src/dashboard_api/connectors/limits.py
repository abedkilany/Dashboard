"""Hard, configurable ceilings shared by every source connector."""

from pydantic import BaseModel, ConfigDict, Field


class ConnectorLimits(BaseModel):
    """Per-operation limits; values may be lowered but never raised over ceilings."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    deadline_seconds: float = Field(default=10.0, gt=0, le=10.0)
    max_rows: int = Field(default=10_000, gt=0, le=10_000)
    max_result_bytes: int = Field(default=10 * 1024 * 1024, gt=0, le=10 * 1024 * 1024)
    page_size: int = Field(default=1_000, gt=0, le=1_000)


class PoolConfig(BaseModel):
    """Bounded pool and concurrency settings for an eventual adapter runtime."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    max_concurrency: int = Field(default=8, ge=1, le=32)
    pool_size: int = Field(default=4, ge=1, le=16)
    max_overflow: int = Field(default=0, ge=0, le=16)
    acquire_timeout_seconds: float = Field(default=2.0, gt=0, le=10.0)
