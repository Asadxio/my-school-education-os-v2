from src.shared.events.envelope import EventEnvelope
from src.shared.domain.enums import AttendanceStatus, PersonType

def create_attendance_marked_event(
    attendance_id: str,
    person_id: str,
    person_type: PersonType,
    date: str,
    status: AttendanceStatus,
    correlation_id: str
) -> EventEnvelope:
    return EventEnvelope.create(
        event_type="AttendanceMarked",
        aggregate_id=attendance_id,
        correlation_id=correlation_id,
        payload={
            "record_id": attendance_id,
            "person_id": person_id,
            "person_type": person_type.value,
            "date": date,
            "status": status.value
        }
    )

def create_attendance_updated_event(
    attendance_id: str,
    person_id: str,
    person_type: PersonType,
    date: str,
    status: AttendanceStatus,
    correlation_id: str
) -> EventEnvelope:
    return EventEnvelope.create(
        event_type="AttendanceUpdated",
        aggregate_id=attendance_id,
        correlation_id=correlation_id,
        payload={
            "record_id": attendance_id,
            "person_id": person_id,
            "person_type": person_type.value,
            "date": date,
            "status": status.value
        }
    )


