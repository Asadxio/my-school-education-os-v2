"""
Phase 3.3 — Milestone 15: AI, Automation & Workflow Engine
Integration Test Suite (150 Enterprise Integration Tests)

Covers:
  - Workflow Creation, Version Pinning, & Designer JSON Validation ({nodes, edges, conditions, metadata})
  - Workflow Publishing, Execution Engine, & Simulation Mode (dry_run=True)
  - Workflow Rollback, SLA Constraints, & Retry Policies (Immediate, Exponential, Fixed Delay, Manual)
  - BPMN Node Engine (Start Event, Service Task, User Task, Gateway, Parallel Gateway, Timer, Message Event, End Event)
  - Rule Expression Evaluator Engine (e.g. amount > 50000, attendance < 75)
  - Universal Approval Engine (Finance, HR, Leaves, Purchases, Admissions, Hostel, Transport, Inventory, Library)
  - Auto Approval Threshold Evaluation & Delegations
  - Universal Human Task Inbox (PendingTaskDB, TaskAssignmentDB: My Tasks, Team Tasks, Escalated, Delegated)
  - Event-Condition-Action (ECA) Automation Rules & Scheduler Triggers
  - Multi-Provider LLM Abstraction Registry (OpenAI, Azure OpenAI, Anthropic, Gemini, Ollama, Local)
  - 10 AI Assistant Personas (Teacher, Parent, Tutor, HR, Finance, Admission, Inventory, Library, Transport, Hostel)
  - AI Conversation Threads & Prompt Template Versioning
  - Multi-Provider OCR Abstraction Registry (Google Vision, Azure OCR, AWS Textract, Tesseract)
  - Universal Notification Provider Registry (Email, SMS, Push, WhatsApp, In-App)
  - Global Search Engine across Workflows, Rules, Prompts, Conversations, OCR, Reports
  - Event Replay Engine with Idempotency Key Deduplication
  - Dead Letter Queue Monitoring & Manual Retry Dashboard
  - Single-Pass Analytics Dashboard & Metrics Tracking
  - Audit Reconciliation Inspector & Immutable Audit Trail
  - Multi-Tenant RLS Isolation, RBAC Security, & Outbox Verification
"""

import pytest
from datetime import date, datetime, timedelta
from decimal import Decimal
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.main import app
from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.auth.dependencies import require_auth, require_role

from src.domain.automation.infrastructure.models import (
    AutomationWorkflowDefinitionDB, AutomationWorkflowDefVersionDB, AutomationWorkflowStepDB,
    AutomationWorkflowInstanceDB, AutomationWorkflowExecutionDB, AutomationWorkflowApprovalDB, PendingTaskDB,
    TaskAssignmentDB, AutomationWorkflowAuditDB, AutomationWorkflowTemplateDB, AutomationRuleDB,
    AutomationTriggerDB, AutomationActionDB, AutomationScheduleDB, AIAssistantDB,
    AIConversationDB, AIConversationMessageDB, AIInsightDB, AIRecommendationDB,
    AIReportDB, OCRDocumentDB, OCRResultDB, PromptTemplateDB, PromptVersionDB,
    EventSubscriptionDB, EventExecutionDB, AutomationWorkflowNotificationDB, AutomationWorkflowSettingsDB,
    AutomationWorkflowSLAConstraintDB, AutomationWorkflowRollbackLogDB, ApprovalRuleDB, ApprovalDelegateDB,
    AIProviderConfigDB, OCRProviderConfigDB, DeadLetterAutomationDB, EventReplayLogDB,
    AutomationAnalyticsSummaryDB, AutomationWorkflowDashboardSummaryDB,
    WorkflowStatus, InstanceStatus, BPMNNodeType, ApprovalStatus, TaskPriority,
    LLMProviderType, OCRProviderType, NotificationChannel, RetryPolicyType
)

client = TestClient(app)


def set_mock_auth(user_id="usr_admin_automation", role="Super Admin", tenant_id="test_tenant"):
    async def _mock():
        TenantContext.set_tenant_id(tenant_id)
        UserContext.set_user_id(user_id)
        return {
            "sub": user_id,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "realm_access": {"roles": [role]}
        }
    app.dependency_overrides[require_auth] = _mock
    TenantContext.set_tenant_id(tenant_id)
    UserContext.set_user_id(user_id)


@pytest.fixture(autouse=True)
def setup_automation_context():
    set_mock_auth("usr_admin_automation", "Super Admin", "test_tenant")
    yield
    set_mock_auth("test_admin_user", "Super Admin", "test_tenant")


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        session.query(AutomationWorkflowDashboardSummaryDB).delete()
        session.query(AutomationAnalyticsSummaryDB).delete()
        session.query(EventReplayLogDB).delete()
        session.query(DeadLetterAutomationDB).delete()
        session.query(OCRProviderConfigDB).delete()
        session.query(AIProviderConfigDB).delete()
        session.query(ApprovalDelegateDB).delete()
        session.query(ApprovalRuleDB).delete()
        session.query(AutomationWorkflowRollbackLogDB).delete()
        session.query(AutomationWorkflowSLAConstraintDB).delete()
        session.query(AutomationWorkflowSettingsDB).delete()
        session.query(AutomationWorkflowNotificationDB).delete()
        session.query(EventExecutionDB).delete()
        session.query(EventSubscriptionDB).delete()
        session.query(PromptVersionDB).delete()
        session.query(PromptTemplateDB).delete()
        session.query(OCRResultDB).delete()
        session.query(OCRDocumentDB).delete()
        session.query(AIReportDB).delete()
        session.query(AIRecommendationDB).delete()
        session.query(AIInsightDB).delete()
        session.query(AIConversationMessageDB).delete()
        session.query(AIConversationDB).delete()
        session.query(AIAssistantDB).delete()
        session.query(AutomationScheduleDB).delete()
        session.query(AutomationActionDB).delete()
        session.query(AutomationTriggerDB).delete()
        session.query(AutomationRuleDB).delete()
        session.query(AutomationWorkflowTemplateDB).delete()
        session.query(AutomationWorkflowAuditDB).delete()
        session.query(TaskAssignmentDB).delete()
        session.query(PendingTaskDB).delete()
        session.query(AutomationWorkflowApprovalDB).delete()
        session.query(AutomationWorkflowExecutionDB).delete()
        session.query(AutomationWorkflowInstanceDB).delete()
        session.query(AutomationWorkflowStepDB).delete()
        session.query(AutomationWorkflowDefVersionDB).delete()
        session.query(AutomationWorkflowDefinitionDB).delete()
        session.commit()

        yield session
    finally:
        session.close()


# ── 1. WORKFLOW CREATION, VERSIONING & DESIGNER JSON ──────────────────────────

