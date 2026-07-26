"""
Phase 4: AI, Analytics, Automation & Prediction
Test Suite — 36 tests across all 6 intelligence engines
"""

import pytest
import json
from datetime import date, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from fastapi import FastAPI

from src.shared.events.outbox import Base

import src.domain.analytics.infrastructure.models
import src.shared.events.audit

from src.domain.analytics.application.intelligence_service import AnalyticsIntelligenceService
from src.domain.analytics.presentation.intelligence_api import router, get_db
from src.domain.analytics.infrastructure.models import (
    KPIStatus, PredictionStatus, AutomationStatus, AutomationExecutionStatus,
    RecommendationStatus, AIQueryStatus, NotificationWorkflowStatus, WorkflowExecutionStatus,
)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def engine():
    _engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=_engine)
    yield _engine


@pytest.fixture
def db(engine):
    Session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            try:
                conn.execute(table.delete())
            except Exception:
                pass
    session = Session()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def svc(db):
    return AnalyticsIntelligenceService(db)


@pytest.fixture
def client(db):
    app = FastAPI()
    app.include_router(router)
    def override_db():
        yield db
    app.dependency_overrides[get_db] = override_db
    return TestClient(app)


# ── Helpers ───────────────────────────────────────────────────────────────────

def make_kpi(svc, code="ATT-001", category="ACADEMIC"):
    return svc.create_kpi({
        "kpi_code": code,
        "name": "Attendance Rate",
        "category": category,
        "source_domain": "ATTENDANCE",
        "unit": "%",
        "warning_threshold": 75.0,
        "critical_threshold": 65.0,
        "higher_is_better": True,
    })


def make_prediction_model(svc, code="PM-001"):
    return svc.register_prediction_model({
        "model_code": code,
        "name": "Attendance Risk Model",
        "prediction_domain": "ATTENDANCE",
        "algorithm": "RANDOM_FOREST",
        "version": "1.0",
        "accuracy": 0.87,
    })


def make_automation_rule(svc, code="RULE-001"):
    return svc.create_automation_rule({
        "rule_code": code,
        "name": "Low Attendance Alert",
        "trigger_type": "THRESHOLD",
        "action_type": "SEND_NOTIFICATION",
        "trigger_config": json.dumps({"kpi_code": "ATT-001", "threshold": 75}),
        "action_config": json.dumps({"channel": "SMS", "template": "LOW_ATTENDANCE"}),
        "priority": 2,
        "source_domain": "ATTENDANCE",
        "created_by": "PRINCIPAL",
    })


# ════════════════════════════════════════════════════════════════════════
# ENGINE 1: Analytics Engine
# ════════════════════════════════════════════════════════════════════════

def test_create_kpi(svc):
    kpi = make_kpi(svc)
    assert kpi.id is not None
    assert kpi.kpi_code == "ATT-001"
    assert float(kpi.warning_threshold) == 75.0

def test_kpi_snapshot_healthy(svc):
    kpi = make_kpi(svc, "ATT-H")
    snap = svc.record_kpi_snapshot(kpi.id, 92.0, date.today())
    assert snap.status == KPIStatus.HEALTHY
    assert float(snap.value) == 92.0

def test_kpi_snapshot_warning(svc):
    kpi = make_kpi(svc, "ATT-W")
    snap = svc.record_kpi_snapshot(kpi.id, 72.0, date.today())
    assert snap.status == KPIStatus.WARNING

def test_kpi_snapshot_critical(svc):
    kpi = make_kpi(svc, "ATT-C")
    snap = svc.record_kpi_snapshot(kpi.id, 60.0, date.today())
    assert snap.status == KPIStatus.CRITICAL

def test_kpi_trend(svc):
    kpi = make_kpi(svc, "FIN-001")
    for i in range(5):
        svc.record_kpi_snapshot(kpi.id, 80.0 + i, date.today() - timedelta(days=4 - i))
    trend = svc.get_kpi_trend(kpi.id, days=30)
    assert len(trend) == 5

