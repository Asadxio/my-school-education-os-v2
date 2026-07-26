from src.shared.events.envelope import EventEnvelope, EventMetadata
from src.shared.events.registry import EventRegistry

def create_course_offering_scheduled_event(offering_id: str, course_id: str, term_id: str, capacity: int, correlation_id: str = None) -> EventEnvelope:
    definition = EventRegistry.get("CourseOfferingScheduled")
    payload = {
        "offering_id": offering_id,
        "course_id": course_id,
        "term_id": term_id,
        "capacity": capacity,
        "correlation_id": correlation_id or offering_id
    }
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=EventMetadata(
            correlation_id=payload["correlation_id"],
            aggregate_id=offering_id,
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        ),
        payload=payload
    )

def create_student_registered_event(registration_id: str, student_id: str, offering_id: str, course_id: str, term_id: str, credits: int, correlation_id: str = None) -> EventEnvelope:
    definition = EventRegistry.get("StudentRegisteredForCourse")
    payload = {
        "registration_id": registration_id,
        "student_id": student_id,
        "offering_id": offering_id,
        "course_id": course_id,
        "term_id": term_id,
        "credits": credits,
        "correlation_id": correlation_id or registration_id
    }
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=EventMetadata(
            correlation_id=payload["correlation_id"],
            aggregate_id=student_id,
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        ),
        payload=payload
    )

def create_registration_failed_event(student_id: str, offering_id: str, reason: str, correlation_id: str = None) -> EventEnvelope:
    definition = EventRegistry.get("RegistrationFailed")
    payload = {
        "student_id": student_id,
        "offering_id": offering_id,
        "reason": reason,
        "correlation_id": correlation_id or f"{student_id}_{offering_id}"
    }
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=EventMetadata(
            correlation_id=payload["correlation_id"],
            aggregate_id=student_id,
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        ),
        payload=payload
    )
