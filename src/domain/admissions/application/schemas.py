from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from src.shared.domain.enums import AdmissionStatus, DocumentType, VerificationStatus

class PaginationParams(BaseModel):
    skip: int = Field(0, ge=0)
    limit: int = Field(100, ge=1, le=1000)

class ApplicantCreate(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    email: str
    phone: str = Field(..., min_length=5)
    date_of_birth: Optional[datetime] = None
    target_grade: str = Field(..., min_length=1)
    tenant_id: Optional[str] = None

class ApplicantUpdate(BaseModel):
    first_name: Optional[str] = Field(None, min_length=1)
    last_name: Optional[str] = Field(None, min_length=1)
    email: Optional[str] = None
    phone: Optional[str] = Field(None, min_length=5)
    date_of_birth: Optional[datetime] = None
    target_grade: Optional[str] = Field(None, min_length=1)

class ApplicantResponse(BaseModel):
    id: str
    tenant_id: str
    first_name: str
    last_name: str
    email: str
    phone: str
    date_of_birth: Optional[datetime]
    target_grade: str
    status: AdmissionStatus
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class ApplicantDocumentCreate(BaseModel):
    document_type: DocumentType
    storage_key: str
    mime_type: str
    size: int
    tenant_id: Optional[str] = None

class ApplicantDocumentUpdate(BaseModel):
    status: Optional[VerificationStatus] = None

class ApplicantDocumentResponse(BaseModel):
    id: str
    tenant_id: str
    document_type: DocumentType
    storage_key: str
    mime_type: str
    size: int
    status: VerificationStatus
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class ApproveApplicationDTO(BaseModel):
    admission_number: str
    section_id: Optional[str] = None
    program_name: Optional[str] = None

class RejectApplicationDTO(BaseModel):
    reason: Optional[str] = None

class WaitlistApplicationDTO(BaseModel):
    reason: Optional[str] = None

class VerifyDocumentsDTO(BaseModel):
    notes: Optional[str] = None