def test_kpi_health_summary(svc):
    kpi1 = make_kpi(svc, "HEALTH-1")
    kpi2 = make_kpi(svc, "HEALTH-2")
    svc.record_kpi_snapshot(kpi1.id, 90.0, date.today())
    svc.record_kpi_snapshot(kpi2.id, 60.0, date.today())
    summary = svc.get_kpi_health_summary()
    assert "total" in summary
    assert "health_score" in summary
    assert summary["total"] >= 2

def test_create_dashboard_with_widgets(svc):
    kpi = make_kpi(svc, "DASH-KPI")
    dashboard = svc.create_dashboard(
        data={"dashboard_code": "PRINCIPAL-DASH", "name": "Principal Dashboard",
              "target_role": "PRINCIPAL", "created_by": "ADMIN"},
        widgets=[
            {"widget_type": "KPI_CARD", "title": "Attendance", "kpi_id": kpi.id,
             "position_x": 0, "position_y": 0, "width": 4, "height": 3},
            {"widget_type": "CHART", "title": "Fee Collection Trend",
             "position_x": 4, "position_y": 0, "width": 8, "height": 3},
        ],
    )
    assert dashboard.id is not None
    assert len(dashboard.widgets) == 2


# ════════════════════════════════════════════════════════════════════════
# ENGINE 2: Prediction Engine
# ════════════════════════════════════════════════════════════════════════

def test_register_prediction_model(svc):
    model = make_prediction_model(svc)
    assert model.id is not None
    assert model.prediction_domain.value == "ATTENDANCE"
    assert float(model.accuracy) == 0.87

def test_submit_prediction_job(svc):
    model = make_prediction_model(svc, "PM-002")
    job = svc.submit_prediction_job(
        job_number="JOB-001",
        model_id=model.id,
        input_payload={"student_ids": ["S001", "S002"], "month": "2024-04"},
        requested_by="SYSTEM",
    )
    assert job.status == PredictionStatus.QUEUED
    assert job.model_id == model.id

def test_run_prediction_job_with_results(svc):
    model = make_prediction_model(svc, "PM-003")
    job = svc.submit_prediction_job("JOB-002", model.id, {})
    completed = svc.run_prediction_job(job.id, [
        {"entity_id": "S001", "entity_type": "STUDENT",
         "predicted_label": "HIGH_RISK", "confidence_score": 0.91},
        {"entity_id": "S002", "entity_type": "STUDENT",
         "predicted_label": "LOW_RISK", "confidence_score": 0.85},
    ])
    assert completed.status == PredictionStatus.COMPLETED
    results = svc.get_job_results(job.id)
    assert len(results) == 2

def test_cannot_run_completed_job(svc):
    model = make_prediction_model(svc, "PM-004")
    job = svc.submit_prediction_job("JOB-003", model.id, {})
    svc.run_prediction_job(job.id, [])
    with pytest.raises(ValueError, match="already COMPLETED"):
        svc.run_prediction_job(job.id, [])

def test_submit_job_invalid_model(svc):
    with pytest.raises(ValueError, match="not found"):
        svc.submit_prediction_job("JOB-BAD", "NONEXISTENT", {})


# ════════════════════════════════════════════════════════════════════════
# ENGINE 3: Automation Engine
# ════════════════════════════════════════════════════════════════════════

def test_create_and_activate_rule(svc):
    rule = make_automation_rule(svc)
    assert rule.status == AutomationStatus.DRAFT
    activated = svc.activate_automation_rule(rule.id, "ADMIN")
    assert activated.status == AutomationStatus.ACTIVE

def test_trigger_active_rule(svc):
    rule = make_automation_rule(svc, "RULE-002")
    svc.activate_automation_rule(rule.id, "ADMIN")
    execution = svc.trigger_automation_rule(
        rule.id, {"kpi_value": 68.5, "class": "5A"}
    )
    assert execution.status == AutomationExecutionStatus.TRIGGERED

def test_cannot_trigger_inactive_rule(svc):
    rule = make_automation_rule(svc, "RULE-003")
    # still DRAFT
    with pytest.raises(ValueError, match="not ACTIVE"):
        svc.trigger_automation_rule(rule.id, {})

