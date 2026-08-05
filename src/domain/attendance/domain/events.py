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

def create_attendance_corrected_event(
    correction_id: str,
    attendance_id: str,
    old_status: AttendanceStatus,
    new_status: AttendanceStatus,
    reason: str,
    requested_by: str,
    approved_by: str,
    correlation_id: str
) -> EventEnvelope:
    return EventEnvelope.create(
        event_type="AttendanceCorrected",
        aggregate_id=attendance_id,
        correlation_id=correlation_id,
        payload={
            "correction_id": correction_id,
            "record_id": attendance_id,
            "old_status": old_status.value,
            "new_status": new_status.value,
            "reason": reason,
            "requested_by": requested_by,
            "approved_by": approved_by
        }
    )

def create_attendance_late_event(
    attendance_id: str,
    person_id: str,
    person_type: PersonType,
    date: str,
    arrival_time: str,
    correlation_id: str
) -> EventEnvelope:
    return EventEnvelope.create(
        event_type="AttendanceLate",
        aggregate_id=attendance_id,
        correlation_id=correlation_id,
        payload={
            "record_id": attendance_id,
            "person_id": person_id,
            "person_type": person_type.value,
            "date": date,
            "arrival_time": arrival_time
        }
    )

def create_attendance_absent_event(
    attendance_id: str,
    person_id: str,
    person_type: PersonType,
    date: str,
    correlation_id: str
) -> EventEnvelope:
    return EventEnvelope.create(
        event_type="AttendanceAbsent",
        aggregate_id=attendance_id,
        correlation_id=correlation_id,
        payload={
            "record_id": attendance_id,
            "person_id": person_id,
            "person_type": person_type.value,
            "date": date
        }
    )

def create_attendance_device_offline_event(
    device_id: str,
    last_sync_at: str,
    correlation_id: str
) -> EventEnvelope:
    return EventEnvelope.create(
        event_type="AttendanceDeviceOffline",
        aggregate_id=device_id,
        correlation_id=correlation_id,
        payload={
            "device_id": device_id,
            "last_sync_at": last_sync_at
        }
    )


