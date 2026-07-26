"""
Phase 4: AI, Analytics, Automation & Prediction — REST API (42 endpoints)
Prefix: /intelligence/v1
Cross-cutting intelligence layer — all reads from certified domain data,
all writes are advisory/additive (no certified domain tables modified).
"""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.shared.events.outbox import SessionLocal
from src.domain.analytics.application.intelligence_service import AnalyticsIntelligenceService

router = APIRouter(prefix="/intelligence/v1", tags=["Phase 4 Intelligence"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_svc(db: Session = Depends(get_db)) -> AnalyticsIntelligenceService:
    return AnalyticsIntelligenceService(db)


# ── Pydantic Schemas ──────────────────────────────────────────────────────────

class KPICreate(BaseModel):
    kpi_code: str
    name: str
    category: str
    source_domain: str
    unit: Optional[str] = None
    description: Optional[str] = None
    formula: Optional[str] = None
    warning_threshold: Optional[float] = None
    critical_threshold: Optional[float] = None
    higher_is_better: bool = True
    refresh_frequency: str = "DAILY"

class KPIResponse(BaseModel):
    id: str; kpi_code: str; name: str; category: str
    source_domain: str; unit: Optional[str]; is_active: bool
    warning_threshold: Optional[float]; critical_threshold: Optional[float]
    class Config: from_attributes = True

class SnapshotCreate(BaseModel):
    value: float
    snapshot_date: date
    dimension: Optional[str] = None
    computed_by: str = "SYSTEM"

class SnapshotResponse(BaseModel):
    id: str; kpi_id: str; snapshot_date: date
    value: float; status: str; dimension: Optional[str]
    class Config: from_attributes = True

class WidgetInput(BaseModel):
    widget_type: str; title: str
    kpi_id: Optional[str] = None
    config: Optional[str] = None
    position_x: int = 0; position_y: int = 0
    width: int = 4; height: int = 3

class DashboardCreate(BaseModel):
    dashboard_code: str; name: str
    target_role: Optional[str] = None
    description: Optional[str] = None
    created_by: Optional[str] = None
    widgets: List[WidgetInput] = []

class DashboardResponse(BaseModel):
    id: str; dashboard_code: str; name: str
    target_role: Optional[str]; is_active: bool
    class Config: from_attributes = True

class PredictionModelCreate(BaseModel):
    model_code: str; name: str
    prediction_domain: str
    algorithm: Optional[str] = None
    version: str = "1.0"
    accuracy: Optional[float] = None
    feature_list: Optional[List[str]] = None
    training_data_from: Optional[date] = None
    training_data_to: Optional[date] = None
    model_artifact_path: Optional[str] = None

class PredictionModelResponse(BaseModel):
    id: str; model_code: str; name: str
    prediction_domain: str; algorithm: Optional[str]
    version: str; accuracy: Optional[float]; is_active: bool
    class Config: from_attributes = True

class PredictionJobCreate(BaseModel):
    job_number: str; model_id: str
    input_payload: dict = {}
    requested_by: Optional[str] = None

class PredictionJobResponse(BaseModel):
    id: str; job_number: str; model_id: str
    prediction_domain: str; status: str
    requested_by: Optional[str]
    class Config: from_attributes = True

class PredictionResultInput(BaseModel):
    entity_id: Optional[str] = None
    entity_type: Optional[str] = None
    predicted_value: Optional[float] = None
    predicted_label: Optional[str] = None
    confidence_score: Optional[float] = None
    explanation: Optional[str] = None

class PredictionResultResponse(BaseModel):
    id: str; job_id: str; entity_id: Optional[str]
    predicted_label: Optional[str]; confidence_score: Optional[float]
    prediction_date: date
    class Config: from_attributes = True

class AutomationRuleCreate(BaseModel):
    rule_code: str; name: str
    trigger_type: str; action_type: str
    trigger_config: Optional[dict] = None
    action_config: Optional[dict] = None
    condition: Optional[str] = None
    description: Optional[str] = None
    priority: int = 5
    cooldown_minutes: int = 0
    source_domain: Optional[str] = None
    created_by: Optional[str] = None

class AutomationRuleResponse(BaseModel):
    id: str; rule_code: str; name: str
    trigger_type: str; action_type: str; status: str; priority: int
    class Config: from_attributes = True

class TriggerExecutionRequest(BaseModel):
    trigger_context: dict = {}

class ExecutionCompleteRequest(BaseModel):
    success: bool
    result: Optional[dict] = None
    error: Optional[str] = None

class ExecutionResponse(BaseModel):
    id: str; rule_id: str; status: str
    triggered_at: Optional[str]; completed_at: Optional[str]; duration_ms: Optional[int]
    class Config: from_attributes = True

class RecommendationCreate(BaseModel):
    domain: str; title: str
    description: Optional[str] = None
    rationale: Optional[str] = None
    confidence: Optional[float] = None
    target_entity_id: Optional[str] = None
    target_entity_type: Optional[str] = None
    valid_until: Optional[date] = None
    source_model_id: Optional[str] = None

class ReviewRequest(BaseModel):
    action: str  # ACCEPTED / REJECTED
    reviewed_by: str
    notes: Optional[str] = None

class RecommendationResponse(BaseModel):
    id: str; recommendation_code: str; domain: str
    title: str; status: str; confidence: Optional[float]
    target_entity_id: Optional[str]; valid_until: Optional[date]
    class Config: from_attributes = True

class FeedbackCreate(BaseModel):
    feedback_by: str
    was_helpful: Optional[bool] = None
    outcome: Optional[str] = None
    outcome_value: Optional[float] = None
    notes: Optional[str] = None

class AIQueryCreate(BaseModel):
    user_id: str
    query_text: str
    user_role: Optional[str] = None

class AIQueryResponse(BaseModel):
    id: str; query_number: str; user_id: str
    query_text: str; status: str
    answer_text: Optional[str] = None
    class Config: from_attributes = True

class AnswerRequest(BaseModel):
    answer_text: str
    answer_data: Optional[dict] = None
    sources: Optional[List[str]] = None
    model_used: Optional[str] = None
    prompt_tokens: Optional[int] = None
    completion_tokens: Optional[int] = None
    latency_ms: Optional[int] = None

class RateRequest(BaseModel):
    score: int  # 1-5

class WorkflowStepInput(BaseModel):
    step_name: str; action_type: str
    action_config: Optional[dict] = None
    delay_minutes: int = 0
    condition: Optional[str] = None
    is_escalation: bool = False

class WorkflowCreate(BaseModel):
    workflow_code: str; name: str
    trigger_event: str
    source_domain: Optional[str] = None
    description: Optional[str] = None
    created_by: Optional[str] = None
    cooldown_hours: int = 24
    steps: List[WorkflowStepInput] = []

class WorkflowResponse(BaseModel):
    id: str; workflow_code: str; name: str
    trigger_event: str; status: str
    class Config: from_attributes = True

class TriggerWorkflowRequest(BaseModel):
    trigger_payload: dict = {}
    entity_id: Optional[str] = None
    entity_type: Optional[str] = None

class WorkflowExecutionResponse(BaseModel):
    id: str; workflow_id: str; status: str
    total_steps: int; steps_completed: int; steps_failed: int; current_step: int
    class Config: from_attributes = True

class AdvanceStepRequest(BaseModel):
    step_succeeded: bool
    error: Optional[str] = None


# ── ENGINE 1: Analytics / KPI ─────────────────────────────────────────────────

@router.post("/kpis", response_model=KPIResponse, status_code=201)
def create_kpi(payload: KPICreate, svc=Depends(get_svc)):
    return svc.create_kpi(payload.model_dump())

@router.get("/kpis", response_model=List[KPIResponse])
def list_kpis(category: Optional[str] = Query(None), svc=Depends(get_svc)):
    return svc.list_kpis(category)

@router.get("/kpis/{kpi_id}", response_model=KPIResponse)
def get_kpi(kpi_id: str, svc=Depends(get_svc)):
    obj = svc.get_kpi(kpi_id)
    if not obj:
        raise HTTPException(404, "KPI not found")
    return obj

@router.post("/kpis/{kpi_id}/snapshots", response_model=SnapshotResponse, status_code=201)
def record_snapshot(kpi_id: str, payload: SnapshotCreate, svc=Depends(get_svc)):
    try:
        return svc.record_kpi_snapshot(
            kpi_id=kpi_id, value=payload.value,
            snapshot_date=payload.snapshot_date,
            dimension=payload.dimension, computed_by=payload.computed_by,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.get("/kpis/{kpi_id}/trend", response_model=List[SnapshotResponse])
def kpi_trend(kpi_id: str, days: int = Query(30, ge=1, le=365), svc=Depends(get_svc)):
    return svc.get_kpi_trend(kpi_id, days)

@router.get("/kpis/health/summary")
def kpi_health_summary(svc=Depends(get_svc)):
    return svc.get_kpi_health_summary()

@router.post("/dashboards", response_model=DashboardResponse, status_code=201)
def create_dashboard(payload: DashboardCreate, svc=Depends(get_svc)):
    data = payload.model_dump(exclude={"widgets"})
    widgets = [w.model_dump() for w in payload.widgets]
    return svc.create_dashboard(data, widgets)

@router.get("/dashboards", response_model=List[DashboardResponse])
def list_dashboards(role: Optional[str] = Query(None), svc=Depends(get_svc)):
    return svc.list_dashboards(role)

@router.get("/dashboards/{dashboard_id}", response_model=DashboardResponse)
def get_dashboard(dashboard_id: str, svc=Depends(get_svc)):
    obj = svc.get_dashboard(dashboard_id)
    if not obj:
        raise HTTPException(404, "Dashboard not found")
    return obj


# ── ENGINE 2: Prediction Engine ───────────────────────────────────────────────

@router.post("/predictions/models", response_model=PredictionModelResponse, status_code=201)
def register_model(payload: PredictionModelCreate, svc=Depends(get_svc)):
    data = payload.model_dump()
    if data.get("feature_list"):
        import json
        data["feature_list"] = json.dumps(data["feature_list"])
    return svc.register_prediction_model(data)

@router.get("/predictions/models", response_model=List[PredictionModelResponse])
def list_models(domain: Optional[str] = Query(None), svc=Depends(get_svc)):
    return svc.list_prediction_models(domain)

@router.post("/predictions/jobs", response_model=PredictionJobResponse, status_code=201)
def submit_job(payload: PredictionJobCreate, svc=Depends(get_svc)):
    try:
        return svc.submit_prediction_job(
            job_number=payload.job_number,
            model_id=payload.model_id,
            input_payload=payload.input_payload,
            requested_by=payload.requested_by,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/predictions/jobs/{job_id}/run", response_model=PredictionJobResponse)
def run_job(job_id: str, results: List[PredictionResultInput], svc=Depends(get_svc)):
    try:
        return svc.run_prediction_job(job_id, [r.model_dump() for r in results])
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.get("/predictions/jobs/{job_id}/results", response_model=List[PredictionResultResponse])
def get_results(job_id: str, svc=Depends(get_svc)):
    return svc.get_job_results(job_id)

@router.get("/predictions/high-risk", response_model=List[PredictionResultResponse])
def high_risk(
    domain: str = Query(...),
    confidence_min: float = Query(0.7, ge=0.0, le=1.0),
    svc=Depends(get_svc),
):
    try:
        return svc.get_high_risk_predictions(domain, confidence_min)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── ENGINE 3: Automation Engine ───────────────────────────────────────────────

@router.post("/automation/rules", response_model=AutomationRuleResponse, status_code=201)
def create_rule(payload: AutomationRuleCreate, svc=Depends(get_svc)):
    import json
    data = payload.model_dump()
    if data.get("trigger_config"):
        data["trigger_config"] = json.dumps(data["trigger_config"])
    if data.get("action_config"):
        data["action_config"] = json.dumps(data["action_config"])
    return svc.create_automation_rule(data)

@router.get("/automation/rules", response_model=List[AutomationRuleResponse])
def list_rules(status: Optional[str] = Query(None), svc=Depends(get_svc)):
    return svc.list_automation_rules(status)

@router.post("/automation/rules/{rule_id}/activate", response_model=AutomationRuleResponse)
def activate_rule(rule_id: str, activated_by: str = Query(...), svc=Depends(get_svc)):
    try:
        return svc.activate_automation_rule(rule_id, activated_by)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/automation/rules/{rule_id}/deactivate", response_model=AutomationRuleResponse)
def deactivate_rule(rule_id: str, svc=Depends(get_svc)):
    try:
        return svc.deactivate_automation_rule(rule_id)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/automation/rules/{rule_id}/trigger", response_model=ExecutionResponse, status_code=201)
def trigger_rule(rule_id: str, payload: TriggerExecutionRequest, svc=Depends(get_svc)):
    try:
        e = svc.trigger_automation_rule(rule_id, payload.trigger_context)
        return ExecutionResponse(
            id=e.id, rule_id=e.rule_id, status=e.status.value,
            triggered_at=str(e.triggered_at), completed_at=None, duration_ms=None,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/automation/executions/{execution_id}/complete", response_model=ExecutionResponse)
def complete_execution(execution_id: str, payload: ExecutionCompleteRequest, svc=Depends(get_svc)):
    try:
        e = svc.complete_execution(execution_id, payload.success, payload.result, payload.error)
        return ExecutionResponse(
            id=e.id, rule_id=e.rule_id, status=e.status.value,
            triggered_at=str(e.triggered_at),
            completed_at=str(e.completed_at) if e.completed_at else None,
            duration_ms=e.duration_ms,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.get("/automation/executions", response_model=List[ExecutionResponse])
def list_executions(rule_id: Optional[str] = Query(None), svc=Depends(get_svc)):
    execs = svc.list_executions(rule_id)
    return [
        ExecutionResponse(
            id=e.id, rule_id=e.rule_id, status=e.status.value,
            triggered_at=str(e.triggered_at),
            completed_at=str(e.completed_at) if e.completed_at else None,
            duration_ms=e.duration_ms,
        ) for e in execs
    ]


# ── ENGINE 4: Recommendation Engine ──────────────────────────────────────────

@router.post("/recommendations", response_model=RecommendationResponse, status_code=201)
def create_recommendation(payload: RecommendationCreate, svc=Depends(get_svc)):
    return svc.create_recommendation(payload.model_dump())

@router.get("/recommendations", response_model=List[RecommendationResponse])
def list_recommendations(
    domain: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    entity_id: Optional[str] = Query(None),
    svc=Depends(get_svc),
):
    return svc.list_recommendations(domain, status, entity_id)

@router.post("/recommendations/{rec_id}/review", response_model=RecommendationResponse)
def review_recommendation(rec_id: str, payload: ReviewRequest, svc=Depends(get_svc)):
    try:
        return svc.review_recommendation(rec_id, payload.action, payload.reviewed_by, payload.notes)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/recommendations/{rec_id}/feedback", status_code=201)
def add_feedback(rec_id: str, payload: FeedbackCreate, svc=Depends(get_svc)):
    fb = svc.add_recommendation_feedback(rec_id, payload.model_dump())
    return {"id": fb.id, "recommendation_id": fb.recommendation_id, "was_helpful": fb.was_helpful}


# ── ENGINE 5: AI Assistant Gateway ───────────────────────────────────────────

@router.post("/ai/queries", response_model=AIQueryResponse, status_code=201)
def submit_query(payload: AIQueryCreate, svc=Depends(get_svc)):
    return svc.submit_ai_query(
        user_id=payload.user_id,
        query_text=payload.query_text,
        user_role=payload.user_role,
    )

@router.get("/ai/queries", response_model=List[AIQueryResponse])
def list_queries(
    user_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    svc=Depends(get_svc),
):
    return svc.list_ai_queries(user_id, status)

@router.post("/ai/queries/{query_id}/answer", response_model=AIQueryResponse)
def answer_query(query_id: str, payload: AnswerRequest, svc=Depends(get_svc)):
    try:
        return svc.answer_ai_query(
            query_id=query_id,
            answer_text=payload.answer_text,
            answer_data=payload.answer_data,
            sources=payload.sources,
            model_used=payload.model_used,
            prompt_tokens=payload.prompt_tokens,
            completion_tokens=payload.completion_tokens,
            latency_ms=payload.latency_ms,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/ai/queries/{query_id}/fail", response_model=AIQueryResponse)
def fail_query(query_id: str, error: str = Query(...), svc=Depends(get_svc)):
    try:
        return svc.fail_ai_query(query_id, error)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/ai/queries/{query_id}/rate", response_model=AIQueryResponse)
def rate_query(query_id: str, payload: RateRequest, svc=Depends(get_svc)):
    try:
        return svc.rate_ai_query(query_id, payload.score)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── ENGINE 6: Notification Orchestrator ──────────────────────────────────────

@router.post("/workflows", response_model=WorkflowResponse, status_code=201)
def create_workflow(payload: WorkflowCreate, svc=Depends(get_svc)):
    data = payload.model_dump(exclude={"steps"})
    import json
    steps = []
    for s in payload.steps:
        sd = s.model_dump()
        if sd.get("action_config"):
            sd["action_config"] = json.dumps(sd["action_config"])
        steps.append(sd)
    return svc.create_workflow(data, steps)

@router.get("/workflows", response_model=List[WorkflowResponse])
def list_workflows(status: Optional[str] = Query(None), svc=Depends(get_svc)):
    return svc.list_workflows(status)

@router.post("/workflows/{workflow_id}/activate", response_model=WorkflowResponse)
def activate_workflow(workflow_id: str, svc=Depends(get_svc)):
    try:
        return svc.activate_workflow(workflow_id)
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.post("/workflows/{workflow_id}/trigger", response_model=WorkflowExecutionResponse, status_code=201)
def trigger_workflow(workflow_id: str, payload: TriggerWorkflowRequest, svc=Depends(get_svc)):
    try:
        return svc.trigger_workflow(
            workflow_id=workflow_id,
            trigger_payload=payload.trigger_payload,
            entity_id=payload.entity_id,
            entity_type=payload.entity_type,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))

@router.get("/workflows/{workflow_id}/executions", response_model=List[WorkflowExecutionResponse])
def list_executions_wf(workflow_id: str, svc=Depends(get_svc)):
    return svc.list_workflow_executions(workflow_id)

@router.post("/workflow-executions/{execution_id}/advance", response_model=WorkflowExecutionResponse)
def advance_step(execution_id: str, payload: AdvanceStepRequest, svc=Depends(get_svc)):
    try:
        return svc.advance_workflow_execution(execution_id, payload.step_succeeded, payload.error)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Platform Intelligence Summary ─────────────────────────────────────────────

@router.get("/summary")
def intelligence_summary(svc=Depends(get_svc)):
    return svc.get_platform_intelligence_summary()
