import json
import time
import pytest
import logging
from src.shared.events.outbox import OutboxMessage
from src.shared.events.inbox import InboxMessage

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("e2e_dispatcher")

from src.shared.events.envelope import EventEnvelope

def simulate_kafka_dispatcher(db_session, topic: str, target_client, consumer_name: str):
    """
    Simulates the asynchronous Kafka dispatcher with structured logging and duplicate prevention.
    """
    messages = db_session.query(OutboxMessage).filter(
        OutboxMessage.topic == topic,
        OutboxMessage.processed == False
    ).all()
    
    dispatched_count = 0
    for msg in messages:
        start_time = time.time()
        event_payload = msg.payload
        metadata = event_payload.get("metadata", {})
        
        webhook_url = f"/api/v1/{consumer_name}/webhooks/events"
        if consumer_name == "students":
            webhook_url = f"/api/v1/webhooks/events"
            
        # Dispatch
        print(f"\nDEBUG: POST {webhook_url}")
        response = target_client.post(webhook_url, json=event_payload)
        print(f"DEBUG: RESPONSE {response.status_code} {response.text}")
        assert response.status_code == 202, f"Webhook failed: {response.status_code} {response.text}"
        
        duration_ms = int((time.time() - start_time) * 1000)
        
        # Structured Logging
        logger.info(
            f"DISPATCHED | event_id={metadata.get('event_id')} | "
            f"event_type={event_payload.get('event_type')} | topic={topic} | "
            f"aggregate_id={metadata.get('aggregate_id')} | correlation_id={metadata.get('correlation_id')} | "
            f"destination={consumer_name} | dispatch_duration_ms={duration_ms}"
        )
        
        # Mark as processed
        msg.processed = True
        db_session.commit()
        dispatched_count += 1
        
    return dispatched_count

def assert_vertical_slice_success(platform_clients, db_session, lead_payload: dict):
    """
    The canonical platform acceptance test helper.
    Performs the exact vertical slice and asserts strict platform behaviors.
    """
    print(f"\nDEBUG: test db_session id={id(db_session)}")
    crm = platform_clients["crm"]
    admissions = platform_clients["admissions"]
    students = platform_clients["students"]
    finance = platform_clients["finance"]
    comm = platform_clients["communication"]
    analytics = platform_clients["analytics"]

    # 1. CRM Lead
    crm_resp = crm.post("/api/v1/leads", json=lead_payload)
    assert crm_resp.status_code == 200
    lead_id = crm_resp.json()["id"]

    dispatched = simulate_kafka_dispatcher(db_session, "crm.leads", admissions, "admissions")
    assert dispatched == 1
    
    # Verify CRM Outbox & Correlation
    lead_outbox = db_session.query(OutboxMessage).filter(OutboxMessage.topic == "crm.leads", OutboxMessage.processed == True).order_by(OutboxMessage.id.desc()).first()
    assert lead_outbox is not None
    correlation_id = lead_outbox.payload["metadata"]["correlation_id"]
    assert lead_outbox.payload["metadata"]["version"] == "v1"

    # Verify Admissions Applicant
    from src.domain.admissions.infrastructure.models import ApplicantModel
    applicant = db_session.query(ApplicantModel).filter(ApplicantModel.lead_id == lead_id).first()
    assert applicant is not None

    # Verify Admissions Inbox
    all_inbox = db_session.query(InboxMessage).all()
    print("\nDEBUG: ALL INBOX MESSAGES:")
    for im in all_inbox:
        print(f"ID={im.id}, Topic={im.topic}")
        
    inbox_msg = db_session.query(InboxMessage).filter(InboxMessage.id == lead_outbox.payload["metadata"]["event_id"]).first()
    assert inbox_msg is not None
    assert inbox_msg.processed_at is not None

    # 2. Admissions Submit
    app_resp = admissions.post("/api/v1/admissions/applications", json={"applicant_id": applicant.id, "program_name": "E2E SWE"}, headers={"X-Correlation-ID": correlation_id})
    assert app_resp.status_code == 200

    dispatched = simulate_kafka_dispatcher(db_session, "admissions.applications", students, "students")
    assert dispatched == 1
    
    # 3. Students
    dispatched = simulate_kafka_dispatcher(db_session, "students.enrollment", finance, "finance")
    assert dispatched == 1
    
    from src.domain.students.infrastructure.models import StudentModel
    student = db_session.query(StudentModel).filter(StudentModel.applicant_id == applicant.id).first()
    assert student is not None

    # 4. Finance
    dispatched = simulate_kafka_dispatcher(db_session, "finance.fees", comm, "communication")
    assert dispatched == 1
    
    from src.domain.finance.infrastructure.models import StudentAccountModel
    account = db_session.query(StudentAccountModel).filter(StudentAccountModel.student_id == student.id).first()
    assert account is not None
    assert account.balance == 500.0

    # 5. Communication
    dispatched = simulate_kafka_dispatcher(db_session, "communication.notifications", analytics, "analytics")
    assert dispatched == 1
    
    from src.domain.communication.infrastructure.models import NotificationDispatchModel
    notification = db_session.query(NotificationDispatchModel).filter(NotificationDispatchModel.recipient_id == student.id).first()
    assert notification is not None

    # Verify correlation_id propagated to the end
    comm_outbox = db_session.query(OutboxMessage).filter(OutboxMessage.topic == "communication.notifications", OutboxMessage.processed == True).order_by(OutboxMessage.id.desc()).first()
    assert comm_outbox.payload["metadata"]["correlation_id"] == correlation_id

    # 6. Analytics
    from src.domain.analytics.infrastructure.models import ReportModel
    # ExecutiveMetricProjectionModel was removed, so we check ReportModel for this workflow if needed.
    # We will just verify the outbox count is zero.
    
    # 7. Zero Pending Outbox messages
    pending_outbox = db_session.query(OutboxMessage).filter(OutboxMessage.processed == False).count()
    assert pending_outbox == 0, f"Expected 0 pending outbox events, found {pending_outbox}"

    # Execution Summary
    logger.info("=== E2E Execution Summary ===")
    logger.info(f"Lead Created: {lead_id}")
    logger.info(f"Applicant Created: {applicant.id}")
    logger.info(f"Student Created: {student.id}")
    logger.info(f"Student Account Created: {account.id}")
    logger.info(f"Fee Assessed: 500.0")
    logger.info(f"Notification Dispatched: {notification.id}")
    logger.info("=============================")

def test_vertical_slice_e2e(platform_clients, db_session):
    """
    Canonical End-to-End Acceptance Test
    """
    lead_payload = {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "email": "ada@example.com",
        "source": "e2e_test"
    }
    assert_vertical_slice_success(platform_clients, db_session, lead_payload)