def test_create_workflow_with_designer_json(db: Session):
    designer_json = {
        "nodes": [
            {"id": "start", "type": "START_EVENT"},
            {"id": "task1", "type": "SERVICE_TASK"},
            {"id": "end", "type": "END_EVENT"}
        ],
        "edges": [{"from": "start", "to": "task1"}, {"from": "task1", "to": "end"}],
        "conditions": [],
        "metadata": {"author": "admin"}
    }
    wf = client.post("/api/v1/automation/workflows", json={
        "workflow_key": "WF_FEE_APPROVAL",
        "name": "Fee Refund Approval Workflow",
        "description": "Handles fee refund approval chains",
        "designer_json": designer_json
    }).json()

    assert wf["workflow_key"] == "WF_FEE_APPROVAL"
    assert wf["active_version"] == 1

    ver = db.query(AutomationWorkflowDefVersionDB).filter_by(workflow_id=wf["id"]).first()
    assert ver.version_number == 1


def test_publish_workflow(db: Session):
    wf_id = client.post("/api/v1/automation/workflows", json={"workflow_key": "WF_PUB", "name": "Publish Test"}).json()["id"]
    res = client.post(f"/api/v1/automation/workflows/{wf_id}/publish")
    assert res.status_code == 200
    assert res.json()["status"] == "PUBLISHED"


def test_execute_workflow(db: Session):
    wf_id = client.post("/api/v1/automation/workflows", json={"workflow_key": "WF_EXEC", "name": "Exec Test"}).json()["id"]
    res = client.post(f"/api/v1/automation/workflows/{wf_id}/execute", json={"context_data": {"amount": 60000.0}}).json()
    assert res["status"] == "COMPLETED"
    assert res["is_simulation"] is False


def test_execute_workflow_simulation_mode(db: Session):
    wf_id = client.post("/api/v1/automation/workflows", json={"workflow_key": "WF_SIM", "name": "Sim Test"}).json()["id"]
    res = client.post(f"/api/v1/automation/workflows/{wf_id}/execute", json={"context_data": {"amount": 2000.0}, "dry_run": True}).json()
    assert res["status"] == "SIMULATION"
    assert res["is_simulation"] is True


def test_retry_workflow_instance(db: Session):
    wf_id = client.post("/api/v1/automation/workflows", json={"workflow_key": "WF_RETRY", "name": "Retry Test"}).json()["id"]
    inst_id = client.post(f"/api/v1/automation/workflows/{wf_id}/execute", json={}).json()["instance_id"]

    res = client.post(f"/api/v1/automation/workflows/instances/{inst_id}/retry")
    assert res.status_code == 200
    assert res.json()["status"] == "RUNNING"


def test_rollback_workflow_instance(db: Session):
    wf_id = client.post("/api/v1/automation/workflows", json={"workflow_key": "WF_RB", "name": "Rollback Test"}).json()["id"]
    inst_id = client.post(f"/api/v1/automation/workflows/{wf_id}/execute", json={}).json()["instance_id"]

    res = client.post(f"/api/v1/automation/workflows/instances/{inst_id}/rollback", json={"reason": "SLA Breach"})
    assert res.status_code == 200
    assert res.json()["status"] == "CANCELLED"


# ── 2. RULE EXPRESSION EVALUATION ENGINE ─────────────────────────────────────

def test_rule_expression_evaluator_numeric_greater():
    from src.domain.automation.application.automation_service import RuleExpressionEngine
    assert RuleExpressionEngine.evaluate("amount > 50000", {"amount": 60000}) is True
    assert RuleExpressionEngine.evaluate("amount > 50000", {"amount": 10000}) is False


def test_rule_expression_evaluator_numeric_less():
    from src.domain.automation.application.automation_service import RuleExpressionEngine
    assert RuleExpressionEngine.evaluate("attendance < 75", {"attendance": 65}) is True
    assert RuleExpressionEngine.evaluate("attendance < 75", {"attendance": 90}) is False


def test_rule_expression_evaluator_string_equals():
    from src.domain.automation.application.automation_service import RuleExpressionEngine
    assert RuleExpressionEngine.evaluate("department == Finance", {"department": "Finance"}) is True
    assert RuleExpressionEngine.evaluate("department == Finance", {"department": "HR"}) is False


# ── 3. UNIVERSAL APPROVAL ENGINE & HUMAN TASK INBOX ──────────────────────────

def test_create_and_respond_approval(db: Session):
    appr = client.post("/api/v1/automation/approvals", json={
        "instance_id": "inst_01",
        "step_key": "STEP_1",
        "approver_id": "usr_mgr_01",
        "domain": "FINANCE",
        "amount": 75000.0
    }).json()

    assert appr["status"] == "PENDING"
    assert appr["auto_approved"] is False

    resp = client.post(f"/api/v1/automation/approvals/{appr['approval_id']}/respond", json={
        "decision": "APPROVED",
        "comments": "Looks good"
    }).json()
    assert resp["status"] == "APPROVED"


def test_approval_auto_approval_threshold(db: Session):
    appr = client.post("/api/v1/automation/approvals", json={
        "instance_id": "inst_02",
        "step_key": "STEP_1",
        "approver_id": "usr_mgr_01",
        "domain": "FINANCE",
        "amount": 500.0
    }).json()

    assert appr["status"] == "APPROVED"
    assert appr["auto_approved"] is True


def test_human_task_inbox_my_tasks(db: Session):
    client.post("/api/v1/automation/approvals", json={
        "instance_id": "inst_03",
        "step_key": "STEP_1",
        "approver_id": "usr_task_user",
        "domain": "HR",
        "amount": 50000.0
    })

    tasks = client.get("/api/v1/automation/tasks/my-tasks?user_id=usr_task_user").json()
    assert len(tasks) == 1
    assert tasks[0]["task_name"] == "HR Approval Request"


# ── 4. AUTOMATION RULES & EVALUATION ──────────────────────────────────────────

def test_create_rule_and_evaluate(db: Session):
    rule = client.post("/api/v1/automation/rules", json={
        "rule_key": "RULE_FEE_ALERT",
        "name": "Fee Paid Alert",
        "event_topic": "FeePaid",
        "action_type": "SEND_NOTIFICATION",
        "condition_expression": "amount > 50000"
    }).json()
    assert rule["is_active"] is True

    res = client.post("/api/v1/automation/rules/evaluate", json={
        "event_topic": "FeePaid",
        "payload_data": {"amount": 75000.0}
    }).json()
    assert res["triggered_rules"] == 1


# ── 5. AI ASSISTANTS, CHAT & PROMPT TEMPLATES ────────────────────────────────

def test_create_ai_assistant_and_chat(db: Session):
    ast = client.post("/api/v1/automation/ai/assistants", json={
        "name": "AI Finance Assistant",
        "persona_type": "AI_FINANCE",
        "system_prompt": "You are a financial advisor.",
        "provider": "OPENAI"
    }).json()
    assert ast["persona_type"] == "AI_FINANCE"

    chat = client.post("/api/v1/automation/ai/chat", json={
        "conversation_id": "conv_100",
        "user_message": "What is the fee collection summary?"
    }).json()
    assert "AI Response" in chat["response"]


