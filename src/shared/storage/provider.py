from abc import ABC, abstractmethod
from typing import Dict, Any

class StorageProvider(ABC):
    @abstractmethod
    def upload(self, file_data: bytes, file_name: str, mime_type: str) -> str:
        pass
        
    @abstractmethod
    def download(self, file_key: str) -> bytes:
        pass
        
    @abstractmethod
    def delete(self, file_key: str) -> bool:
        pass
        
    @abstractmethod
    def generate_preview(self, file_key: str, expires_in: int = 3600) -> str:
        pass
        
    @abstractmethod
    def get_metadata(self, file_key: str) -> Dict[str, Any]:
        pass
        
    @abstractmethod
    def validate_file(self, file_data: bytes, mime_type: str, max_size_mb: int = 10) -> bool:
        pass
        
    @abstractmethod
    def calculate_checksum(self, file_data: bytes) -> str:
        pass

    @abstractmethod
    def health(self) -> dict:
        """
        Return a health status dict.
        Example: {"status": "ok", "latency_ms": 12.3}
        Possible statuses: "ok", "degraded", "down"
        """

    @abstractmethod
    def ready(self) -> bool:
        """Return True if the provider is ready to accept requests."""

    @abstractmethod
    def capabilities(self) -> dict:
        """
        Return provider capability metadata.
        Example: {
            "provider": "s3",
            "max_upload_size_mb": 5120,
            "supports_presigned_urls": True,
            "supports_streaming": True,
            "supports_multipart": True,
        }
        """
