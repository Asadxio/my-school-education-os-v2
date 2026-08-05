from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field
from src.shared.domain.enums import AdmissionStatus, DocumentType, VerificationStatus

class AdmissionCycleCreate(BaseModel):
    name: str = Field(..., min_length=1)
    academic_year: str = Field(..., min_length=1)
    start_date: datetime
    end_date: datetime

class AdmissionCycleResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    academic_year: str
    start_date: datetime
    end_date: datetime
    is_active: bool
    
    model_config = ConfigDict(from_attributes=True)

class AdmissionRoundCreate(BaseModel):
    cycle_id: str
    round_number: int
    name: str = Field(..., min_length=1)
    start_date: datetime
    end_date: datetime

class AdmissionRoundResponse(BaseModel):
    id: str
    tenant_id: str
    cycle_id: str
    round_number: int
    name: str
    start_date: datetime
    end_date: datetime
    
    model_config = ConfigDict(from_attributes=True)

class AdmissionFormCreate(BaseModel):
    cycle_id: str
    name: str = Field(..., min_length=1)

class AdmissionFormFieldCreate(BaseModel):
    field_key: str = Field(..., min_length=1)
    field_label: str = Field(..., min_length=1)
    field_type: str = Field(..., min_length=1)
    is_mandatory: bool = True

class AdmissionFormRuleCreate(BaseModel):
    rule_type: str
    condition_expression: str

class AdmissionFormResponse(BaseModel):
    id: str
    tenant_id: str
    cycle_id: str
    version: int
    name: str
    is_published: bool
    
    model_config = ConfigDict(from_attributes=True)

class ApplicantCreate(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    email: Optional[str] = None
    phone: Optional[str] = None
    date_of_birth: Optional[datetime] = None
    gender: Optional[str] = None
    government_id: Optional[str] = None
    nationality: Optional[str] = None
    target_grade: str = Field(..., min_length=1)

class ApplicantUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    date_of_birth: Optional[datetime] = None
    gender: Optional[str] = None
    government_id: Optional[str] = None
    nationality: Optional[str] = None
    target_grade: Optional[str] = None

class ApplicantResponse(BaseModel):
    id: str
    tenant_id: str
    first_name: str
    last_name: str
    email: Optional[str]
    phone: Optional[str]
    date_of_birth: Optional[datetime]
    gender: Optional[str]
    government_id: Optional[str]
    nationality: Optional[str]
    target_grade: str
    status: AdmissionStatus
    
    model_config = ConfigDict(from_attributes=True)

class AdmissionApplicationCreate(BaseModel):
    applicant_id: str
    round_id: Optional[str] = None
    target_grade: str = Field(..., min_length=1)
    offline_application: bool = False
    is_transfer_admission: bool = False
    category_id: Optional[str] = None

class AdmissionApplicationResponse(BaseModel):
    id: str
    tenant_id: str
    applicant_id: str
    round_id: Optional[str]
    target_grade: str
    status: AdmissionStatus
    offline_application: bool
    is_transfer_admission: bool
    category_id: Optional[str]
    
    model_config = ConfigDict(from_attributes=True)

class DuplicateCheckRequest(BaseModel):
    first_name: str
    last_name: str
    date_of_birth: Optional[datetime] = None
    phone: Optional[str] = None
    email: Optional[str] = None

class DuplicateCheckResponse(BaseModel):
    is_duplicate: bool
    matched_ids: List[str]
    similarity_score: float

class InterviewPanelCreate(BaseModel):
    name: str = Field(..., min_length=1)
    member_user_ids: List[str]

class InterviewPanelResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    
    model_config = ConfigDict(from_attributes=True)

class InterviewScheduleDTO(BaseModel):
    application_id: str
    panel_id: Optional[str] = None
    scheduled_at: datetime

class InterviewScoreDTO(BaseModel):
    academic_score: float
    behavioral_score: float
    remarks: Optional[str] = None

class InterviewResponse(BaseModel):
    id: str
    tenant_id: str
    application_id: str
    panel_id: Optional[str]
    scheduled_at: datetime
    status: str
    
    model_config = ConfigDict(from_attributes=True)

class MeritFormulaCreate(BaseModel):
    academic_weight: float
    interview_weight: float

class MeritFormulaResponse(BaseModel):
    id: str
    cycle_id: str
    version: int
    academic_weight: float
    interview_weight: float
    is_active: bool
    
    model_config = ConfigDict(from_attributes=True)

class SeatMatrixCreate(BaseModel):
    cycle_id: str
    campus_id: str
    grade: str
    total_capacity: int

class SeatMatrixResponse(BaseModel):
    id: str
    cycle_id: str
    campus_id: str
    grade: str
    total_capacity: int
    reserved_count: int
    filled_count: int
    blocked_count: int
    released_count: int
    
    model_config = ConfigDict(from_attributes=True)

class ApproveApplicationDTO(BaseModel):
    admission_number: str = Field(..., min_length=1)
    section_id: Optional[str] = None
    program_name: Optional[str] = None

class RejectApplicationDTO(BaseModel):
    reason: Optional[str] = None

class WaitlistApplicationDTO(BaseModel):
    reason: Optional[str] = None

class VerifyDocumentsDTO(BaseModel):
    notes: Optional[str] = None
