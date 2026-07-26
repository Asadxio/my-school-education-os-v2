from src.shared.events.envelope import EventEnvelope, EventMetadata
from src.shared.events.registry import EventRegistry

def create_student_created_event(
    student_id: str,
    applicant_id: str,
    correlation_id: str
) -> EventEnvelope:
    """Factory for StudentCreated event."""
    definition = EventRegistry.get("StudentCreated")
    
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=EventMetadata(
            correlation_id=correlation_id,
            aggregate_id=student_id,
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        ),
        payload={
            "student_id": student_id,
            "applicant_id": applicant_id
        }
    )

def create_grade_submitted_event(
    grade_id: str, student_id: str, offering_id: str, grade_value: str, version: int, correlation_id: str
) -> EventEnvelope:
    definition = EventRegistry.get("GradeSubmitted")
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=EventMetadata(
            correlation_id=correlation_id,
            aggregate_id=student_id,
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        ),
        payload={
            "grade_id": grade_id,
            "student_id": student_id,
            "offering_id": offering_id,
            "grade_value": grade_value,
            "version": version,
            "correlation_id": correlation_id
        }
    )

def create_grade_published_event(
    grade_id: str, student_id: str, offering_id: str, grade_value: str, credits_earned: int, version: int, correlation_id: str
) -> EventEnvelope:
    definition = EventRegistry.get("GradePublished")
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=EventMetadata(
            correlation_id=correlation_id,
            aggregate_id=student_id,
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        ),
        payload={
            "grade_id": grade_id,
            "student_id": student_id,
            "offering_id": offering_id,
            "grade_value": grade_value,
            "credits_earned": credits_earned,
            "version": version,
            "correlation_id": correlation_id
        }
    )

def create_academic_standing_updated_event(
    student_id: str, standing: str, gpa: float, total_credits: int, correlation_id: str
) -> EventEnvelope:
    definition = EventRegistry.get("AcademicStandingUpdated")
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=EventMetadata(
            correlation_id=correlation_id,
            aggregate_id=student_id,
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        ),
        payload={
            "student_id": student_id,
            "standing": standing,
            "gpa": gpa,
            "total_credits": total_credits,
            "correlation_id": correlation_id
        }
    )

def create_student_passed_course_event(
    student_id: str, course_id: str, credits_earned: int, grade_value: str, correlation_id: str
) -> EventEnvelope:
    definition = EventRegistry.get("StudentPassedCourse")
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=EventMetadata(
            correlation_id=correlation_id,
            aggregate_id=student_id,
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        ),
        payload={
            "student_id": student_id,
            "course_id": course_id,
            "credits_earned": credits_earned,
            "grade_value": grade_value,
            "correlation_id": correlation_id
        }
    )
