from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class DocumentResponse(BaseModel):
    id: str
    tenant_id: str
    file_key: str
    file_name: str
    mime_type: str
    size_bytes: int
    verification_status: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class DocumentMetadataUpdate(BaseModel):
    verification_status: str

class DocumentPreviewResponse(BaseModel):
    url: str
