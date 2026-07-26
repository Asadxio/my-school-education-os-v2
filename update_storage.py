import os

storage_provider_content = """from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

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
"""

local_provider_content = """import os
import hashlib
import uuid
from typing import Dict, Any, Optional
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
"""

os.makedirs("src/shared/storage", exist_ok=True)
with open("src/shared/storage/provider.py", "w") as f:
    f.write(storage_provider_content)
with open("src/shared/storage/local.py", "w") as f:
    f.write(local_provider_content)
    
print("Storage providers generated successfully.")