def test_complete_execution_success(svc):
    rule = make_automation_rule(svc, "RULE-004")
    svc.activate_automation_rule(rule.id, "ADMIN")
    exe = svc.trigger_automation_rule(rule.id, {"trigger": "test"})
    completed = svc.complete_execution(exe.id, success=True, result={"sms_sent": 42})
    assert completed.status == AutomationExecutionStatus.SUCCEEDED
    assert completed.duration_ms is not None

def test_complete_execution_failure(svc):
    rule = make_automation_rule(svc, "RULE-005")
    svc.activate_automation_rule(rule.id, "ADMIN")
    exe = svc.trigger_automation_rule(rule.id, {})
    completed = svc.complete_execution(exe.id, success=False, error="SMS gateway timeout")
    assert completed.status == AutomationExecutionStatus.FAILED
    assert "timeout" in completed.error_message


# ════════════════════════════════════════════════════════════════════════
# ENGINE 4: Recommendation Engine
# ════════════════════════════════════════════════════════════════════════

def test_create_and_review_recommendation(svc):
    rec = svc.create_recommendation({
        "domain": "INTERVENTION",
        "title": "At-Risk Student: Arjun Kumar (Class 7B)",
        "description": "Attendance dropped below 70% for 3 consecutive weeks",
        "rationale": "Historical data shows attendance < 70% correlates with exam failure",
        "confidence": 0.89,
        "target_entity_id": "STUDENT-007",
        "target_entity_type": "STUDENT",
    })
    assert rec.status == RecommendationStatus.PENDING

    accepted = svc.review_recommendation(rec.id, "ACCEPTED", "COUNSELLOR", "Will schedule meeting")
    assert accepted.status == RecommendationStatus.ACCEPTED
    assert accepted.reviewed_by == "COUNSELLOR"

def test_cannot_re_review_recommendation(svc):
    rec = svc.create_recommendation({
        "domain": "STAFFING", "title": "Add Science Teacher",
        "confidence": 0.75,
    })
    svc.review_recommendation(rec.id, "REJECTED", "PRINCIPAL")
    with pytest.raises(ValueError, match="already REJECTED"):
        svc.review_recommendation(rec.id, "ACCEPTED", "PRINCIPAL")

def test_recommendation_feedback(svc):
    rec = svc.create_recommendation({
        "domain": "PROCUREMENT", "title": "Reorder A4 Paper",
        "confidence": 0.92, "target_entity_type": "INVENTORY",
    })
    svc.review_recommendation(rec.id, "ACCEPTED", "STORE_MANAGER")
    fb = svc.add_recommendation_feedback(rec.id, {
        "feedback_by": "STORE_MANAGER",
        "was_helpful": True,
        "outcome": "Ordered 500 reams, avoided stockout",
        "outcome_value": 1.0,
    })
    assert fb.was_helpful is True


# ════════════════════════════════════════════════════════════════════════
# ENGINE 5: AI Assistant Gateway
# ════════════════════════════════════════════════════════════════════════

def test_submit_and_answer_ai_query(svc):
    query = svc.submit_ai_query(
        user_id="PRINCIPAL-001",
        query_text="What is the average attendance rate in Class 7 this month?",
        user_role="PRINCIPAL",
    )
    assert query.status == AIQueryStatus.PENDING
    assert query.query_number.startswith("AIQ-")

    answered = svc.answer_ai_query(
        query_id=query.id,
        answer_text="The average attendance in Class 7 this month is 78.3%",
        answer_data={"value": 78.3, "unit": "%", "class": "7"},
        sources=["attendance.records", "timetable.sessions"],
        model_used="gemini-pro",
        prompt_tokens=120, completion_tokens=45, latency_ms=820,
    )
    assert answered.status == AIQueryStatus.ANSWERED
    assert "78.3" in answered.answer_text

def test_fail_ai_query(svc):
    query = svc.submit_ai_query("U002", "How many buses are running today?")
    failed = svc.fail_ai_query(query.id, "Transport domain service unavailable")
    assert failed.status == AIQueryStatus.FAILED

def test_rate_ai_query(svc):
    query = svc.submit_ai_query("U003", "Show me the fee collection summary")
    svc.answer_ai_query(query.id, "Total fee collected: ₹12,45,000", model_used="gemini-pro")
    rated = svc.rate_ai_query(query.id, 5)
    assert rated.feedback_score == 5

