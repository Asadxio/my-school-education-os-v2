import os
import hashlib
import uuid
from typing import Dict, Any
from src.shared.storage.provider import StorageProvider

class LocalStorageProvider(StorageProvider):
    def __init__(self, base_dir: str = "storage_data"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)
        
    def upload(self, file_data: bytes, file_name: str, mime_type: str) -> str:
        file_key = f"{uuid.uuid4()}_{file_name}"
        file_path = os.path.join(self.base_dir, file_key)
        
        with open(file_path, "wb") as f:
            f.write(file_data)
            
        return file_key
        
    def download(self, file_key: str) -> bytes:
        file_path = os.path.join(self.base_dir, file_key)
        with open(file_path, "rb") as f:
            return f.read()
            
    def delete(self, file_key: str) -> bool:
        file_path = os.path.join(self.base_dir, file_key)
        if os.path.exists(file_path):
            os.remove(file_path)
            return True
        return False
        
    def generate_preview(self, file_key: str, expires_in: int = 3600) -> str:
        # In local storage, a preview URL is a local route
        return f"/api/v1/storage/preview/{file_key}"
        
    def get_metadata(self, file_key: str) -> Dict[str, Any]:
        file_path = os.path.join(self.base_dir, file_key)
        stat = os.stat(file_path)
        return {
            "size": stat.st_size,
            "created": stat.st_ctime
        }
        
    def validate_file(self, file_data: bytes, mime_type: str, max_size_mb: int = 10) -> bool:
        size_mb = len(file_data) / (1024 * 1024)
        if size_mb > max_size_mb:
            return False
        # Extended validation like magic numbers can be added here
        return True
        
    def calculate_checksum(self, file_data: bytes) -> str:
        return hashlib.sha256(file_data).hexdigest()

    def health(self) -> dict:
        import time
        start = time.monotonic()
        try:
            # Write and immediately delete a probe file
            probe_path = os.path.join(self.base_dir, ".health_probe")
            with open(probe_path, "w") as f:
                f.write("ok")
            os.remove(probe_path)
            latency_ms = (time.monotonic() - start) * 1000
            return {"status": "ok", "latency_ms": round(latency_ms, 2), "provider": "local"}
        except Exception as exc:
            return {"status": "down", "error": str(exc), "provider": "local"}

    def ready(self) -> bool:
        return os.path.isdir(self.base_dir) and os.access(self.base_dir, os.W_OK)

    def capabilities(self) -> dict:
        return {
            "provider": "local",
            "max_upload_size_mb": 1024,
            "supports_presigned_urls": False,
            "supports_streaming": False,
            "supports_multipart": False,
        }
