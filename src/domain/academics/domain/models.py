from datetime import datetime, UTC
from pydantic import Field
from enum import Enum
from src.shared.core.base import EnterpriseBaseModel
from src.shared.ids.generate import generate_id

class Course(EnterpriseBaseModel):
    """A course catalog entry."""
    id: str = Field(default_factory=generate_id)
    code: str
    title: str
    description: str
    credits: int
    prerequisites: list[str] = Field(default_factory=list) # List of course codes

class AcademicTerm(EnterpriseBaseModel):
    """An academic term (e.g. Fall 2026)."""
    id: str = Field(default_factory=generate_id)
    name: str
    start_date: datetime
    end_date: datetime

class CourseOffering(EnterpriseBaseModel):
    """A specific instance of a course offered in a term."""
    id: str = Field(default_factory=generate_id)
    course_id: str
    term_id: str
    capacity: int
    enrolled_count: int = 0
    # simplified timetable conflicts: just a list of time slots e.g. ["MON_1000_1130", "WED_1000_1130"]
    time_slots: list[str] = Field(default_factory=list)

class RegistrationStatus(str, Enum):
    REQUESTED = "REQUESTED"
    VALIDATED = "VALIDATED"
    REGISTERED = "REGISTERED"
    DROPPED = "DROPPED"
    WITHDRAWN = "WITHDRAWN"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"

class RegistrationRequest(EnterpriseBaseModel):
    """A student's request to register for a course offering."""
    id: str = Field(default_factory=generate_id)
    student_id: str
    offering_id: str
    status: RegistrationStatus = RegistrationStatus.REQUESTED
    rejection_reason: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    def reject(self, reason: str):
        self.status = RegistrationStatus.REJECTED
        self.rejection_reason = reason
        self.updated_at = datetime.now(UTC)

    def validate(self):
        self.status = RegistrationStatus.VALIDATED
        self.updated_at = datetime.now(UTC)

    def complete_registration(self):
        self.status = RegistrationStatus.REGISTERED
        self.updated_at = datetime.now(UTC)
