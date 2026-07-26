"""
S3-compatible Storage Provider for Education OS.

Works with:
  - AWS S3 (set STORAGE_ENDPOINT_URL to None or omit)
  - MinIO (set STORAGE_ENDPOINT_URL to MinIO server URL)
  - Any S3-compatible object store

Requires: boto3
"""
from __future__ import annotations

import hashlib
import logging
import time
import uuid
from typing import Any, Dict, Optional

from src.shared.storage.provider import StorageProvider

logger = logging.getLogger(__name__)


class S3StorageProvider(StorageProvider):
    """
    S3-compatible storage provider.
    Compatible with AWS S3 and MinIO via custom endpoint_url.
    """

    def __init__(
        self,
        bucket: str,
        region: str = "us-east-1",
        access_key: Optional[str] = None,
        secret_key: Optional[str] = None,
        endpoint_url: Optional[str] = None,
    ):
        import boto3
        from botocore.config import Config

        self.bucket = bucket
        self.region = region
        self.endpoint_url = endpoint_url

        session = boto3.session.Session()
        self._client = session.client(
            "s3",
            region_name=region,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            endpoint_url=endpoint_url,
            config=Config(retries={"max_attempts": 3, "mode": "adaptive"}),
        )
        # Ensure bucket exists
        self._ensure_bucket()

    def _ensure_bucket(self) -> None:
        try:
            self._client.head_bucket(Bucket=self.bucket)
        except Exception:
            try:
                if self.region == "us-east-1":
                    self._client.create_bucket(Bucket=self.bucket)
                else:
                    self._client.create_bucket(
                        Bucket=self.bucket,
                        CreateBucketConfiguration={"LocationConstraint": self.region},
                    )
                logger.info(f"Created S3 bucket: {self.bucket}")
            except Exception as exc:
                logger.warning(f"Could not create bucket '{self.bucket}': {exc}")

    def upload(self, file_data: bytes, file_name: str, mime_type: str) -> str:
        file_key = f"{uuid.uuid4()}_{file_name}"
        self._client.put_object(
            Bucket=self.bucket,
            Key=file_key,
            Body=file_data,
            ContentType=mime_type,
        )
        return file_key

    def download(self, file_key: str) -> bytes:
        response = self._client.get_object(Bucket=self.bucket, Key=file_key)
        return response["Body"].read()

    def delete(self, file_key: str) -> bool:
        try:
            self._client.delete_object(Bucket=self.bucket, Key=file_key)
            return True
        except Exception as exc:
            logger.error(f"S3 delete failed for '{file_key}': {exc}")
            return False

    def generate_preview(self, file_key: str, expires_in: int = 3600) -> str:
        return self._client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": file_key},
            ExpiresIn=expires_in,
        )

    def get_metadata(self, file_key: str) -> Dict[str, Any]:
        response = self._client.head_object(Bucket=self.bucket, Key=file_key)
        return {
            "size": response.get("ContentLength", 0),
            "content_type": response.get("ContentType", ""),
            "last_modified": str(response.get("LastModified", "")),
            "etag": response.get("ETag", ""),
        }

    def validate_file(self, file_data: bytes, mime_type: str, max_size_mb: int = 10) -> bool:
        return len(file_data) <= max_size_mb * 1024 * 1024

    def calculate_checksum(self, file_data: bytes) -> str:
        return hashlib.sha256(file_data).hexdigest()

    def health(self) -> dict:
        start = time.monotonic()
        try:
            self._client.head_bucket(Bucket=self.bucket)
            latency_ms = (time.monotonic() - start) * 1000
            return {"status": "ok", "latency_ms": round(latency_ms, 2), "provider": "s3", "bucket": self.bucket}
        except Exception as exc:
            return {"status": "down", "error": str(exc), "provider": "s3"}

    def ready(self) -> bool:
        try:
            self._client.head_bucket(Bucket=self.bucket)
            return True
        except Exception:
            return False

    def capabilities(self) -> dict:
        return {
            "provider": "s3",
            "max_upload_size_mb": 5120,
            "supports_presigned_urls": True,
            "supports_streaming": True,
            "supports_multipart": True,
        }
