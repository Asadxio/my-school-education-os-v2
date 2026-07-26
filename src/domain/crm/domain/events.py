from pydantic import BaseModel
from src.shared.events.envelope import EventEnvelope, EventMetadata
from src.shared.ids.generate import generate_id

def create_lead_created_event(lead_id: str, email: str, first_name: str, last_name: str) -> EventEnvelope:
    """Factory for LeadCreated event."""
    return EventEnvelope(
        topic="crm.leads",
        event_type="LeadCreated",
        metadata=EventMetadata(
            correlation_id=generate_id(),  # New trace starts here
            aggregate_id=lead_id,
            version="v1"
        ),
        payload={
            "lead_id": lead_id,
            "email": email,
            "first_name": first_name,
            "last_name": last_name
        }
    )
