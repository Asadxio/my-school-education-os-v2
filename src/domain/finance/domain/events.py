from src.shared.events.envelope import EventEnvelope, EventMetadata
from src.shared.events.registry import EventRegistry

def create_fee_assessed_event(
    account_id: str,
    student_id: str,
    amount: float,
    description: str,
    correlation_id: str
) -> EventEnvelope:
    """Factory for FeeAssessed event."""
    definition = EventRegistry.get("FeeAssessed")
    
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=EventMetadata(
            correlation_id=correlation_id,
            aggregate_id=account_id,
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        ),
        payload={
            "account_id": account_id,
            "student_id": student_id,
            "amount": amount,
            "description": description
        }
    )

def create_student_billed_event(
    invoice_id: str,
    student_id: str,
    amount: float,
    reason: str,
    correlation_id: str
) -> EventEnvelope:
    definition = EventRegistry.get("StudentBilled")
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
            "invoice_id": invoice_id,
            "student_id": student_id,
            "amount": amount,
            "reason": reason,
            "correlation_id": correlation_id
        }
    )