def test_rate_out_of_range_raises(svc):
    query = svc.submit_ai_query("U004", "Test query")
    with pytest.raises(ValueError, match="between 1 and 5"):
        svc.rate_ai_query(query.id, 6)


# ════════════════════════════════════════════════════════════════════════
# ENGINE 6: Notification Orchestrator
# ════════════════════════════════════════════════════════════════════════

def test_create_and_activate_workflow(svc):
    wf = svc.create_workflow(
        data={
            "workflow_code": "WF-ATT-ALERT",
            "name": "Attendance Alert Workflow",
            "trigger_event": "ATTENDANCE_BELOW_75",
            "source_domain": "ATTENDANCE",
            "created_by": "ADMIN",
            "cooldown_hours": 24,
        },
        steps=[
            {"step_name": "Send SMS to Parent", "action_type": "SEND_NOTIFICATION",
             "action_config": json.dumps({"channel": "SMS", "template": "ATT_ALERT_PARENT"})},
            {"step_name": "Notify Class Teacher", "action_type": "SEND_NOTIFICATION",
             "delay_minutes": 60,
             "action_config": json.dumps({"channel": "IN_APP", "role": "CLASS_TEACHER"})},
            {"step_name": "Escalate to Counsellor", "action_type": "ESCALATE",
             "delay_minutes": 1440, "is_escalation": True,
             "action_config": json.dumps({"role": "COUNSELLOR"})},
        ],
    )
    assert len(wf.steps) == 3
    activated = svc.activate_workflow(wf.id)
    assert activated.status == NotificationWorkflowStatus.ACTIVE

def test_cannot_activate_empty_workflow(svc):
    wf = svc.create_workflow(
        data={"workflow_code": "WF-EMPTY", "name": "Empty Workflow",
              "trigger_event": "TEST_EVENT"},
        steps=[],
    )
    with pytest.raises(ValueError, match="at least one step"):
        svc.activate_workflow(wf.id)

def test_trigger_workflow_execution(svc):
    wf = svc.create_workflow(
        data={"workflow_code": "WF-FEE", "name": "Fee Due Reminder",
              "trigger_event": "FEE_DUE_7DAYS"},
        steps=[{"step_name": "Send Reminder", "action_type": "SEND_NOTIFICATION",
                "action_config": json.dumps({"channel": "EMAIL"})}],
    )
    svc.activate_workflow(wf.id)
    execution = svc.trigger_workflow(
        workflow_id=wf.id,
        trigger_payload={"student_id": "S001", "amount_due": 15000},
        entity_id="S001", entity_type="STUDENT",
    )
    assert execution.status == WorkflowExecutionStatus.TRIGGERED
    assert execution.total_steps == 1

def test_advance_workflow_to_completion(svc):
    wf = svc.create_workflow(
        data={"workflow_code": "WF-COMPLETE", "name": "Single Step WF",
              "trigger_event": "TEST_TRIGGER"},
        steps=[{"step_name": "Notify", "action_type": "SEND_NOTIFICATION",
                "action_config": "{}"}],
    )
    svc.activate_workflow(wf.id)
    exe = svc.trigger_workflow(wf.id, {})
    advanced = svc.advance_workflow_execution(exe.id, step_succeeded=True)
    assert advanced.status == WorkflowExecutionStatus.COMPLETED
    assert advanced.steps_completed == 1

def test_workflow_fails_on_step_failure(svc):
    wf = svc.create_workflow(
        data={"workflow_code": "WF-FAIL", "name": "Failing WF",
              "trigger_event": "FAILURE_TEST"},
        steps=[{"step_name": "Fail Step", "action_type": "CALL_WEBHOOK",
                "action_config": "{}"}],
    )
    svc.activate_workflow(wf.id)
    exe = svc.trigger_workflow(wf.id, {})
    result = svc.advance_workflow_execution(exe.id, step_succeeded=False, error="Webhook timeout")
    assert result.status == WorkflowExecutionStatus.FAILED
    assert result.steps_failed == 1