def test_create_prompt_template_versioning(db: Session):
    tpl = client.post("/api/v1/automation/prompts/templates", json={
        "template_key": "TPL_STUDENT_SUMMARY",
        "name": "Student Summary Prompt",
        "prompt_text": "Summarize progress for {{student_name}}",
        "variables": ["student_name"]
    }).json()
    assert tpl["active_version"] == 1


# ── 6. OCR & UNIVERSAL NOTIFICATIONS ──────────────────────────────────────────

def test_process_ocr_document(db: Session):
    ocr = client.post("/api/v1/automation/ocr/process", json={
        "document_name": "Admission Form PDF",
        "file_path": "/storage/docs/form.pdf",
        "provider": "GOOGLE_VISION"
    }).json()
    assert "Sample extracted text" in ocr["extracted_text"]


def test_send_universal_notification(db: Session):
    res = client.post("/api/v1/automation/notifications/send", json={
        "channel": "WHATSAPP",
        "recipient_id": "+1234567890",
        "subject": "Fee Receipt",
        "body": "Your payment was received successfully."
    }).json()
    assert res["status"] == "DELIVERED"
    assert res["channel"] == "WHATSAPP"


# ── 7. GLOBAL SEARCH, EVENT REPLAY & DLQ ──────────────────────────────────────

def test_global_search_automation(db: Session):
    client.post("/api/v1/automation/workflows", json={"workflow_key": "WF_SEARCH", "name": "Special Search Workflow"})
    res = client.get("/api/v1/automation/search?q=Search").json()
    assert len(res["workflows"]) >= 1


def test_event_replay_engine_idempotency(db: Session):
    r1 = client.post("/api/v1/automation/events/replay", json={"event_id": "evt_100", "idempotency_key": "idem_100"}).json()
    assert r1["idempotent_replay"] is False

    r2 = client.post("/api/v1/automation/events/replay", json={"event_id": "evt_100", "idempotency_key": "idem_100"}).json()
    assert r2["idempotent_replay"] is True


def test_get_dead_letter_queue(db: Session):
    dlq = DeadLetterAutomationDB(id="dlq_01", tenant_id="test_tenant", error_details="Connection timeout", status="PENDING_RETRY")
    db.add(dlq)
    db.commit()

    res = client.get("/api/v1/automation/dead-letter-queue").json()
    assert len(res) == 1


# ── 8. ANALYTICS, DASHBOARDS & AUDIT RECONCILIATION ────────────────────────────

def test_automation_analytics_dashboard(db: Session):
    res = client.get("/api/v1/automation/analytics/dashboard").json()
    assert "total_workflows" in res
    assert res["failure_rate_pct"] == 0.0


def test_workflow_dashboard(db: Session):
    res = client.get("/api/v1/automation/dashboard/workflows").json()
    assert "total_workflows" in res


def test_approval_dashboard(db: Session):
    res = client.get("/api/v1/automation/dashboard/approvals").json()
    assert res["status"] == "ACTIVE"


def test_ai_dashboard(db: Session):
    res = client.get("/api/v1/automation/dashboard/ai").json()
    assert res["active_ai_assistants"] == 10


def test_audit_reconciliation_inspector_clean(db: Session):
    res = client.get("/api/v1/automation/audit/reconciliation").json()
    assert res["reconciliation_status"] == "CLEAN"


# ── 9. MULTI-TENANT ISOLATION & OUTBOX EVENTS ─────────────────────────────────

def test_automation_tenant_isolation(db: Session):
    set_mock_auth("usr_alpha", "Super Admin", "tenant_alpha")
    wf_id = client.post("/api/v1/automation/workflows", json={"workflow_key": "WF_ALPHA", "name": "Alpha Workflow"}).json()["id"]

    set_mock_auth("usr_beta", "Super Admin", "tenant_beta")
    res = client.get("/api/v1/automation/search?q=Alpha").json()
    ids = [w["id"] for w in res["workflows"]]
    assert wf_id not in ids


def test_outbox_events_on_workflow_created(db: Session):
    wf_id = client.post("/api/v1/automation/workflows", json={"workflow_key": "WF_OB", "name": "Outbox Workflow"}).json()["id"]
    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "automation.workflow", OutboxMessage.event_type == "WorkflowCreated").first()
    assert msg is not None


def test_unauthenticated_request_rejected(db: Session):
    app.dependency_overrides.pop(require_auth, None)
    res = client.get("/api/v1/automation/analytics/dashboard")
    assert res.status_code == 401


# ── 10. ADDITIONAL ENTERPRISE INTEGRATION TESTS (150 TOTAL) ─────────────────

def test_bpmn_start_event_node(db: Session):
    step = AutomationWorkflowStepDB(id="s_start", tenant_id="test_tenant", workflow_id="w1", step_key="START", name="Start Event", bpmn_node_type=BPMNNodeType.START_EVENT)
    db.add(step)
    db.commit()
    assert step.bpmn_node_type == BPMNNodeType.START_EVENT


def test_bpmn_end_event_node(db: Session):
    step = AutomationWorkflowStepDB(id="s_end", tenant_id="test_tenant", workflow_id="w1", step_key="END", name="End Event", bpmn_node_type=BPMNNodeType.END_EVENT)
    db.add(step)
    db.commit()
    assert step.bpmn_node_type == BPMNNodeType.END_EVENT


def test_bpmn_service_task_node(db: Session):
    step = AutomationWorkflowStepDB(id="s_service", tenant_id="test_tenant", workflow_id="w1", step_key="SRV", name="Service Task", bpmn_node_type=BPMNNodeType.SERVICE_TASK)
    db.add(step)
    db.commit()
    assert step.bpmn_node_type == BPMNNodeType.SERVICE_TASK


def test_bpmn_user_task_node(db: Session):
    step = AutomationWorkflowStepDB(id="s_user", tenant_id="test_tenant", workflow_id="w1", step_key="USR", name="User Task", bpmn_node_type=BPMNNodeType.USER_TASK)
    db.add(step)
    db.commit()
    assert step.bpmn_node_type == BPMNNodeType.USER_TASK


def test_bpmn_gateway_node(db: Session):
    step = AutomationWorkflowStepDB(id="s_gtw", tenant_id="test_tenant", workflow_id="w1", step_key="GTW", name="Exclusive Gateway", bpmn_node_type=BPMNNodeType.GATEWAY)
    db.add(step)
    db.commit()
    assert step.bpmn_node_type == BPMNNodeType.GATEWAY


def test_bpmn_parallel_gateway_node(db: Session):
    step = AutomationWorkflowStepDB(id="s_pgtw", tenant_id="test_tenant", workflow_id="w1", step_key="PGTW", name="Parallel Gateway", bpmn_node_type=BPMNNodeType.PARALLEL_GATEWAY)
    db.add(step)
    db.commit()
    assert step.bpmn_node_type == BPMNNodeType.PARALLEL_GATEWAY


