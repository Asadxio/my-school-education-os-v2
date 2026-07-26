from src.shared.events.envelope import EventEnvelope, EventMetadata
from src.shared.events.registry import EventRegistry

def create_notification_dispatched_event(
    dispatch_id: str,
    recipient_id: str,
    channel: str,
    template_name: str,
    correlation_id: str
) -> EventEnvelope:
    """Factory for NotificationDispatched event."""
    definition = EventRegistry.get("NotificationDispatched")
    
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=EventMetadata(
            correlation_id=correlation_id,
            aggregate_id=dispatch_id,
            version=definition.event_schema.version,
            owner=definition.owner,
            consumers=definition.consumers,
            schema_location=definition.event_schema.location
        ),
        payload={
            "dispatch_id": dispatch_id,
            "recipient_id": recipient_id,
            "channel": channel,
            "template_name": template_name
        }
    )
