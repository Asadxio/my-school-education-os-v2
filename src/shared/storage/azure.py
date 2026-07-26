"""
Azure Blob Storage Provider for Education OS.
Requires: azure-storage-blob
"""
from __future__ import annotations

import hashlib
import logging
import time
import uuid
from typing import Any, Dict, Optional

from src.shared.storage.provider import StorageProvider

logger = logging.getLogger(__name__)


class AzureBlobStorageProvider(StorageProvider):
    def __init__(self, connection_string: str, container_name: str):
        from azure.storage.blob import BlobServiceClient
        self.container_name = container_name
        self._service = BlobServiceClient.from_connection_string(connection_string)
        self._container = self._service.get_container_client(container_name)
        self._ensure_container()

    def _ensure_container(self) -> None:
        try:
            self._container.get_container_properties()
        except Exception:
            try:
                self._container.create_container()
                logger.info(f"Created Azure container: {self.container_name}")
            except Exception as exc:
                logger.warning(f"Could not create Azure container: {exc}")

    def upload(self, file_data: bytes, file_name: str, mime_type: str) -> str:
        file_key = f"{uuid.uuid4()}_{file_name}"
        blob = self._container.get_blob_client(file_key)
        blob.upload_blob(file_data, content_settings=__import__('azure.storage.blob', fromlist=['ContentSettings']).ContentSettings(content_type=mime_type))
        return file_key

    def download(self, file_key: str) -> bytes:
        blob = self._container.get_blob_client(file_key)
        return blob.download_blob().readall()

    def delete(self, file_key: str) -> bool:
        try:
            self._container.get_blob_client(file_key).delete_blob()
            return True
        except Exception as exc:
            logger.error(f"Azure delete failed: {exc}")
            return False

    def generate_preview(self, file_key: str, expires_in: int = 3600) -> str:
        from datetime import timedelta
        from azure.storage.blob import generate_blob_sas, BlobSasPermissions
        account = self._service.account_name
        key = self._service.credential.account_key
        sas = generate_blob_sas(
            account_name=account,
            container_name=self.container_name,
            blob_name=file_key,
            account_key=key,
            permission=BlobSasPermissions(read=True),
            expiry=__import__('datetime').datetime.utcnow() + timedelta(seconds=expires_in),
        )
        return f"https://{account}.blob.core.windows.net/{self.container_name}/{file_key}?{sas}"

    def get_metadata(self, file_key: str) -> Dict[str, Any]:
        props = self._container.get_blob_client(file_key).get_blob_properties()
        return {"size": props.size, "last_modified": str(props.last_modified), "content_type": props.content_settings.content_type}

    def validate_file(self, file_data: bytes, mime_type: str, max_size_mb: int = 10) -> bool:
        return len(file_data) <= max_size_mb * 1024 * 1024

    def calculate_checksum(self, file_data: bytes) -> str:
        return hashlib.sha256(file_data).hexdigest()

    def health(self) -> dict:
        start = time.monotonic()
        try:
            self._container.get_container_properties()
            latency_ms = (time.monotonic() - start) * 1000
            return {"status": "ok", "latency_ms": round(latency_ms, 2), "provider": "azure"}
        except Exception as exc:
            return {"status": "down", "error": str(exc), "provider": "azure"}

    def ready(self) -> bool:
        try:
            self._container.get_container_properties()
            return True
        except Exception:
            return False

    def capabilities(self) -> dict:
        return {"provider": "azure", "max_upload_size_mb": 5120, "supports_presigned_urls": True, "supports_streaming": True, "supports_multipart": True}
