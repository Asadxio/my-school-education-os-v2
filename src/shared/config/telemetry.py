"""
Telemetry / OpenTelemetry configuration sub-settings.
"""
from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class TelemetrySettings(BaseSettings):
    otlp_endpoint: str = Field(default="http://localhost:4317", alias="OTEL_EXPORTER_OTLP_ENDPOINT")
    service_name: str = Field(default="education-os", alias="OTEL_SERVICE_NAME")
    enabled: bool = Field(default=True, alias="OTEL_ENABLED")
    sampling_rate: float = Field(default=1.0, alias="OTEL_SAMPLING_RATE")
    insecure: bool = Field(default=True, alias="OTEL_INSECURE")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )
