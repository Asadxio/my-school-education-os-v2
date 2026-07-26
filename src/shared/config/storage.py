"""
Storage configuration sub-settings.
Provider selection: local | s3 | azure | gcs
"""
from typing import Literal, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class StorageSettings(BaseSettings):
    provider: Literal["local", "s3", "azure", "gcs"] = Field(default="local", alias="STORAGE_PROVIDER")
    bucket: str = Field(default="education-os", alias="STORAGE_BUCKET")
    region: str = Field(default="us-east-1", alias="STORAGE_REGION")
    endpoint_url: Optional[str] = Field(default=None, alias="STORAGE_ENDPOINT_URL")
    access_key: Optional[str] = Field(default=None, alias="STORAGE_ACCESS_KEY")
    secret_key: Optional[str] = Field(default=None, alias="STORAGE_SECRET_KEY")
    azure_connection_string: Optional[str] = Field(default=None, alias="AZURE_STORAGE_CONNECTION_STRING")
    azure_container: Optional[str] = Field(default=None, alias="AZURE_STORAGE_CONTAINER")
    gcs_project: Optional[str] = Field(default=None, alias="GCS_PROJECT")
    gcs_credentials_json: Optional[str] = Field(default=None, alias="GCS_CREDENTIALS_JSON")
    local_base_dir: str = Field(default="storage_data", alias="STORAGE_LOCAL_DIR")
    max_upload_size_mb: int = Field(default=100, alias="STORAGE_MAX_UPLOAD_MB")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )
