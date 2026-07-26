# Storage Providers & Lifecycle Policies

This document details the pluggable storage engine interfaces, bucket validations, and data lifecycle rules.

## 1. Storage Interface Contract

The storage platform abstracts S3-compatible endpoints:

```python
class IStorageProvider(ABC):
    @abstractmethod
    def upload_file(self, bucket: str, key: str, data: bytes, mime_type: str) -> str:
        pass

    @abstractmethod
    def generate_presigned_url(self, bucket: str, key: str, expires_in: int) -> str:
        pass

    @abstractmethod
    def delete_file(self, bucket: str, key: str) -> bool:
        pass
```

## 2. Supported Adapters

*   **AWS S3**: Primary cloud storage for production.
*   **Google Cloud Storage**: Alternative cloud storage.
*   **Azure Blob Storage**: Enterprise storage container.
*   **MinIO**: Local S3-compatible container used for testing and dev.
*   **Cloudflare R2**: Zero egress fee document bucket hosting.

## 3. Data Lifecycle & Retention Policies
*   **Student Documents**: Moved to cold storage (Glacier/Archive) after student graduates (triggered by graduation event).
*   **Log Files**: Deleted automatically after 90 days.
*   **Temp Uploads**: Cleaned up automatically after 24 hours.
