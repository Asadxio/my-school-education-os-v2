import time
import os
import threading
import uuid
import pytest
import socket
from src.shared.events.outbox import engine, SessionLocal, Base, OutboxMessage
from src.shared.events.inbox import InboxMessage
from src.shared.events.outbox_worker import OutboxWorker
from src.shared.events.consumer_worker import ConsumerWorker
from src.domain.admissions.domain.services import AdmissionsService
from src.domain.admissions.infrastructure.repositories import AdmissionsRepository
from src.domain.finance.infrastructure.consumers import FinanceEventConsumer
from src.domain.finance.domain.services import FinanceService
from src.domain.finance.infrastructure.repositories import FinanceRepository
from src.domain.finance.infrastructure.models import InvoiceModel

KAFKA_BROKERS = os.getenv("KAFKA_BROKERS", "localhost:9092")

def is_kafka_available(broker_url):
    if broker_url == "mock":
        return False
    host, port = broker_url.split(":") if ":" in broker_url else (broker_url, 9092)
    try:
        with socket.create_connection((host, int(port)), timeout=2):
            return True
    except (OSError, ConnectionRefusedError):
        return False

from alembic import command
from alembic.config import Config
from confluent_kafka.admin import AdminClient, NewTopic

@pytest.fixture(autouse=True)
def setup_db():
    alembic_cfg = Config("alembic.ini")
    alembic_cfg.set_main_option("sqlalchemy.url", str(engine.url))
    
    # Try downgrading to clean up
    try:
        command.downgrade(alembic_cfg, "base")
    except Exception:
        pass
        
    Base.metadata.drop_all(bind=engine)
    engine.execute("DROP TABLE IF EXISTS alembic_version") if hasattr(engine, "execute") else None # In SQLAlchemy 2.0 execute is removed, so we use a text query
    
    from sqlalchemy import text
    with engine.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS alembic_version"))

    command.upgrade(alembic_cfg, "head")
    
    # Provision required Kafka topics
    admin_client = AdminClient({'bootstrap.servers': KAFKA_BROKERS})
    topics = [NewTopic('admissions.students', num_partitions=1, replication_factor=1)]
    admin_client.create_topics(topics)
    
    # Ensure tables exist for sanity
    assert engine.dialect.has_table(engine.connect(), "outbox_messages"), "outbox_messages table missing"
    assert engine.dialect.has_table(engine.connect(), "platform_inbox"), "platform_inbox table missing"
    
    yield
    Base.metadata.drop_all(bind=engine)

def test_end_to_end_kafka_integration():
    if not is_kafka_available(KAFKA_BROKERS):
        pytest.skip("Kafka runtime prerequisite unavailable. Please ensure docker-compose up is running.")
    """
    True End-to-End test that validates:
    1. Admissions service emits StudentAdmitted to Outbox table.
    2. OutboxWorker polls DB and publishes to real Kafka.
    3. ConsumerWorker subscribes to real Kafka.
    4. ConsumerWorker validates schema and routes to FinanceEventConsumer.
    5. FinanceEventConsumer creates Invoice and updates Inbox idempotency.
    """

    # 1. Setup DB
    db = SessionLocal()
    consumer_db = SessionLocal()
    outbox_worker = None
    consumer_worker = None
    
    try:
        # 2. Setup Workers in background threads
        # Outbox Worker
        outbox_worker = OutboxWorker()
        outbox_thread = threading.Thread(target=outbox_worker.start, args=(0.1,), daemon=True)
        outbox_thread.start()
    
        # Consumer Worker
        finance_repo = FinanceRepository(consumer_db)
        finance_service = FinanceService(finance_repo)
        finance_consumer = FinanceEventConsumer(consumer_db, finance_service)
    
        unique_group_id = f"e2e_finance_group_{uuid.uuid4().hex}"
        consumer_worker = ConsumerWorker(unique_group_id, ["admissions.students"], finance_consumer)
        consumer_thread = threading.Thread(target=consumer_worker.start, daemon=True)
        consumer_thread.start()
    
        # Wait for consumer to subscribe
        time.sleep(1)
    
        # 3. Trigger Business Logic (Admit Student)
        admissions_repo = AdmissionsRepository(db)
        admissions_service = AdmissionsService(admissions_repo)
    
        correlation_id = str(uuid.uuid4())
        student = admissions_service.admit_student(
            first_name="End2End",
            last_name="Tester",
            program="Computer Science",
            correlation_id=correlation_id
        )
    
        # Wait for the Outbox worker to sweep and publish, and Consumer to consume
        # Deterministic waiting
        timeout_at = time.time() + 10.0
        invoice = None
        inbox = None
        outbox = None
        
        while time.time() < timeout_at:
            db.expire_all() # refresh session state
            
            # Explicitly start a transaction block/commit if necessary to fetch fresh data, or just close/reopen
            if not outbox:
                outbox = db.query(OutboxMessage).filter_by(topic="admissions.students").first()
            if not invoice:
                invoice = db.query(InvoiceModel).filter_by(student_id=student.id).first()
            if outbox and not inbox:
                inbox = db.query(InboxMessage).filter_by(topic="admissions.students", id=outbox.id).first()
                
            if invoice and inbox:
                break
            time.sleep(0.1)
    
        # 4. Verify End-to-End Results
        assert outbox is not None
        assert outbox.processed is True
    
        # Check Finance Consumer caught the event and generated an Invoice
        assert invoice is not None
        assert invoice.amount == 500.00
        assert invoice.reason == "Admission Fee"
    
        # Check Idempotency Inbox
        assert inbox is not None
        assert inbox.id == outbox.id
    finally:
        if outbox_worker:
            outbox_worker.stop()
        if consumer_worker:
            consumer_worker.stop()
        if 'outbox_thread' in locals() and outbox_thread.is_alive():
            outbox_thread.join(timeout=1.0)
        if 'consumer_thread' in locals() and consumer_thread.is_alive():
            consumer_thread.join(timeout=1.0)
        db.close()
        consumer_db.close()
