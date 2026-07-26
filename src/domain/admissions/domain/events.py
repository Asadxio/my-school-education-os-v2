from src.shared.events.envelope import EventEnvelope, EventMetadata
from src.shared.events.registry import EventRegistry

def create_applicant_submitted_event(
    application_id: str,
    applicant_id: str,
    program_name: str,
    correlation_id: str
) -> EventEnvelope:
    """Factory for ApplicantSubmitted event."""
    definition = EventRegistry.get("ApplicantSubmitted")
    
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=EventMetadata(
            correlation_id=correlation_id,
            aggregate_id=application_id,
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        ),
        payload={
            "application_id": application_id,
            "applicant_id": applicant_id,
            "program_name": program_name
        }
    )
