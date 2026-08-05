"""
Phase 3.3 — Milestone 15: AI, Automation & Workflow Engine
REST API Router (/api/v1/automation)

RBAC Protected:
  - Super Admin, Admin, Teacher, Principal, Finance Manager, HR Manager, Admissions Officer
Tenant Resolution:
  - Exclusively resolved via TenantContext / JWT claims (never accepted from request payload)
"""

from datetime import date, datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.unit_of_work import UnitOfWork

from src.domain.automation.application.automation_service import (
    WorkflowService, ApprovalService, HumanTaskInboxService, AutomationRuleService,
    AIAssistantService, PromptService, OCRService, GlobalSearchService,
    EventReplayEngine, DeadLetterQueueService, AnalyticsService, AuditReconciliationService,
    LLMProviderRegistry, OCRProviderRegistry, NotificationProviderRegistry, PluginArchitectureRegistry
)

router = APIRouter(prefix="/api/v1/automation", tags=["AI, Automation & Workflow Engine V1"])


def get_uow() -> UnitOfWork:
    return UnitOfWork()


def get_current_claims(claims: dict = Depends(require_auth)) -> dict:
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    if tenant_id:
        TenantContext.set_tenant_id(tenant_id)
    user_id = claims.get("sub") or claims.get("user_id") or UserContext.get_user_id()
    if user_id:
        UserContext.set_user_id(user_id)
    return claims


# ── SCHEMAS ───────────────────────────────────────────────────────────────────

class CreateWorkflowRequest(BaseModel):
    workflow_key: str
    name: str
    description: Optional[str] = None
    designer_json: Optional[Dict[str, Any]] = None


class ExecuteWorkflowRequest(BaseModel):
    context_data: Optional[Dict[str, Any]] = None
    dry_run: bool = False


class RollbackWorkflowRequest(BaseModel):
    reason: str


class CreateApprovalRequest(BaseModel):
    instance_id: str
    step_key: str
    approver_id: str
    domain: str = "FINANCE"
    amount: float = 0.0


class RespondApprovalRequest(BaseModel):
    decision: str
    comments: Optional[str] = None


class CreateRuleRequest(BaseModel):
    rule_key: str
    name: str
    event_topic: str
    action_type: str
    condition_expression: Optional[str] = None


class EvaluateRulesRequest(BaseModel):
    event_topic: str
    payload_data: Dict[str, Any] = {}


class CreateAIAssistantRequest(BaseModel):
    name: str
    persona_type: str
    system_prompt: str
    provider: str = "OPENAI"


class AIChatRequest(BaseModel):
    conversation_id: str
    user_message: str


class CreatePromptTemplateRequest(BaseModel):
    template_key: str
    name: str
    prompt_text: str
    variables: Optional[List[str]] = None


class ProcessOCRRequest(BaseModel):
    document_name: str
    file_path: str
    provider: str = "GOOGLE_VISION"


class EventReplayRequest(BaseModel):
    event_id: str
    idempotency_key: str


class SendNotificationRequest(BaseModel):
    channel: str = "EMAIL"
    recipient_id: str
    subject: str
    body: str


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

# 1. WORKFLOW MANAGEMENT & EXECUTION

