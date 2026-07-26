import pytest
import uuid
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from src.domain.crm.application.services import CRMService
from src.domain.crm.infrastructure.repositories import CRMRepository
from src.domain.crm.infrastructure.models import (
    LeadDB, OpportunityDB, WorkflowDefinitionDB, WorkflowStateDB,
    WorkflowTransitionDB, SLAConfigurationDB, SupportTicketDB,
    FeatureUsageDB, HealthRuleDB, CustomerHealthDB
)
from src.shared.events.outbox import SessionLocal


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def crm_repo(db_session):
    return CRMRepository(db_session)


@pytest.fixture
def crm_service(crm_repo):
    return CRMService(crm_repo)


def test_crm_leads_and_workflow(db_session: Session, crm_service: CRMService):
    """Test lead CRUD, activity log, and workflow state changes."""
    lead = crm_service.create_lead(
        first_name="John",
        last_name="Doe",
        email="john.doe@example.com",
        source="website",
        correlation_id=str(uuid.uuid4())
    )
    assert lead.id is not None
    assert lead.status == "new"

    # Verify unified activity timeline entry was written
    timeline = crm_service.get_timeline("lead", lead.id)
    assert len(timeline) >= 1
    assert timeline[0].event_type == "LeadCreated"

    # Define a custom pipeline definition
    wf = WorkflowDefinitionDB(id=str(uuid.uuid4()), name="Lead Pipeline", code="lead_pipeline")
    db_session.add(wf)
    db_session.commit()

    s_new = WorkflowStateDB(id=str(uuid.uuid4()), workflow_definition_id=wf.id, code="new", name="New")
    s_contacted = WorkflowStateDB(id=str(uuid.uuid4()), workflow_definition_id=wf.id, code="contacted", name="Contacted")
    db_session.add_all([s_new, s_contacted])
    db_session.commit()

    t1 = WorkflowTransitionDB(id=str(uuid.uuid4()), workflow_definition_id=wf.id, from_state_id=s_new.id, to_state_id=s_contacted.id, name="Contact Lead")
    db_session.add(t1)
    db_session.commit()

    # Transition lead status
    lead_updated = crm_service.update_status(lead.id, "contacted", str(uuid.uuid4()))
    assert lead_updated is not None
    assert lead_updated.status == "contacted"


def test_crm_opportunities_and_tickets(db_session: Session, crm_service: CRMService):
    """Test opportunity aggregation under lead and support ticket creation."""
    lead = crm_service.create_lead(
        first_name="Jane",
        last_name="Smith",
        email="jane.smith@example.com",
        source="organic",
        correlation_id=str(uuid.uuid4())
    )

    opp = crm_service.create_opportunity(
        lead_id=lead.id,
        name="Enterprise Subscription",
        expected_revenue=5000.00,
        correlation_id=str(uuid.uuid4())
    )
    assert opp.id is not None
    assert opp.stage == "QUALIFICATION"

    # Ticket creation
    ticket = SupportTicketDB(
        id=str(uuid.uuid4()),
        customer_id="tenant_school_1",
        title="Timetable Error",
        category="timetables",
        priority="HIGH",
        status="NEW"
    )
    crm_repo = CRMRepository(db_session)
    crm_repo.save_ticket(ticket)

    fetched_ticket = crm_repo.get_ticket(ticket.id)
    assert fetched_ticket is not None
    assert fetched_ticket.title == "Timetable Error"
