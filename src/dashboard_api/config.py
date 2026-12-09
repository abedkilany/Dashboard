"""Validated, environment-backed API configuration."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Small non-secret configuration surface for the API shell."""

    model_config = SettingsConfigDict(
        env_prefix="APP_",
        extra="ignore",
        frozen=True,
    )

    environment: Literal["development", "test", "production"] = "development"
    service_name: str = Field(default="dashboard-api", min_length=1, max_length=64)
    metadata_database_url: SecretStr | None = None
    analytics_database_url: SecretStr | None = None
    source_secret_root: Path = Field(default=Path("/run/secrets/dashboard-sources"))

