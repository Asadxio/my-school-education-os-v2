from dataclasses import dataclass
from typing import Optional
from src.shared.events.envelope import EventEnvelope


@dataclass
class Employee:
    id: str
    first_name: str
    last_name: str
    email: str
    department: str
    designation: str
    status: str  # "active" | "on_leave" | "terminated"

    def create_hired_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="EmployeeHired",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "employee_id": self.id,
                "first_name": self.first_name,
                "last_name": self.last_name,
                "role": self.designation,
            },
        )

    def create_updated_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="EmployeeUpdated",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "employee_id": self.id,
                "first_name": self.first_name,
                "last_name": self.last_name,
                "department": self.department,
                "designation": self.designation,
                "status": self.status,
            },
        )

    def create_terminated_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="EmployeeTerminated",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={"employee_id": self.id},
        )
