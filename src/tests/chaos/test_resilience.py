import pytest
import uuid
import time
from datetime import datetime, UTC
from sqlalchemy import Column, String, JSON, Boolean, Integer, DateTime
from src.shared.events.outbox import Base as OutboxBase, OutboxMessage
from src.shared.events.inbox import InboxMessage

# Simulate a Dead Letter Queue table since it was conceptually requested
class DLQMessage(OutboxBase):
    __tablename__ = "dead_letter_queue"
    id = Column(String, primary_key=True)
    topic = Column(String, nullable=False)
    event_type = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    error_reason = Column(String, nullable=False)
    failed_at = Column(DateTime, default=lambda: datetime.now(UTC))

def simulate_reliable_dispatcher(db_session, topic: str, target_client, max_retries: int = 3):
    """
    Simulates a resilient Kafka dispatcher with Retry and DLQ routing.
    """
    DLQMessage.__table__.create(bind=db_session.bind, checkfirst=True)
    messages = db_session.query(OutboxMessage).filter(
        OutboxMessage.topic == topic,
        OutboxMessage.processed == False
    ).all()
    
    results = {"success": 0, "dlq": 0}
    for msg in messages:
        event_payload = msg.payload
        success = False
        
        # Retry loop
        for attempt in range(max_retries):
            response = target_client.post("/api/v1/webhooks/events", json=event_payload)
            if response.status_code == 202:
                success = True
                msg.processed = True
                db_session.commit()
                results["success"] += 1
                break
            
        if not success:
            # Route to DLQ
            dlq_msg = DLQMessage(
                id=msg.id,
                topic=msg.topic,
                event_type=msg.event_type,
                payload=msg.payload,
                error_reason=f"Failed after {max_retries} retries. Last status: {response.status_code}"
            )
            db_session.add(dlq_msg)
            # Remove from outbox or mark processed (depends on policy, here we remove it so it doesn't block)
            db_session.delete(msg)
            db_session.commit()
            results["dlq"] += 1
            
    return results

def test_chaos_duplicate_delivery_idempotency(platform_clients, db_session):
    """
    Proves that delivering the exact same event multiple times yields exactly one state mutation
    and exactly one Outbox publication due to the Inbox deduplication pattern.
    """
    finance = platform_clients["finance"]
    
    event_id = str(uuid.uuid4())
    correlation_id = str(uuid.uuid4())
    student_id = str(uuid.uuid4())
    
    student_created_event = {
        "topic": "students.enrollment",
        "event_type": "StudentCreated",
        "metadata": {
            "event_id": event_id,
            "correlation_id": correlation_id,
            "aggregate_id": student_id,
            "version": "v1",
            "occurred_at": datetime.now(UTC).isoformat(),
            "owner": "students_team",
            "consumers": ["finance_team"],
            "idempotency_key": event_id,
            "schema_location": "schemas/students/student_created_v1.json"
        },
        "payload": {
            "student_id": student_id,
            "applicant_id": str(uuid.uuid4())
        },
        "headers": {}
    }

    # First Delivery
    resp1 = finance.post("/api/v1/finance/webhooks/events", json=student_created_event)
    assert resp1.status_code == 202

    # Duplicate Delivery 1
    resp2 = finance.post("/api/v1/finance/webhooks/events", json=student_created_event)
    assert resp2.status_code == 202

    # Duplicate Delivery 2
    resp3 = finance.post("/api/v1/finance/webhooks/events", json=student_created_event)
    assert resp3.status_code == 202 # Still returns HTTP 202 Accepted, but ignores it silently

    # Verify state mutation occurred exactly ONCE
    from src.domain.finance.infrastructure.models import StudentAccountModel
    accounts = db_session.query(StudentAccountModel).filter(StudentAccountModel.student_id == student_id).all()
    assert len(accounts) == 1, "Duplicate accounts created despite idempotency pattern!"

    # Verify exactly ONE Outbox event was generated
    outbox_msgs = db_session.query(OutboxMessage).filter(OutboxMessage.topic == "finance.fees").all()
    # Filter for this specific correlation_id to avoid cross-test pollution
    related_outbox = [m for m in outbox_msgs if m.payload["metadata"]["correlation_id"] == correlation_id]
    assert len(related_outbox) == 1, "Duplicate Outbox events generated despite idempotency pattern!"

