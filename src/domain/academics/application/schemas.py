from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class PaginationParams(BaseModel):
    skip: int = Field(0, ge=0)
    limit: int = Field(100, ge=1, le=1000)

class AcademicYearCreate(BaseModel):
    name: str
    start_date: datetime
    end_date: datetime
    is_active: bool = False
    tenant_id: Optional[str] = None

class AcademicYearUpdate(BaseModel):
    name: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_active: Optional[bool] = None

class AcademicYearResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    start_date: datetime
    end_date: datetime
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class AcademicSessionCreate(BaseModel):
    name: str
    academic_year_id: str
    start_date: datetime
    end_date: datetime
    tenant_id: Optional[str] = None

class AcademicSessionUpdate(BaseModel):
    name: Optional[str] = None
    academic_year_id: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class AcademicSessionResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    academic_year_id: str
    start_date: datetime
    end_date: datetime
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class CampusCreate(BaseModel):
    name: str
    address: Optional[str] = None
    contact_info: Optional[str] = None
    tenant_id: Optional[str] = None

class CampusUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    contact_info: Optional[str] = None

class CampusResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    address: Optional[str] = None
    contact_info: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class AcademicClassCreate(BaseModel):
    name: str
    campus_id: str
    tenant_id: Optional[str] = None

class AcademicClassUpdate(BaseModel):
    name: Optional[str] = None
    campus_id: Optional[str] = None

class AcademicClassResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    campus_id: str
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class AcademicSectionCreate(BaseModel):
    name: str
    academic_class_id: str
    capacity: Optional[int] = None
    tenant_id: Optional[str] = None

class AcademicSectionUpdate(BaseModel):
    name: Optional[str] = None
    academic_class_id: Optional[str] = None
    capacity: Optional[int] = None

class AcademicSectionResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    academic_class_id: str
    capacity: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class SubjectCreate(BaseModel):
    name: str
    code: str
    description: Optional[str] = None
    tenant_id: Optional[str] = None

class SubjectUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None

class SubjectResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    code: str
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)
