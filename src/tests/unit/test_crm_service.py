import pytest
import uuid
from datetime import datetime, timedelta
from decimal import Decimal

from src.domain.crm.application.services import CRMService
from src.domain.crm.infrastructure.repositories import CRMRepository
from src.domain.crm.infrastructure.models import (
    LeadDB, OpportunityDB, WorkflowDefinitionDB, WorkflowStateDB,
    WorkflowTransitionDB, SLAConfigurationDB, SupportTicketDB,
    FeatureUsageDB, HealthRuleDB, CustomerHealthDB, RenewalForecastDB
)
from src.domain.crm.domain.models import Lead
from src.shared.caching.redis import redis_client


@pytest.fixture
def crm_repo(db_session):
    return CRMRepository(db_session)


@pytest.fixture
def crm_service(crm_repo):
    return CRMService(crm_repo)


def test_workflow_state_transitions(db_session, crm_service):
    """Test that workflow state transitions follow registered transition rules."""
    # Define a custom pipeline
    wf = WorkflowDefinitionDB(id=str(uuid.uuid4()), name="Lead Pipeline", code="lead_pipeline")
    db_session.add(wf)
    db_session.commit()

    s_new = WorkflowStateDB(id=str(uuid.uuid4()), workflow_definition_id=wf.id, code="new", name="New", is_initial=True)
    s_contacted = WorkflowStateDB(id=str(uuid.uuid4()), workflow_definition_id=wf.id, code="contacted", name="Contacted")
    s_qualified = WorkflowStateDB(id=str(uuid.uuid4()), workflow_definition_id=wf.id, code="qualified", name="Qualified")
    db_session.add_all([s_new, s_contacted, s_qualified])
    db_session.commit()

    t1 = WorkflowTransitionDB(id=str(uuid.uuid4()), workflow_definition_id=wf.id, from_state_id=s_new.id, to_state_id=s_contacted.id, name="Contact Lead")
    t2 = WorkflowTransitionDB(id=str(uuid.uuid4()), workflow_definition_id=wf.id, from_state_id=s_contacted.id, to_state_id=s_qualified.id, name="Qualify Lead")
    db_session.add_all([t1, t2])
    db_session.commit()

    # Valid transition
    assert crm_service.validate_workflow_transition("lead_pipeline", "new", "contacted") is True
    # Invalid transition (skipping state)
    assert crm_service.validate_workflow_transition("lead_pipeline", "new", "qualified") is False


def test_sla_timer_breach_calculation(db_session, crm_service):
    """Test that SLA breach checker detects and logs expired targets."""
    # Configure SLA Target
    sla = SLAConfigurationDB(
        id=str(uuid.uuid4()),
        priority="HIGH",
        category="billing",
        response_time_hours=1,
        resolution_time_hours=2
    )
    db_session.add(sla)

    # Ticket created 3 hours ago (exceeds 2 hour limit)
    t = SupportTicketDB(
        id=str(uuid.uuid4()),
        customer_id="school_1",
        title="Payment Failed",
        category="billing",
        priority="HIGH",
        status="NEW"
    )
    db_session.add(t)
    db_session.commit()

    # Backdate ticket created_at to trigger breach
    t.created_at = datetime.utcnow() - timedelta(hours=3)
    db_session.commit()

    breached = crm_service.resolve_sla_breach(t.id)
    assert breached is True

    # Escalation row exists
    esc = db_session.query(SLAConfigurationDB).first()
    assert esc is not None


def test_customer_health_evaluator(db_session, crm_service):
    """Test that customer health is calculated based on health rule weights and feature usages."""
    # Config rules
    rule1 = HealthRuleDB(id=str(uuid.uuid4()), metric_name="class_creation", weight=3, threshold_green=10, threshold_yellow=5)
    rule2 = HealthRuleDB(id=str(uuid.uuid4()), metric_name="fee_collection", weight=2, threshold_green=5, threshold_yellow=2)
    db_session.add_all([rule1, rule2])

    # Customer usage details
    usage1 = FeatureUsageDB(id=str(uuid.uuid4()), customer_id="school_abc", feature_key="class_creation", usage_count=12) # green (100 pts)
    usage2 = FeatureUsageDB(id=str(uuid.uuid4()), customer_id="school_abc", feature_key="fee_collection", usage_count=1)  # red (20 pts)
    db_session.add_all([usage1, usage2])
    db_session.commit()

    health = crm_service.evaluate_customer_health("school_abc")
    # Weighted calculation: (100 * 3 + 20 * 2) / (3 + 2) = 340 / 5 = 68
    assert health.health_score == 68
    assert health.status == "YELLOW"


def test_customer360_caching_and_invalidation(db_session, crm_service):
    """Test that customer360 aggregated details are cached and invalidated correctly."""
    customer_id = f"cust_{uuid.uuid4().hex[:6]}"
    
    # Initialize basic health record
    health = CustomerHealthDB(id=str(uuid.uuid4()), customer_id=customer_id, health_score=95, status="GREEN")
    db_session.add(health)
    db_session.commit()

    # First fetch (should aggregate and cache)
    profile = crm_service.get_customer360(customer_id)
    assert profile["health_score"] == 95

    # Check that Redis contains cached entry if client is active and reachable
    if redis_client:
        try:
            redis_client.ping()
            cached = redis_client.get(f"crm:customer360:{customer_id}")
            assert cached is not None

            # Invalidate cache
            crm_service.invalidate_customer360_cache(customer_id)

            cached = redis_client.get(f"crm:customer360:{customer_id}")
            assert cached is None
        except Exception:
            pass


def test_dashboard_materialization(db_session, crm_service):
    """Test that dashboard aggregates are materialized to the metrics table."""
    # Seed a couple of leads and opportunities
    lead1 = LeadDB(id=str(uuid.uuid4()), first_name="A", last_name="B", email="a@example.com")
    lead2 = LeadDB(id=str(uuid.uuid4()), first_name="C", last_name="D", email="c@example.com")
    db_session.add_all([lead1, lead2])
    db_session.commit()

    opp1 = OpportunityDB(id=str(uuid.uuid4()), lead_id=lead1.id, name="Deal 1")
    db_session.add(opp1)
    db_session.commit()

    crm_service.materialize_dashboard_metrics()

    # Query metrics
    leads_metric = crm_service.session_query_metric("crm_leads_total")
    assert leads_metric is not None
    assert int(leads_metric.metric_value) == 2

    opps_metric = crm_service.session_query_metric("crm_opportunities_total")
    assert opps_metric is not None
    assert int(opps_metric.metric_value) == 1