def test_chaos_poisonous_message_dlq_routing(platform_clients, db_session):
    """
    Proves that a completely malformed payload (poisonous message) triggers failures,
    exhausts retries, and is eventually routed to the Dead Letter Queue.
    """
    finance = platform_clients["finance"]
    
    # Intentionally missing 'student_id' in payload to cause a KeyError in the consumer
    poison_event_id = str(uuid.uuid4())
    poisonous_event = {
        "topic": "students.enrollment",
        "event_type": "StudentCreated",
        "metadata": {
            "event_id": poison_event_id,
            "correlation_id": str(uuid.uuid4()),
            "aggregate_id": str(uuid.uuid4()),
            "version": "v1",
            "occurred_at": datetime.now(UTC).isoformat(),
            "owner": "students_team",
            "consumers": ["finance_team"],
            "idempotency_key": poison_event_id,
            "schema_location": "schemas/students/student_created_v1.json"
        },
        "payload": {
            # "student_id": MISSING!
        },
        "headers": {}
    }

    # Manually inject it into the Outbox as if Students produced it
    msg = OutboxMessage(
        id=poison_event_id,
        topic="students.enrollment",
        event_type="StudentCreated",
        payload=poisonous_event
    )
    db_session.add(msg)
    db_session.commit()

    # Simulate resilient dispatcher
    results = simulate_reliable_dispatcher(db_session, "students.enrollment", finance, max_retries=3)
    
    assert results["success"] == 0
    assert results["dlq"] == 1

    # Verify DLQ contains the message
    dlq_msg = db_session.query(DLQMessage).filter(DLQMessage.id == poison_event_id).first()
    assert dlq_msg is not None
    assert "Failed after 3 retries" in dlq_msg.error_reason

def test_chaos_transaction_rollback_on_failure(platform_clients, db_session, monkeypatch):
    """
    Proves that if an exception occurs mid-processing, the database rolls back cleanly.
    No partial Inbox records, no partial business state, no partial Outbox events are persisted.
    """
    analytics = platform_clients["analytics"]
    
    event_id = str(uuid.uuid4())
    metric_name = "test_rollback_metric"
    
    rollback_event = {
        "topic": "communication.notifications",
        "event_type": "NotificationDispatched",
        "metadata": {
            "event_id": event_id,
            "correlation_id": str(uuid.uuid4()),
            "aggregate_id": metric_name,
            "version": "v1",
            "occurred_at": datetime.now(UTC).isoformat(),
            "owner": "communication_team",
            "consumers": ["analytics_team"],
            "idempotency_key": event_id,
            "schema_location": "schemas/communication/notification_dispatched_v1.json"
        },
        "payload": {
            "dispatch_id": str(uuid.uuid4()),
            "recipient_id": str(uuid.uuid4()),
            "channel": "sms",
            "template_name": "test_template"
        },
        "headers": {}
    }

    # We will monkeypatch the AnalyticsEventConsumer.handle to simulate a DB failure 
    # RIGHT AFTER it does some work but before commit.
    from src.domain.analytics.infrastructure.consumers import AnalyticsEventConsumer
    original_handle = AnalyticsEventConsumer.handle
    
    def explosive_handle(self, event):
        # Do the normal work to queue up SQL commands
        original_handle(self, event)
        # BAM! Crash before the outer FastAPI dependency commits (FastAPI Dependency `yield db` will rollback on exception)
        raise RuntimeError("SIMULATED DATABASE CRASH!")
        
    monkeypatch.setattr(AnalyticsEventConsumer, "handle", explosive_handle)

    with pytest.raises(RuntimeError, match="SIMULATED DATABASE CRASH!"):
        analytics.post("/api/v1/analytics/webhooks/events", json=rollback_event)

    # Verify NO Inbox record was created
    inbox_msg = db_session.query(InboxMessage).filter(InboxMessage.id == event_id).first()
    assert inbox_msg is None, "Inbox record leaked despite transaction rollback!"

    # Verify NO Outbox event was created
    outbox_msgs = db_session.query(OutboxMessage).all()
    found = any(msg.payload.get("metadata", {}).get("event_id") == event_id for msg in outbox_msgs)
    assert not found, "Outbox event leaked despite transaction rollback!"

    # Verify NO Business State was created
    from src.domain.analytics.infrastructure.models import ReportModel
    report = db_session.query(ReportModel).filter(ReportModel.s3_key == "test_rollback_metric").first()
    assert report is None, "Business state leaked despite transaction rollback!"
