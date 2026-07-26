from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from src.shared.domain.enums import StudentStatus, Gender, DocumentType, VerificationStatus, GuardianRelationship

class PaginationParams(BaseModel):
    skip: int = Field(0, ge=0)
    limit: int = Field(100, ge=1, le=1000)

class StudentCreate(BaseModel):
    user_id: Optional[str] = None
    admission_number: Optional[str] = None
    roll_number: Optional[str] = None
    applicant_id: Optional[str] = None
    application_id: Optional[str] = None
    program_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    gender: Optional[Gender] = None
    category: Optional[str] = None
    religion: Optional[str] = None
    nationality: Optional[str] = None
    phone: Optional[str] = None
    house: Optional[str] = None
    section_id: Optional[str] = None
    status: Optional[StudentStatus] = StudentStatus.ACTIVE
    tenant_id: Optional[str] = None

class StudentUpdate(BaseModel):
    user_id: Optional[str] = None
    admission_number: Optional[str] = None
    roll_number: Optional[str] = None
    applicant_id: Optional[str] = None
    application_id: Optional[str] = None
    program_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    gender: Optional[Gender] = None
    category: Optional[str] = None
    religion: Optional[str] = None
    nationality: Optional[str] = None
    phone: Optional[str] = None
    house: Optional[str] = None
    section_id: Optional[str] = None
    status: Optional[StudentStatus] = None

class StudentResponse(BaseModel):
    id: str
    tenant_id: str
    user_id: Optional[str] = None
    admission_number: Optional[str] = None
    roll_number: Optional[str] = None
    applicant_id: Optional[str] = None
    application_id: Optional[str] = None
    program_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    gender: Optional[Gender] = None
    category: Optional[str] = None
    religion: Optional[str] = None
    nationality: Optional[str] = None
    phone: Optional[str] = None
    house: Optional[str] = None
    section_id: Optional[str] = None
    status: Optional[StudentStatus] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class GuardianCreate(BaseModel):
    user_id: Optional[str] = None
    first_name: str
    last_name: str
    occupation: Optional[str] = None
    tenant_id: Optional[str] = None

class GuardianUpdate(BaseModel):
    user_id: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    occupation: Optional[str] = None

class GuardianResponse(BaseModel):
    id: str
    tenant_id: str
    user_id: Optional[str] = None
    first_name: str
    last_name: str
    occupation: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class StudentDocumentCreate(BaseModel):
    student_id: str
    document_type: DocumentType
    storage_key: str
    mime_type: Optional[str] = None
    size: Optional[int] = None
    checksum: Optional[str] = None
    status: Optional[VerificationStatus] = VerificationStatus.PENDING
    tenant_id: Optional[str] = None

class StudentDocumentUpdate(BaseModel):
    document_type: Optional[DocumentType] = None
    storage_key: Optional[str] = None
    mime_type: Optional[str] = None
    size: Optional[int] = None
    checksum: Optional[str] = None
    status: Optional[VerificationStatus] = None

class StudentDocumentResponse(BaseModel):
    id: str
    tenant_id: str
    student_id: str
    document_type: DocumentType
    storage_key: str
    mime_type: Optional[str] = None
    size: Optional[int] = None
    checksum: Optional[str] = None
    status: VerificationStatus
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class GuardianStudentCreate(BaseModel):
    guardian_id: str
    relationship_type: GuardianRelationship
    is_primary: Optional[bool] = False

class GuardianStudentUpdate(BaseModel):
    relationship_type: Optional[GuardianRelationship] = None
    is_primary: Optional[bool] = None

class GuardianStudentResponse(BaseModel):
    id: str
    student_id: str
    guardian_id: str
    relationship_type: GuardianRelationship
    is_primary: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class BulkArchiveRequest(BaseModel):
    student_ids: List[str]

class BulkRestoreRequest(BaseModel):
    student_ids: List[str]

class BulkClassTransferRequest(BaseModel):
    student_ids: List[str]
    target_section_id: str

class BulkPromoteRequest(BaseModel):
    student_ids: List[str]
    target_section_id: str

class EmergencyContactCreate(BaseModel):
    name: str
    relationship_type: str
    phone: str

class EmergencyContactResponse(BaseModel):
    id: str
    student_id: str
    name: str
    relationship_type: str
    phone: str
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