# ════════════════════════════════════════════════════════════════════════
# CROSS-ENGINE: Platform Intelligence Summary
# ════════════════════════════════════════════════════════════════════════

def test_platform_intelligence_summary(svc):
    summary = svc.get_platform_intelligence_summary()
    assert "analytics" in summary
    assert "automation" in summary
    assert "recommendations" in summary
    assert "notifications" in summary
    assert "ai_assistant" in summary
    assert "predictions" in summary
    assert "health_score" in summary["analytics"]


# ════════════════════════════════════════════════════════════════════════
# API Integration Tests
# ════════════════════════════════════════════════════════════════════════

def test_api_create_kpi_and_snapshot(client):
    kpi = client.post("/intelligence/v1/kpis", json={
        "kpi_code": "API-ATT-001",
        "name": "API Attendance",
        "category": "ACADEMIC",
        "source_domain": "ATTENDANCE",
        "unit": "%",
        "warning_threshold": 75.0,
        "critical_threshold": 65.0,
    })
    assert kpi.status_code == 201
    kpi_id = kpi.json()["id"]

    snap = client.post(f"/intelligence/v1/kpis/{kpi_id}/snapshots", json={
        "value": 88.5,
        "snapshot_date": str(date.today()),
    })
    assert snap.status_code == 201
    assert snap.json()["status"] == "HEALTHY"

def test_api_prediction_lifecycle(client):
    model = client.post("/intelligence/v1/predictions/models", json={
        "model_code": "API-PM-001",
        "name": "API Model",
        "prediction_domain": "FEE_DEFAULT",
        "algorithm": "GRADIENT_BOOST",
        "accuracy": 0.91,
    })
    assert model.status_code == 201

    job = client.post("/intelligence/v1/predictions/jobs", json={
        "job_number": "API-JOB-001",
        "model_id": model.json()["id"],
        "input_payload": {"student_ids": ["S010"]},
    })
    assert job.status_code == 201
    assert job.json()["status"] == "QUEUED"

def test_api_automation_rule_lifecycle(client):
    rule = client.post("/intelligence/v1/automation/rules", json={
        "rule_code": "API-RULE-001",
        "name": "API Test Rule",
        "trigger_type": "EVENT",
        "action_type": "SEND_NOTIFICATION",
        "created_by": "ADMIN",
    })
    assert rule.status_code == 201
    rule_id = rule.json()["id"]

    activated = client.post(f"/intelligence/v1/automation/rules/{rule_id}/activate",
                            params={"activated_by": "ADMIN"})
    assert activated.json()["status"] == "ACTIVE"

def test_api_ai_query(client):
    query = client.post("/intelligence/v1/ai/queries", json={
        "user_id": "P001",
        "query_text": "How many students defaulted on fees this month?",
        "user_role": "CFO",
    })
    assert query.status_code == 201
    qid = query.json()["id"]

    answered = client.post(f"/intelligence/v1/ai/queries/{qid}/answer", json={
        "answer_text": "12 students defaulted this month totaling ₹1,80,000",
        "model_used": "gemini-1.5-pro",
        "latency_ms": 540,
    })
    assert answered.json()["status"] == "ANSWERED"

def test_api_intelligence_summary(client):
    r = client.get("/intelligence/v1/summary")
    assert r.status_code == 200
    data = r.json()
    assert "analytics" in data

def test_api_workflow_full_lifecycle(client):
    wf = client.post("/intelligence/v1/workflows", json={
        "workflow_code": "API-WF-001",
        "name": "API Attendance Alert",
        "trigger_event": "ATTENDANCE_DROP",
        "steps": [
            {"step_name": "Notify Parent", "action_type": "SEND_NOTIFICATION"},
        ],
    })
    assert wf.status_code == 201
    wf_id = wf.json()["id"]

    activated = client.post(f"/intelligence/v1/workflows/{wf_id}/activate")
    assert activated.json()["status"] == "ACTIVE"

    exe = client.post(f"/intelligence/v1/workflows/{wf_id}/trigger", json={
        "trigger_payload": {"student_id": "S001"},
        "entity_id": "S001",
        "entity_type": "STUDENT",
    })
    assert exe.status_code == 201
    assert exe.json()["status"] == "TRIGGERED"