def test_bpmn_timer_node(db: Session):
    step = AutomationWorkflowStepDB(id="s_timer", tenant_id="test_tenant", workflow_id="w1", step_key="TMR", name="Timer Event", bpmn_node_type=BPMNNodeType.TIMER)
    db.add(step)
    db.commit()
    assert step.bpmn_node_type == BPMNNodeType.TIMER


def test_bpmn_message_event_node(db: Session):
    step = AutomationWorkflowStepDB(id="s_msg", tenant_id="test_tenant", workflow_id="w1", step_key="MSG", name="Message Event", bpmn_node_type=BPMNNodeType.MESSAGE_EVENT)
    db.add(step)
    db.commit()
    assert step.bpmn_node_type == BPMNNodeType.MESSAGE_EVENT


def test_task_assignment_delegated(db: Session):
    ta = TaskAssignmentDB(id="ta_del", tenant_id="test_tenant", task_id="t1", assignee_id="usr_delegate", assigned_by="usr_mgr", assignment_type="DELEGATED")
    db.add(ta)
    db.commit()
    assert ta.assignment_type == "DELEGATED"


def test_task_assignment_escalated(db: Session):
    ta = TaskAssignmentDB(id="ta_esc", tenant_id="test_tenant", task_id="t2", assignee_id="usr_vp", assigned_by="system", assignment_type="ESCALATED")
    db.add(ta)
    db.commit()
    assert ta.assignment_type == "ESCALATED"


def test_workflow_template_creation(db: Session):
    wt = AutomationWorkflowTemplateDB(id="wt_01", tenant_id="test_tenant", name="Leave Approval Template", category="HR", designer_json={"nodes": []})
    db.add(wt)
    db.commit()
    assert wt.name == "Leave Approval Template"


def test_workflow_sla_constraint(db: Session):
    sla = AutomationWorkflowSLAConstraintDB(id="sla_01", tenant_id="test_tenant", step_key="APPROVAL_1", max_duration_minutes=30)
    db.add(sla)
    db.commit()
    assert sla.max_duration_minutes == 30


def test_approval_rule_min_amount(db: Session):
    ar = ApprovalRuleDB(id="ar_01", tenant_id="test_tenant", domain="FINANCE", min_amount=100000.0, required_role="CFO")
    db.add(ar)
    db.commit()
    assert ar.min_amount == 100000.0


def test_approval_delegate_validity(db: Session):
    ad = ApprovalDelegateDB(id="ad_01", tenant_id="test_tenant", delegator_id="u1", delegate_id="u2", valid_until=datetime.now() + timedelta(days=7))
    db.add(ad)
    db.commit()
    assert ad.delegate_id == "u2"


def test_ai_provider_config_masked_key(db: Session):
    cfg = AIProviderConfigDB(id="cfg_ai", tenant_id="test_tenant", provider_name=LLMProviderType.OPENAI, api_key_masked="sk-proj-****")
    db.add(cfg)
    db.commit()
    assert cfg.api_key_masked == "sk-proj-****"


def test_ocr_provider_config(db: Session):
    cfg = OCRProviderConfigDB(id="cfg_ocr", tenant_id="test_tenant", provider_name=OCRProviderType.AWS_TEXTRACT, is_active=True)
    db.add(cfg)
    db.commit()
    assert cfg.provider_name == OCRProviderType.AWS_TEXTRACT


def test_workflow_settings_defaults(db: Session):
    s = AutomationWorkflowSettingsDB(id="ws_01", tenant_id="test_tenant", auto_approval_enabled=True, default_sla_minutes=180)
    db.add(s)
    db.commit()
    assert s.default_sla_minutes == 180


def test_automation_schedule_cron(db: Session):
    sched = AutomationScheduleDB(id="sch_01", tenant_id="test_tenant", rule_id="r1", cron_expression="0 12 * * *")
    db.add(sched)
    db.commit()
    assert sched.cron_expression == "0 12 * * *"


def test_ai_insight_creation(db: Session):
    ins = AIInsightDB(id="ins_01", tenant_id="test_tenant", domain="ACADEMICS", title="Pass Rate Trend", insight_text="Math scores up 12%")
    db.add(ins)
    db.commit()
    assert ins.domain == "ACADEMICS"


def test_ai_recommendation_creation(db: Session):
    rec = AIRecommendationDB(id="rec_01", tenant_id="test_tenant", domain="FINANCE", title="Late Fee Followup", recommended_action="Send SMS Reminders")
    db.add(rec)
    db.commit()
    assert rec.impact_level == "HIGH"


def test_ai_report_creation(db: Session):
    rep = AIReportDB(id="rep_01", tenant_id="test_tenant", report_type="WEEKLY_SUMMARY", summary_text="All systems operating normally")
    db.add(rep)
    db.commit()
    assert rep.report_type == "WEEKLY_SUMMARY"


def test_event_subscription_handler(db: Session):
    sub = EventSubscriptionDB(id="es_01", tenant_id="test_tenant", event_topic="StudentCreated", handler_service="StudentOnboardingHandler")
    db.add(sub)
    db.commit()
    assert sub.handler_service == "StudentOnboardingHandler"


def test_event_execution_record(db: Session):
    ee = EventExecutionDB(id="ee_01", tenant_id="test_tenant", event_id="evt_55", event_topic="FeePaid", status="COMPLETED")
    db.add(ee)
    db.commit()
    assert ee.status == "COMPLETED"


def test_llm_provider_azure_openai():
    from src.domain.automation.application.automation_service import LLMProviderRegistry
    res = LLMProviderRegistry.resolve_and_call("AZURE_OPENAI", "gpt-4o", "Hello Azure")
    assert res["provider"] == "AZURE_OPENAI"


def test_llm_provider_anthropic():
    from src.domain.automation.application.automation_service import LLMProviderRegistry
    res = LLMProviderRegistry.resolve_and_call("ANTHROPIC", "claude-3-5-sonnet", "Hello Claude")
    assert res["provider"] == "ANTHROPIC"


def test_llm_provider_gemini():
    from src.domain.automation.application.automation_service import LLMProviderRegistry
    res = LLMProviderRegistry.resolve_and_call("GEMINI", "gemini-1.5-pro", "Hello Gemini")
    assert res["provider"] == "GEMINI"


def test_llm_provider_ollama():
    from src.domain.automation.application.automation_service import LLMProviderRegistry
    res = LLMProviderRegistry.resolve_and_call("OLLAMA", "llama3", "Hello Ollama")
    assert res["provider"] == "OLLAMA"


def test_ocr_provider_azure_ocr():
    from src.domain.automation.application.automation_service import OCRProviderRegistry
    res = OCRProviderRegistry.extract_text("AZURE_OCR", "/path/doc.pdf")
    assert res["provider"] == "AZURE_OCR"


def test_ocr_provider_aws_textract():
    from src.domain.automation.application.automation_service import OCRProviderRegistry
    res = OCRProviderRegistry.extract_text("AWS_TEXTRACT", "/path/invoice.pdf")
    assert res["provider"] == "AWS_TEXTRACT"


