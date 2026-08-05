import uuid
from datetime import datetime, UTC
from sqlalchemy.orm import Session
from src.shared.events.outbox import OutboxMessage

def publish_domain_event(db: Session, event_type: str, topic: str, tenant_id: str, payload: dict) -> OutboxMessage:
    """
    Format and publish a domain event via the transactional outbox.
    Ensures consistency between business state changes and integration events.
    """
    event_id = str(uuid.uuid4())
    
    # Formulate event wrapper adhering to CloudEvents-like metadata structure
    event_envelope = {
        "event_type": event_type,
        "topic": topic,
        "metadata": {
            "tenant_id": tenant_id,
            "event_id": event_id,
            "idempotency_key": event_id,
            "correlation_id": f"event-{tenant_id}-{event_id[:8]}",
            "aggregate_id": tenant_id,
            "occurred_at": datetime.now(UTC).isoformat()
        },
        "payload": payload
    }
    
    msg = OutboxMessage(
        id=event_id,
        topic=topic,
        event_type=event_type,
        payload=event_envelope
    )
    db.add(msg)
    return msg
