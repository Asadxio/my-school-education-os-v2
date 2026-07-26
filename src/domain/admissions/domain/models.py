from dataclasses import dataclass, field
import uuid
from datetime import datetime, UTC
from src.shared.events.envelope import EventEnvelope

@dataclass
class AdmittedStudent:
    id: str
    first_name: str
    last_name: str
    program: str
    admitted_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def create_student_admitted_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="StudentAdmitted",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "student_id": self.id,
                "first_name": self.first_name,
                "last_name": self.last_name,
                "program": self.program
            }
        )

@dataclass
class Applicant:
    lead_id: str
    first_name: str
    last_name: str
    email: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

@dataclass
class Application:
    applicant_id: str
    program_name: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