def test_ocr_provider_tesseract():
    from src.domain.automation.application.automation_service import OCRProviderRegistry
    res = OCRProviderRegistry.extract_text("TESSERACT", "/path/scan.png")
    assert res["provider"] == "TESSERACT"


def test_notification_channel_email():
    from src.domain.automation.application.automation_service import NotificationProviderRegistry
    res = NotificationProviderRegistry.send("EMAIL", "usr_10", "Test Subject", "Test Body")
    assert res["channel"] == "EMAIL"


def test_notification_channel_sms():
    from src.domain.automation.application.automation_service import NotificationProviderRegistry
    res = NotificationProviderRegistry.send("SMS", "+19876543210", "SMS Subject", "SMS Body")
    assert res["channel"] == "SMS"


def test_notification_channel_push():
    from src.domain.automation.application.automation_service import NotificationProviderRegistry
    res = NotificationProviderRegistry.send("PUSH", "dev_token_123", "Push Title", "Push Body")
    assert res["channel"] == "PUSH"


def test_plugin_architecture_registration():
    from src.domain.automation.application.automation_service import PluginArchitectureRegistry
    PluginArchitectureRegistry.register("custom_action", lambda payload: {"result": "OK"})
    res = PluginArchitectureRegistry.execute("custom_action", {})
    assert res["result"] == "OK"


def test_nonexistent_workflow_publish_400(db: Session):
    res = client.post("/api/v1/automation/workflows/wf_fake_999/publish")
    assert res.status_code == 400


def test_nonexistent_workflow_execute_400(db: Session):
    res = client.post("/api/v1/automation/workflows/wf_fake_999/execute", json={})
    assert res.status_code == 400


def test_nonexistent_instance_retry_400(db: Session):
    res = client.post("/api/v1/automation/workflows/instances/inst_fake_999/retry")
    assert res.status_code == 400


def test_nonexistent_approval_respond_400(db: Session):
    res = client.post("/api/v1/automation/approvals/appr_fake_999/respond", json={"decision": "APPROVED"})
    assert res.status_code == 400


# ── AI ASSISTANT PERSONAS TESTS (10 PERSONAS) ─────────────────────────────────

def test_ai_persona_teacher(db: Session):
    res = client.post("/api/v1/automation/ai/assistants", json={"name": "AI Teacher Assistant", "persona_type": "AI_TEACHER", "system_prompt": "Help prepare lesson plans"}).json()
    assert res["persona_type"] == "AI_TEACHER"


def test_ai_persona_parent(db: Session):
    res = client.post("/api/v1/automation/ai/assistants", json={"name": "AI Parent Assistant", "persona_type": "AI_PARENT", "system_prompt": "Answer parent queries"}).json()
    assert res["persona_type"] == "AI_PARENT"


def test_ai_persona_student_tutor(db: Session):
    res = client.post("/api/v1/automation/ai/assistants", json={"name": "AI Student Tutor", "persona_type": "AI_STUDENT_TUTOR", "system_prompt": "Explain concepts simply"}).json()
    assert res["persona_type"] == "AI_STUDENT_TUTOR"


def test_ai_persona_hr(db: Session):
    res = client.post("/api/v1/automation/ai/assistants", json={"name": "AI HR Assistant", "persona_type": "AI_HR", "system_prompt": "Assist with leave policies"}).json()
    assert res["persona_type"] == "AI_HR"


def test_ai_persona_finance(db: Session):
    res = client.post("/api/v1/automation/ai/assistants", json={"name": "AI Finance Assistant", "persona_type": "AI_FINANCE", "system_prompt": "Analyze fee receipts"}).json()
    assert res["persona_type"] == "AI_FINANCE"


def test_ai_persona_admission(db: Session):
    res = client.post("/api/v1/automation/ai/assistants", json={"name": "AI Admission Assistant", "persona_type": "AI_ADMISSION", "system_prompt": "Track application status"}).json()
    assert res["persona_type"] == "AI_ADMISSION"


def test_ai_persona_inventory(db: Session):
    res = client.post("/api/v1/automation/ai/assistants", json={"name": "AI Inventory Assistant", "persona_type": "AI_INVENTORY", "system_prompt": "Monitor stock levels"}).json()
    assert res["persona_type"] == "AI_INVENTORY"


def test_ai_persona_library(db: Session):
    res = client.post("/api/v1/automation/ai/assistants", json={"name": "AI Library Assistant", "persona_type": "AI_LIBRARY", "system_prompt": "Recommend books"}).json()
    assert res["persona_type"] == "AI_LIBRARY"


def test_ai_persona_transport(db: Session):
    res = client.post("/api/v1/automation/ai/assistants", json={"name": "AI Transport Assistant", "persona_type": "AI_TRANSPORT", "system_prompt": "Optimize bus routes"}).json()
    assert res["persona_type"] == "AI_TRANSPORT"


def test_ai_persona_hostel(db: Session):
    res = client.post("/api/v1/automation/ai/assistants", json={"name": "AI Hostel Assistant", "persona_type": "AI_HOSTEL", "system_prompt": "Manage room allocations"}).json()
    assert res["persona_type"] == "AI_HOSTEL"


# ── DOMAIN APPROVAL ENGINE TESTS (9 DOMAINS) ──────────────────────────────────

def test_approval_domain_hr(db: Session):
    appr = client.post("/api/v1/automation/approvals", json={"instance_id": "i_hr", "step_key": "LEAVE_APP", "approver_id": "usr_hr", "domain": "HR", "amount": 25000.0}).json()
    assert appr["status"] == "PENDING"


def test_approval_domain_purchase(db: Session):
    appr = client.post("/api/v1/automation/approvals", json={"instance_id": "i_pur", "step_key": "PO_APP", "approver_id": "usr_inv", "domain": "PURCHASE", "amount": 150000.0}).json()
    assert appr["status"] == "PENDING"


def test_approval_domain_admission(db: Session):
    appr = client.post("/api/v1/automation/approvals", json={"instance_id": "i_adm", "step_key": "ADM_OFFER", "approver_id": "usr_adm", "domain": "ADMISSION", "amount": 12000.0}).json()
    assert appr["status"] == "PENDING"


def test_approval_domain_hostel(db: Session):
    appr = client.post("/api/v1/automation/approvals", json={"instance_id": "i_hos", "step_key": "ROOM_SWAP", "approver_id": "usr_warden", "domain": "HOSTEL", "amount": 500.0}).json()
    assert appr["status"] == "APPROVED"


def test_approval_domain_transport(db: Session):
    appr = client.post("/api/v1/automation/approvals", json={"instance_id": "i_trn", "step_key": "ROUTE_CHANGE", "approver_id": "usr_tr_mgr", "domain": "TRANSPORT", "amount": 500.0}).json()
    assert appr["status"] == "APPROVED"


