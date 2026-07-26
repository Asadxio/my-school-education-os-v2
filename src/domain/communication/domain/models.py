from dataclasses import dataclass, field
import uuid
from datetime import datetime, UTC
from src.shared.events.envelope import EventEnvelope
from src.shared.events.registry import EventRegistry

@dataclass
class Message:
    id: str
    recipient_id: str
    channel: str
    subject: str
    body: str
    sent_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def create_message_sent_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="MessageSent",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "message_id": self.id,
                "recipient_id": self.recipient_id,
                "channel": self.channel,
                "subject": self.subject
            }
        )

@dataclass
class NotificationDispatch:
    recipient_id: str
    channel: str
    template_name: str
    content_payload: dict
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    dispatched_at: datetime = field(default_factory=lambda: datetime.now(UTC))

def create_notification_dispatched_event(dispatch_id: str, recipient_id: str, channel: str, template_name: str, correlation_id: str) -> EventEnvelope:
    definition = EventRegistry.get("NotificationDispatched")
    return EventEnvelope(
        topic=definition.topic,
        event_type=definition.event_type,
        metadata=__import__("shared.events.envelope", fromlist=["EventMetadata"]).EventMetadata(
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
