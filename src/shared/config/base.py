"""
Education OS — Platform Application Settings.
Composes all sub-settings into a single cached singleton.
All values sourced from environment variables or .env file.
Secrets NEVER hardcoded.
"""
from __future__ import annotations
import os
from functools import lru_cache
from typing import Literal
from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.shared.config.database import DatabaseSettings
from src.shared.config.redis import RedisSettings
from src.shared.config.storage import StorageSettings
from src.shared.config.telemetry import TelemetrySettings
from src.shared.config.security import SecuritySettings


class AppSettings(BaseSettings):
    # Core
    environment: Literal["development", "testing", "staging", "production"] = "development"
    debug: bool = False
    app_version: str = "0.0.0"
    git_commit: str = "unknown"
    build_timestamp: str = "unknown"
    service_name: str = "education-os"

    # Sub-settings (composed)
    database: DatabaseSettings = DatabaseSettings()
    redis: RedisSettings = RedisSettings()
    storage: StorageSettings = StorageSettings()
    telemetry: TelemetrySettings = TelemetrySettings()
    security: SecuritySettings = SecuritySettings()

    @property
    def db_url(self) -> str:
        return self.database.url

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_requirements(self) -> "AppSettings":
        if self.environment == "production":
            if "sqlite" in self.database.url:
                raise ValueError("Production must not use SQLite. Set DATABASE_URL to a PostgreSQL connection string.")
            if not self.security.jwt_jwks_url:
                raise ValueError("Production requires JWT_JWKS_URL to be set.")
            if self.debug:
                raise ValueError("Production must not run with DEBUG=true.")
        return self


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """Return a cached singleton of AppSettings."""
    return AppSettings()