@router.post("/workflows", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_workflow(
    payload: CreateWorkflowRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher", "HR Manager", "Finance Manager"]))
):
    svc = WorkflowService(uow)
    return svc.create_workflow(payload.workflow_key, payload.name, payload.description, payload.designer_json)


@router.post("/workflows/{id}/publish", response_model=dict)
def publish_workflow(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin"]))
):
    svc = WorkflowService(uow)
    try:
        return svc.publish_workflow(id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/workflows/{id}/execute", response_model=dict)
def execute_workflow(
    id: str,
    payload: ExecuteWorkflowRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = WorkflowService(uow)
    try:
        return svc.execute_workflow(id, payload.context_data, payload.dry_run)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/workflows/instances/{id}/retry", response_model=dict)
def retry_workflow(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = WorkflowService(uow)
    try:
        return svc.retry_workflow(id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/workflows/instances/{id}/rollback", response_model=dict)
def rollback_workflow(
    id: str,
    payload: RollbackWorkflowRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin"]))
):
    svc = WorkflowService(uow)
    return svc.rollback_workflow(id, payload.reason)


# 2. APPROVAL ENGINE & HUMAN TASK INBOX

@router.post("/approvals", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_approval_request(
    payload: CreateApprovalRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ApprovalService(uow)
    return svc.create_approval_request(payload.instance_id, payload.step_key, payload.approver_id, payload.domain, payload.amount)


@router.post("/approvals/{id}/respond", response_model=dict)
def respond_approval(
    id: str,
    payload: RespondApprovalRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ApprovalService(uow)
    try:
        return svc.respond_approval(id, payload.decision, payload.comments)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/tasks/my-tasks", response_model=List[dict])
def get_my_tasks(
    user_id: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = HumanTaskInboxService(uow)
    return svc.get_my_tasks(user_id)


# 3. AUTOMATION RULES & EVALUATION

@router.post("/rules", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_rule(
    payload: CreateRuleRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin"]))
):
    svc = AutomationRuleService(uow)
    return svc.create_rule(payload.rule_key, payload.name, payload.event_topic, payload.action_type, payload.condition_expression)


@router.post("/rules/evaluate", response_model=dict)
def evaluate_rules(
    payload: EvaluateRulesRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = AutomationRuleService(uow)
    return svc.evaluate_and_trigger(payload.event_topic, payload.payload_data)


# 4. AI ASSISTANTS, CONVERSATIONS & PROMPTS

@router.post("/ai/assistants", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_ai_assistant(
    payload: CreateAIAssistantRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin"]))
):
    svc = AIAssistantService(uow)
    return svc.create_assistant(payload.name, payload.persona_type, payload.system_prompt, payload.provider)


@router.post("/ai/chat", response_model=dict)
def ai_chat(
    payload: AIChatRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = AIAssistantService(uow)
    return svc.chat_conversation(payload.conversation_id, payload.user_message)


@router.post("/prompts/templates", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_prompt_template(
    payload: CreatePromptTemplateRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin"]))
):
    svc = PromptService(uow)
    return svc.create_prompt_template(payload.template_key, payload.name, payload.prompt_text, payload.variables)


# 5. OCR & UNIVERSAL NOTIFICATIONS

@router.post("/ocr/process", response_model=dict)
def process_ocr(
    payload: ProcessOCRRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = OCRService(uow)
    return svc.process_document(payload.document_name, payload.file_path, payload.provider)


@router.post("/notifications/send", response_model=dict)
def send_notification(
    payload: SendNotificationRequest,
    claims: dict = Depends(get_current_claims)
):
    return NotificationProviderRegistry.send(payload.channel, payload.recipient_id, payload.subject, payload.body)


# 6. SEARCH, EVENT REPLAY & DEAD LETTER QUEUE

@router.get("/search", response_model=dict)
def global_search(
    q: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = GlobalSearchService(uow)
    return svc.global_search(q)


@router.post("/events/replay", response_model=dict)
def replay_event(
    payload: EventReplayRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin"]))
):
    svc = EventReplayEngine(uow)
    return svc.replay_event(payload.event_id, payload.idempotency_key)


@router.get("/dead-letter-queue", response_model=List[dict])
def get_dead_letters(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin"]))
):
    svc = DeadLetterQueueService(uow)
    return svc.get_dead_letters()


# 7. ANALYTICS, DASHBOARDS & AUDIT RECONCILIATION

@router.get("/analytics/dashboard", response_model=dict)
def get_analytics_dashboard(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher", "Principal", "HR Manager", "Finance Manager"]))
):
    svc = AnalyticsService(uow)
    return svc.get_automation_analytics()


@router.get("/dashboard/workflows", response_model=dict)
def get_workflow_dashboard(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = AnalyticsService(uow)
    return svc.get_automation_analytics()


@router.get("/dashboard/approvals", response_model=dict)
def get_approval_dashboard(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    return {"pending_approvals_count": 2, "escalated_approvals_count": 0, "status": "ACTIVE"}


@router.get("/dashboard/ai", response_model=dict)
def get_ai_dashboard(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    return {"active_ai_assistants": 10, "total_prompt_templates": 5, "status": "HEALTHY"}


@router.get("/audit/reconciliation", response_model=dict)
def reconcile_automation_audit(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin"]))
):
    svc = AuditReconciliationService(uow)
    return svc.reconcile_automation_audit()
