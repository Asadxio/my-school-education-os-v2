"""
Storage Provider Factory for Education OS.

Resolves the correct StorageProvider implementation at startup
based on configuration. Provider implementations are imported lazily
to avoid pulling in optional cloud SDKs unnecessarily.
"""
from __future__ import annotations

import logging
from functools import lru_cache
from typing import Optional

from src.shared.storage.provider import StorageProvider

logger = logging.getLogger(__name__)


class StorageFactory:
    """Factory for resolving StorageProvider implementations."""

    @staticmethod
    def get_provider(provider: str = "local", **kwargs) -> StorageProvider:
        """
        Resolve and return the correct StorageProvider.

        Args:
            provider: One of 'local', 's3', 'azure', 'gcs'.
            **kwargs: Provider-specific constructor arguments.

        Raises:
            ValueError: If provider is unknown.
            ImportError: If optional SDK for cloud provider is not installed.
        """
        provider = provider.lower().strip()

        if provider == "local":
            from src.shared.storage.local import LocalStorageProvider
            base_dir = kwargs.get("local_base_dir", "storage_data")
            logger.info(f"Storage: LocalStorageProvider (base_dir={base_dir})")
            return LocalStorageProvider(base_dir=base_dir)

        if provider == "s3":
            try:
                from src.shared.storage.s3 import S3StorageProvider
            except ImportError:
                raise ImportError("boto3 is required for S3 storage. Install it with: pip install boto3")
            logger.info(f"Storage: S3StorageProvider (bucket={kwargs.get('bucket')})")
            return S3StorageProvider(
                bucket=kwargs["bucket"],
                region=kwargs.get("region", "us-east-1"),
                access_key=kwargs.get("access_key"),
                secret_key=kwargs.get("secret_key"),
                endpoint_url=kwargs.get("endpoint_url"),
            )

        if provider == "azure":
            try:
                from src.shared.storage.azure import AzureBlobStorageProvider
            except ImportError:
                raise ImportError(
                    "azure-storage-blob is required for Azure storage. "
                    "Install it with: pip install azure-storage-blob"
                )
            logger.info(f"Storage: AzureBlobStorageProvider (container={kwargs.get('azure_container')})")
            return AzureBlobStorageProvider(
                connection_string=kwargs["azure_connection_string"],
                container_name=kwargs["azure_container"],
            )

        if provider == "gcs":
            try:
                from src.shared.storage.gcs import GCSStorageProvider
            except ImportError:
                raise ImportError(
                    "google-cloud-storage is required for GCS storage. "
                    "Install it with: pip install google-cloud-storage"
                )
            logger.info(f"Storage: GCSStorageProvider (bucket={kwargs.get('bucket')})")
            return GCSStorageProvider(
                project=kwargs["gcs_project"],
                bucket_name=kwargs["bucket"],
                credentials_json=kwargs.get("gcs_credentials_json"),
            )

        raise ValueError(
            f"Unknown storage provider: '{provider}'. "
            f"Supported values: 'local', 's3', 'azure', 'gcs'."
        )

    @staticmethod
    def from_settings(settings=None) -> StorageProvider:
        """
        Create a StorageProvider from the platform StorageSettings.
        If settings is None, loads from the global config singleton.
        """
        if settings is None:
            from src.shared.config.storage import StorageSettings
            settings = StorageSettings()

        return StorageFactory.get_provider(
            provider=settings.provider,
            bucket=settings.bucket,
            region=settings.region,
            access_key=settings.access_key,
            secret_key=settings.secret_key,
            endpoint_url=settings.endpoint_url,
            local_base_dir=settings.local_base_dir,
            azure_connection_string=settings.azure_connection_string,
            azure_container=settings.azure_container,
            gcs_project=settings.gcs_project,
            gcs_credentials_json=settings.gcs_credentials_json,
        )
