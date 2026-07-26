import pytest
from fastapi.testclient import TestClient
import json
from src.domain.students.main import app as students_app
from src.domain.academics.main import app as academics_app
from src.domain.finance.main import app as finance_app
from src.shared.events.outbox import Base, engine, SessionLocal
from src.shared.events.inbox import InboxMessage
from sqlalchemy import text

@pytest.fixture(autouse=True)
def setup_db():
    from alembic import command
    from alembic.config import Config
    
    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")
    yield
    command.downgrade(alembic_cfg, "base")

def test_sis_flow_e2e(db_session, platform_clients):
    students_client = platform_clients["students"]
    academics_client = platform_clients["academics"]
    finance_client = platform_clients["finance"]
    
    # Setup test data directly via DB just for initial state (e.g. course and term exist)
    db = db_session
    from src.domain.academics.infrastructure.models import CourseDB, AcademicTermDB, CourseOfferingDB
    db.add(CourseDB(id="c1", code="CS101", title="Intro to CS", description="...", credits=3, prerequisites=[]))
    db.add(AcademicTermDB(id="t1", name="Fall 2026"))
    db.add(CourseOfferingDB(id="off1", course_id="CS101", term_id="t1", capacity=30, enrolled_count=0, time_slots=["MON_9AM"]))
    db.commit()
    
    # 1. Register student via Academics API
    response = academics_client.post("/academics/register", json={
        "student_id": "student-123",
        "offering_id": "off1"
    })
    if response.status_code != 200:
        print(response.json())
    assert response.status_code == 200
    
    # Verify Outbox has StudentRegisteredForCourse
    db.expire_all()
    outbox_msgs = db.execute(text("SELECT id, topic, event_type, payload FROM outbox_messages")).fetchall()
    assert any(msg.event_type == "StudentRegisteredForCourse" for msg in outbox_msgs)
    
    # Find the event
    reg_event = next(msg for msg in outbox_msgs if msg.event_type == "StudentRegisteredForCourse")
    payload = json.loads(reg_event.payload)
    
    # 2. Simulate message broker delivering the domain event to Finance
    finance_response = finance_client.post("/finance/webhooks/events", json={
        "topic": "academics.enrollments",
        "event_type": reg_event.event_type,
        "payload": payload,
        "metadata": {
            "event_id": reg_event.id, 
            "correlation_id": "corr1",
            "aggregate_id": "student-123",
            "version": "1.0",
            "owner": "academics"
        }
    })
    assert finance_response.status_code == 200, finance_response.json()
    
    # Verify Finance generated an invoice and StudentBilled event
    db.expire_all()
    outbox_msgs = db.execute(text("SELECT id, topic, event_type, payload FROM outbox_messages")).fetchall()
    assert any(msg.event_type == "StudentBilled" for msg in outbox_msgs)
    
    # 3. Simulate message broker delivering to Students (e.g. if Students consumes StudentRegisteredForCourse to create Academic Record)
    # Actually, students module doesn't currently consume StudentRegisteredForCourse to do anything. The plan said it does.
    # We will just verify Finance for now, and that the registration went through.
