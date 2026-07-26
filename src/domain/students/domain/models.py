from datetime import datetime, UTC
from pydantic import Field
from enum import Enum
from src.shared.core.base import EnterpriseBaseModel
from src.shared.ids.generate import generate_id

class Student(EnterpriseBaseModel):
    """Student aggregate root."""
    id: str = Field(default_factory=generate_id)
    applicant_id: str
    application_id: str
    program_name: str
    status: str = "enrolled"
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

class GradeStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    PUBLISHED = "PUBLISHED"

class GradeRecord(EnterpriseBaseModel):
    """A versioned grade record for a student's enrollment."""
    id: str = Field(default_factory=generate_id)
    student_id: str
    offering_id: str
    course_id: str
    grade_value: str
    credits_earned: int = 0
    status: GradeStatus = GradeStatus.DRAFT
    version: int = 1
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

class TranscriptProjection(EnterpriseBaseModel):
    """CQRS Read Model for a Student's Transcript."""
    student_id: str
    total_credits_earned: int = 0
    total_grade_points: float = 0.0
    gpa: float = 0.0
    academic_standing: str = "GOOD_STANDING"
    completed_courses: list[str] = Field(default_factory=list) # List of course codes
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
