"""
Google Cloud Storage Provider for Education OS.
Requires: google-cloud-storage
"""
from __future__ import annotations

import hashlib
import json
import logging
import time
import uuid
from typing import Any, Dict, Optional

from src.shared.storage.provider import StorageProvider

logger = logging.getLogger(__name__)


class GCSStorageProvider(StorageProvider):
    def __init__(self, project: str, bucket_name: str, credentials_json: Optional[str] = None):
        from google.cloud import storage as gcs_storage
        from google.oauth2 import service_account

        if credentials_json:
            creds_dict = json.loads(credentials_json)
            credentials = service_account.Credentials.from_service_account_info(creds_dict)
            self._client = gcs_storage.Client(project=project, credentials=credentials)
        else:
            self._client = gcs_storage.Client(project=project)

        self.bucket_name = bucket_name
        self._bucket = self._client.bucket(bucket_name)
        if not self._bucket.exists():
            self._bucket = self._client.create_bucket(bucket_name)
            logger.info(f"Created GCS bucket: {bucket_name}")

    def upload(self, file_data: bytes, file_name: str, mime_type: str) -> str:
        file_key = f"{uuid.uuid4()}_{file_name}"
        blob = self._bucket.blob(file_key)
        blob.upload_from_string(file_data, content_type=mime_type)
        return file_key

    def download(self, file_key: str) -> bytes:
        return self._bucket.blob(file_key).download_as_bytes()

    def delete(self, file_key: str) -> bool:
        try:
            self._bucket.blob(file_key).delete()
            return True
        except Exception as exc:
            logger.error(f"GCS delete failed: {exc}")
            return False

    def generate_preview(self, file_key: str, expires_in: int = 3600) -> str:
        from datetime import timedelta
        blob = self._bucket.blob(file_key)
        return blob.generate_signed_url(expiration=timedelta(seconds=expires_in), method="GET")

    def get_metadata(self, file_key: str) -> Dict[str, Any]:
        blob = self._bucket.blob(file_key)
        blob.reload()
        return {"size": blob.size, "content_type": blob.content_type, "updated": str(blob.updated)}

    def validate_file(self, file_data: bytes, mime_type: str, max_size_mb: int = 10) -> bool:
        return len(file_data) <= max_size_mb * 1024 * 1024

    def calculate_checksum(self, file_data: bytes) -> str:
        return hashlib.sha256(file_data).hexdigest()

    def health(self) -> dict:
        start = time.monotonic()
        try:
            self._bucket.exists()
            latency_ms = (time.monotonic() - start) * 1000
            return {"status": "ok", "latency_ms": round(latency_ms, 2), "provider": "gcs"}
        except Exception as exc:
            return {"status": "down", "error": str(exc), "provider": "gcs"}

    def ready(self) -> bool:
        try:
            return bool(self._bucket.exists())
        except Exception:
            return False

    def capabilities(self) -> dict:
        return {"provider": "gcs", "max_upload_size_mb": 5120, "supports_presigned_urls": True, "supports_streaming": True, "supports_multipart": True}
