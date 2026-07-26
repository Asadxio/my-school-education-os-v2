from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel
from src.shared.domain.enums import (
    CourseworkType, CourseworkStatus, SubmissionStatus,
    GradebookSyncStatus, AcademicRiskLevel, VirusScanStatus,
)


# ── Request Schemas ───────────────────────────────────────────

class CourseworkCreateSchema(BaseModel):
    campus_id: str
    title: str
    description: str
    subject_id: str
    class_id: str
    section_id: str
    teacher_id: str
    due_date: datetime
    max_marks: float = 100.0
    pass_marks: Optional[float] = None
    coursework_type: CourseworkType = CourseworkType.HOMEWORK
    rubric_id: Optional[str] = None
    sync_to_gradebook: bool = False

class RubricCriterionCreateSchema(BaseModel):
    criterion_name: str
    max_points: float
    weightage_percent: Optional[float] = None

class RubricCreateSchema(BaseModel):
    name: str
    description: Optional[str] = None
    criteria: List[RubricCriterionCreateSchema]

class SubmissionCreateSchema(BaseModel):
    student_id: str
    text_content: Optional[str] = None

class SubmissionAttachmentCreateSchema(BaseModel):
    file_name: str
    mime_type: str
    size_bytes: int
    storage_key: str

class GradeSubmissionSchema(BaseModel):
    grader_id: str
    marks_obtained: float
    letter_grade: Optional[str] = None
    feedback_text: Optional[str] = None
    attachment_url: Optional[str] = None
    criterion_scores: Optional[Dict[str, float]] = None

class ResubmissionPolicyCreateSchema(BaseModel):
    max_attempts: int = 1
    allow_late: bool = True
    late_penalty_percent: float = 10.0
    grace_period_minutes: int = 15


# ── Response Schemas ──────────────────────────────────────────

class CourseworkResponseSchema(BaseModel):
    id: str
    tenant_id: str
    campus_id: str
    title: str
    description: str
    coursework_type: CourseworkType
    subject_id: str
    class_id: str
    section_id: str
    teacher_id: str
    max_marks: float
    due_date: datetime
    status: CourseworkStatus
    sync_to_gradebook: bool
    gradebook_sync_status: GradebookSyncStatus
    model_config = {"from_attributes": True}

class RubricCriterionResponseSchema(BaseModel):
    id: str
    criterion_name: str
    max_points: float
    weightage_percent: Optional[float]
    model_config = {"from_attributes": True}

class RubricResponseSchema(BaseModel):
    id: str
    name: str
    total_points: float
    criteria: List[RubricCriterionResponseSchema] = []
    model_config = {"from_attributes": True}

class SubmissionResponseSchema(BaseModel):
    id: str
    coursework_id: str
    student_id: str
    version: int
    submission_status: SubmissionStatus
    submitted_at: Optional[datetime]
    text_content: Optional[str]
    plagiarism_hash: Optional[str]
    is_late: bool
    grace_period_applied: bool
    model_config = {"from_attributes": True}

class TeacherFeedbackResponseSchema(BaseModel):
    id: str
    submission_id: str
    teacher_id: str
    marks_obtained: float
    letter_grade: Optional[str]
    feedback_text: Optional[str]
    created_at: datetime
    model_config = {"from_attributes": True}
