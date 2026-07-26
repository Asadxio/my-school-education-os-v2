from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class PaginationParams(BaseModel):
    skip: int = Field(0, ge=0)
    limit: int = Field(100, ge=1, le=1000)

class FeeCategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None
    tenant_id: Optional[str] = None

class FeeCategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

class FeeCategoryResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    description: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class FeePlanCreate(BaseModel):
    name: str
    description: Optional[str] = None
    total_amount: float
    tenant_id: Optional[str] = None

class FeePlanUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    total_amount: Optional[float] = None

class FeePlanResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    description: Optional[str]
    total_amount: float
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class FeePlanItemCreate(BaseModel):
    fee_plan_id: str
    fee_category_id: str
    amount: float
    due_date: datetime
    tenant_id: Optional[str] = None

class FeePlanItemUpdate(BaseModel):
    amount: Optional[float] = None
    due_date: Optional[datetime] = None

class FeePlanItemResponse(BaseModel):
    id: str
    tenant_id: str
    fee_plan_id: str
    fee_category_id: str
    amount: float
    due_date: datetime
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class AssignFeePlanRequest(BaseModel):
    student_id: str
    fee_plan_id: str

class StudentFeePlanResponse(BaseModel):
    id: str
    tenant_id: str
    student_id: str
    fee_plan_id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