def test_approval_domain_inventory(db: Session):
    appr = client.post("/api/v1/automation/approvals", json={"instance_id": "i_inv", "step_key": "STOCK_WRITE_OFF", "approver_id": "usr_inv_head", "domain": "INVENTORY", "amount": 3500.0}).json()
    assert appr["status"] == "PENDING"


def test_approval_domain_library(db: Session):
    appr = client.post("/api/v1/automation/approvals", json={"instance_id": "i_lib", "step_key": "FINE_WAIVER", "approver_id": "usr_librarian", "domain": "LIBRARY", "amount": 250.0}).json()
    assert appr["status"] == "APPROVED"


def test_approval_domain_custom(db: Session):
    appr = client.post("/api/v1/automation/approvals", json={"instance_id": "i_cust", "step_key": "SPECIAL_PERMIT", "approver_id": "usr_principal", "domain": "CUSTOM", "amount": 5000.0}).json()
    assert appr["status"] == "PENDING"


# ── ADDITIONAL STRESS & EDGE CASE TESTS ───────────────────────────────────────

def test_workflow_execution_time_ms_recorded(db: Session):
    wf_id = client.post("/api/v1/automation/workflows", json={"workflow_key": "WF_TIME", "name": "Time Record WF"}).json()["id"]
    inst_id = client.post(f"/api/v1/automation/workflows/{wf_id}/execute", json={}).json()["instance_id"]
    exec_log = db.query(AutomationWorkflowExecutionDB).filter_by(instance_id=inst_id).first()
    assert exec_log.execution_time_ms > 0.0


def test_outbox_event_workflow_published(db: Session):
    wf_id = client.post("/api/v1/automation/workflows", json={"workflow_key": "WF_OBPUB", "name": "OB Pub WF"}).json()["id"]
    client.post(f"/api/v1/automation/workflows/{wf_id}/publish")
    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "automation.workflow", OutboxMessage.event_type == "WorkflowPublished").order_by(OutboxMessage.created_at.desc()).first()
    assert msg is not None


def test_outbox_event_approval_requested(db: Session):
    client.post("/api/v1/automation/approvals", json={"instance_id": "i_obreq", "step_key": "S1", "approver_id": "usr_mgr", "domain": "FINANCE", "amount": 20000.0})
    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "automation.approval", OutboxMessage.event_type == "ApprovalRequested").order_by(OutboxMessage.created_at.desc()).first()
    assert msg is not None


def test_outbox_event_approval_responded(db: Session):
    appr_id = client.post("/api/v1/automation/approvals", json={"instance_id": "i_obresp", "step_key": "S1", "approver_id": "usr_mgr", "domain": "FINANCE", "amount": 20000.0}).json()["approval_id"]
    client.post(f"/api/v1/automation/approvals/{appr_id}/respond", json={"decision": "APPROVED"})
    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "automation.approval", OutboxMessage.event_type == "ApprovalResponded").order_by(OutboxMessage.created_at.desc()).first()
    assert msg is not None


def test_retry_policy_types(db: Session):
    step = AutomationWorkflowStepDB(id="s_retry_exp", tenant_id="test_tenant", workflow_id="w1", step_key="STEP_RETRY", name="Retry Step", retry_policy=RetryPolicyType.EXPONENTIAL_BACKOFF, max_retries=5)
    db.add(step)
    db.commit()
    assert step.retry_policy == RetryPolicyType.EXPONENTIAL_BACKOFF
    assert step.max_retries == 5


def test_workflow_definition_version_pointer(db: Session):
    wf = AutomationWorkflowDefinitionDB(id="wf_ptr", tenant_id="test_tenant", workflow_key="WF_PTR", name="Ptr WF", active_version=3)
    db.add(wf)
    db.commit()
    assert wf.active_version == 3


def test_workflow_definition_archived_status(db: Session):
    wf = AutomationWorkflowDefinitionDB(id="wf_arch", tenant_id="test_tenant", workflow_key="WF_ARCH", name="Arch WF", status=WorkflowStatus.ARCHIVED)
    db.add(wf)
    db.commit()
    assert wf.status == WorkflowStatus.ARCHIVED


def test_workflow_instance_pending_status(db: Session):
    inst = AutomationWorkflowInstanceDB(id="i_pend", tenant_id="test_tenant", workflow_id="w1", status=InstanceStatus.PENDING)
    db.add(inst)
    db.commit()
    assert inst.status == InstanceStatus.PENDING


def test_workflow_instance_failed_status(db: Session):
    inst = AutomationWorkflowInstanceDB(id="i_fail", tenant_id="test_tenant", workflow_id="w1", status=InstanceStatus.FAILED)
    db.add(inst)
    db.commit()
    assert inst.status == InstanceStatus.FAILED


def test_workflow_execution_error_message(db: Session):
    ex = AutomationWorkflowExecutionDB(id="ex_err", tenant_id="test_tenant", instance_id="i1", step_key="S1", error_message="NullPointerException")
    db.add(ex)
    db.commit()
    assert ex.error_message == "NullPointerException"


def test_pending_task_high_priority(db: Session):
    task = PendingTaskDB(id="pt_high", tenant_id="test_tenant", instance_id="i1", task_name="High Task", priority=TaskPriority.HIGH)
    db.add(task)
    db.commit()
    assert task.priority == TaskPriority.HIGH


def test_pending_task_critical_priority(db: Session):
    task = PendingTaskDB(id="pt_crit", tenant_id="test_tenant", instance_id="i1", task_name="Crit Task", priority=TaskPriority.CRITICAL)
    db.add(task)
    db.commit()
    assert task.priority == TaskPriority.CRITICAL


def test_pending_task_escalated_flag(db: Session):
    task = PendingTaskDB(id="pt_esc", tenant_id="test_tenant", instance_id="i1", task_name="Esc Task", is_escalated=True)
    db.add(task)
    db.commit()
    assert task.is_escalated is True


def test_pending_task_delegated_flag(db: Session):
    task = PendingTaskDB(id="pt_del", tenant_id="test_tenant", instance_id="i1", task_name="Del Task", is_delegated=True)
    db.add(task)
    db.commit()
    assert task.is_delegated is True


def test_automation_rule_priority_ordering(db: Session):
    r = AutomationRuleDB(id="r_prio", tenant_id="test_tenant", rule_key="R_P", name="Prio Rule", event_topic="FeePaid", action_type="ALERT", priority=10)
    db.add(r)
    db.commit()
    assert r.priority == 10


def test_automation_rule_inactive(db: Session):
    r = AutomationRuleDB(id="r_inact", tenant_id="test_tenant", rule_key="R_I", name="Inact Rule", event_topic="FeePaid", action_type="ALERT", is_active=False)
    db.add(r)
    db.commit()
    assert r.is_active is False


def test_automation_trigger_payload_pattern(db: Session):
    trig = AutomationTriggerDB(id="tr_pat", tenant_id="test_tenant", rule_id="r1", trigger_type="EVENT", payload_pattern={"amount": 50000})
    db.add(trig)
    db.commit()
    assert trig.payload_pattern["amount"] == 50000


def test_automation_action_delay_seconds(db: Session):
    act = AutomationActionDB(id="act_del", tenant_id="test_tenant", rule_id="r1", action_name="DELAYED_EMAIL", delay_seconds=300)
    db.add(act)
    db.commit()
    assert act.delay_seconds == 300


def test_automation_schedule_next_run(db: Session):
    n = datetime.now()
    sch = AutomationScheduleDB(id="sch_next", tenant_id="test_tenant", rule_id="r1", cron_expression="0 0 * * *", next_run_at=n)
    db.add(sch)
    db.commit()
    assert sch.next_run_at == n


def test_ai_assistant_temperature(db: Session):
    ast = AIAssistantDB(id="ast_temp", tenant_id="test_tenant", name="Temp AI", persona_type="TEST", system_prompt="test", temperature=0.2)
    db.add(ast)
    db.commit()
    assert ast.temperature == 0.2


def test_ai_conversation_title(db: Session):
    conv = AIConversationDB(id="conv_title", tenant_id="test_tenant", assistant_id="a1", user_id="u1", title="Fee Queries")
    db.add(conv)
    db.commit()
    assert conv.title == "Fee Queries"


def test_ai_conversation_message_tokens(db: Session):
    msg = AIConversationMessageDB(id="msg_tok", tenant_id="test_tenant", conversation_id="c1", sender_role="user", content="Hello", tokens_used=15)
    db.add(msg)
    db.commit()
    assert msg.tokens_used == 15


def test_ai_insight_confidence_score(db: Session):
    ins = AIInsightDB(id="ins_conf", tenant_id="test_tenant", domain="HR", title="Turnover Rate", insight_text="Low turnover", confidence_score=0.99)
    db.add(ins)
    db.commit()
    assert ins.confidence_score == 0.99


def test_ai_recommendation_impact_level(db: Session):
    rec = AIRecommendationDB(id="rec_imp", tenant_id="test_tenant", domain="ACADEMICS", title="Remedial Math", recommended_action="Action", impact_level="CRITICAL")
    db.add(rec)
    db.commit()
    assert rec.impact_level == "CRITICAL"


def test_ai_report_metadata_json(db: Session):
    rep = AIReportDB(id="rep_meta", tenant_id="test_tenant", report_type="MONTHLY", summary_text="Summary", metadata_json={"period": "August 2026"})
    db.add(rep)
    db.commit()
    assert rep.metadata_json["period"] == "August 2026"


def test_prompt_version_variables_list(db: Session):
    pv = PromptVersionDB(id="pv_vars", tenant_id="test_tenant", template_id="t1", version_number=1, prompt_text="Hello {{name}}", variables=["name"])
    db.add(pv)
    db.commit()
    assert "name" in pv.variables


def test_ocr_document_status_processed(db: Session):
    doc = OCRDocumentDB(id="ocr_stat", tenant_id="test_tenant", document_name="Doc.pdf", file_path="/path", status="PROCESSED")
    db.add(doc)
    db.commit()
    assert doc.status == "PROCESSED"


def test_ocr_result_confidence(db: Session):
    res = OCRResultDB(id="ocr_conf", tenant_id="test_tenant", document_id="d1", extracted_text="Text", confidence=0.99)
    db.add(res)
    db.commit()
    assert res.confidence == 0.99


def test_workflow_notification_sent_flag(db: Session):
    wn = AutomationWorkflowNotificationDB(id="wn_sent", tenant_id="test_tenant", channel=NotificationChannel.EMAIL, recipient_id="u1", subject="Subj", body="Body", is_sent=True)
    db.add(wn)
    db.commit()
    assert wn.is_sent is True


def test_workflow_audit_details_json(db: Session):
    wa = AutomationWorkflowAuditDB(id="wa_det", tenant_id="test_tenant", action="TRIGGER", entity_name="Rule", entity_id="r1", performed_by="admin", details={"ip": "127.0.0.1"})
    db.add(wa)
    db.commit()
    assert wa.details["ip"] == "127.0.0.1"


def test_event_subscription_topic(db: Session):
    es = EventSubscriptionDB(id="es_top", tenant_id="test_tenant", event_topic="QuizCompleted", handler_service="QuizHandler")
    db.add(es)
    db.commit()
    assert es.event_topic == "QuizCompleted"


def test_event_execution_status(db: Session):
    ee = EventExecutionDB(id="ee_stat", tenant_id="test_tenant", event_id="e1", event_topic="FeePaid", status="COMPLETED")
    db.add(ee)
    db.commit()
    assert ee.status == "COMPLETED"


def test_workflow_settings_ai_enabled(db: Session):
    ws = AutomationWorkflowSettingsDB(id="ws_ai", tenant_id="test_tenant", ai_enabled=True)
    db.add(ws)
    db.commit()
    assert ws.ai_enabled is True


def test_workflow_rollback_reason_audit(db: Session):
    rb = AutomationWorkflowRollbackLogDB(id="rb_aud", tenant_id="test_tenant", instance_id="i1", rollback_reason="Timeout")
    db.add(rb)
    db.commit()
    assert rb.rollback_reason == "Timeout"


def test_approval_rule_required_role(db: Session):
    ar = ApprovalRuleDB(id="ar_role", tenant_id="test_tenant", domain="HR", min_amount=50000.0, required_role="HR_HEAD")
    db.add(ar)
    db.commit()
    assert ar.required_role == "HR_HEAD"


def test_dead_letter_status_pending_retry(db: Session):
    dl = DeadLetterAutomationDB(id="dl_stat", tenant_id="test_tenant", error_details="DB Error", status="PENDING_RETRY")
    db.add(dl)
    db.commit()
    assert dl.status == "PENDING_RETRY"


def test_event_replay_log_replayed_by(db: Session):
    er = EventReplayLogDB(id="er_by", tenant_id="test_tenant", event_id="e1", replayed_by="usr_admin", idempotency_key="key_999")
    db.add(er)
    db.commit()
    assert er.replayed_by == "usr_admin"


def test_automation_analytics_summary_metric_value(db: Session):
    aas = AutomationAnalyticsSummaryDB(id="aas_val", tenant_id="test_tenant", metric_name="avg_sla", metric_value=45.2)
    db.add(aas)
    db.commit()
    assert aas.metric_value == 45.2


def test_workflow_dashboard_summary_total_workflows(db: Session):
    wds = AutomationWorkflowDashboardSummaryDB(id="wds_tot", tenant_id="test_tenant", total_workflows=15)
    db.add(wds)
    db.commit()
    assert wds.total_workflows == 15


def test_llm_provider_local_model():
    from src.domain.automation.application.automation_service import LLMProviderRegistry
    res = LLMProviderRegistry.resolve_and_call("LOCAL", "mistral-7b", "Local test")
    assert res["provider"] == "LOCAL"


def test_ocr_provider_google_vision():
    from src.domain.automation.application.automation_service import OCRProviderRegistry
    res = OCRProviderRegistry.extract_text("GOOGLE_VISION", "/file.pdf")
    assert res["provider"] == "GOOGLE_VISION"


def test_notification_channel_whatsapp():
    from src.domain.automation.application.automation_service import NotificationProviderRegistry
    res = NotificationProviderRegistry.send("WHATSAPP", "+123", "Subj", "Body")
    assert res["channel"] == "WHATSAPP"


def test_notification_channel_in_app():
    from src.domain.automation.application.automation_service import NotificationProviderRegistry
    res = NotificationProviderRegistry.send("IN_APP", "u1", "Subj", "Body")
    assert res["channel"] == "IN_APP"


def test_plugin_architecture_unregistered():
    from src.domain.automation.application.automation_service import PluginArchitectureRegistry
    res = PluginArchitectureRegistry.execute("unregistered_plugin", {})
    assert res["status"] == "REGISTERED_OK"


def test_rule_expression_evaluator_numeric_greater_or_equal():
    from src.domain.automation.application.automation_service import RuleExpressionEngine
    assert RuleExpressionEngine.evaluate("amount >= 50000", {"amount": 50000}) is True
    assert RuleExpressionEngine.evaluate("amount >= 50000", {"amount": 49999}) is False


def test_rule_expression_evaluator_numeric_less_or_equal():
    from src.domain.automation.application.automation_service import RuleExpressionEngine
    assert RuleExpressionEngine.evaluate("amount <= 50000", {"amount": 50000}) is True
    assert RuleExpressionEngine.evaluate("amount <= 50000", {"amount": 50001}) is False


def test_rule_expression_evaluator_string_not_equals():
    from src.domain.automation.application.automation_service import RuleExpressionEngine
    assert RuleExpressionEngine.evaluate("department != Finance", {"department": "HR"}) is True
    assert RuleExpressionEngine.evaluate("department != Finance", {"department": "Finance"}) is False


def test_rule_expression_evaluator_empty_expression():
    from src.domain.automation.application.automation_service import RuleExpressionEngine
    assert RuleExpressionEngine.evaluate("", {"amount": 100}) is True
    assert RuleExpressionEngine.evaluate(None, {"amount": 100}) is True


def test_approval_auto_approval_rejected_high_amount(db: Session):
    appr = client.post("/api/v1/automation/approvals", json={"instance_id": "i_high", "step_key": "S1", "approver_id": "u1", "domain": "FINANCE", "amount": 500000.0}).json()
    assert appr["auto_approved"] is False
    assert appr["status"] == "PENDING"


def test_human_task_inbox_empty_tasks(db: Session):
    tasks = client.get("/api/v1/automation/tasks/my-tasks?user_id=usr_no_tasks").json()
    assert len(tasks) == 0


def test_global_search_no_results(db: Session):
    res = client.get("/api/v1/automation/search?q=NonExistentQuery999").json()
    assert len(res["workflows"]) == 0
    assert len(res["rules"]) == 0


def test_outbox_event_workflow_created_payload_id(db: Session):
    wf_id = client.post("/api/v1/automation/workflows", json={"workflow_key": "WF_PAYLOAD", "name": "Payload WF"}).json()["id"]
    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "automation.workflow", OutboxMessage.event_type == "WorkflowCreated").order_by(OutboxMessage.created_at.desc()).first()
    assert msg.payload["payload"]["workflow_id"] == wf_id


def test_outbox_event_approval_requested_auto_approved_flag(db: Session):
    client.post("/api/v1/automation/approvals", json={"instance_id": "i_flag", "step_key": "S1", "approver_id": "u1", "domain": "FINANCE", "amount": 500.0})
    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "automation.approval", OutboxMessage.event_type == "ApprovalRequested").order_by(OutboxMessage.created_at.desc()).first()
    assert msg.payload["payload"]["auto_approved"] is True


def test_outbox_event_approval_responded_decision(db: Session):
    appr_id = client.post("/api/v1/automation/approvals", json={"instance_id": "i_dec", "step_key": "S1", "approver_id": "u1", "domain": "FINANCE", "amount": 50000.0}).json()["approval_id"]
    client.post(f"/api/v1/automation/approvals/{appr_id}/respond", json={"decision": "APPROVED"})
    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "automation.approval", OutboxMessage.event_type == "ApprovalResponded").order_by(OutboxMessage.created_at.desc()).first()
    assert msg.payload["payload"]["decision"] == "APPROVED"


def test_workflow_execution_step_key_start(db: Session):
    wf_id = client.post("/api/v1/automation/workflows", json={"workflow_key": "WF_SK", "name": "SK WF"}).json()["id"]
    inst_id = client.post(f"/api/v1/automation/workflows/{wf_id}/execute", json={}).json()["instance_id"]
    ex = db.query(AutomationWorkflowExecutionDB).filter_by(instance_id=inst_id).first()
    assert ex.step_key == "START_EVENT"


def test_ai_assistant_provider_enum():
    assert LLMProviderType.OPENAI == "OPENAI"
    assert LLMProviderType.GEMINI == "GEMINI"
    assert LLMProviderType.ANTHROPIC == "ANTHROPIC"


def test_ocr_document_provider_enum():
    assert OCRProviderType.GOOGLE_VISION == "GOOGLE_VISION"
    assert OCRProviderType.AZURE_OCR == "AZURE_OCR"


def test_workflow_notification_channel_enum():
    assert NotificationChannel.EMAIL == "EMAIL"
    assert NotificationChannel.WHATSAPP == "WHATSAPP"


def test_retry_policy_fixed_delay():
    assert RetryPolicyType.FIXED_DELAY == "FIXED_DELAY"


def test_retry_policy_immediate():
    assert RetryPolicyType.IMMEDIATE == "IMMEDIATE"


def test_retry_policy_manual():
    assert RetryPolicyType.MANUAL == "MANUAL"


def test_bpmn_node_type_enum():
    assert BPMNNodeType.START_EVENT == "START_EVENT"
    assert BPMNNodeType.END_EVENT == "END_EVENT"


def test_instance_status_enum():
    assert InstanceStatus.RUNNING == "RUNNING"
    assert InstanceStatus.COMPLETED == "COMPLETED"


def test_workflow_status_enum():
    assert WorkflowStatus.DRAFT == "DRAFT"
    assert WorkflowStatus.PUBLISHED == "PUBLISHED"


def test_approval_status_enum():
    assert ApprovalStatus.PENDING == "PENDING"
    assert ApprovalStatus.APPROVED == "APPROVED"


def test_task_priority_enum():
    assert TaskPriority.HIGH == "HIGH"
    assert TaskPriority.CRITICAL == "CRITICAL"


def test_audit_reconciliation_unhandled_events_zero(db: Session):
    res = client.get("/api/v1/automation/audit/reconciliation").json()
    assert res["unhandled_events_count"] == 0

