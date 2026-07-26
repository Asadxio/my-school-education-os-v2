"""
Phase 4: AI, Analytics, Automation & Prediction — Service Layer
6 Engines, each independently composable, consuming certified domain data.

Design principles (per CTO directive):
- Phase 4 is ADDITIVE — no certified domain's tables are modified
- All engines read from source domains via read-only queries
- Recommendations and automation actions are always advisory / dispatched externally
- Prediction Engine is model-agnostic — wraps any scikit-learn / statsmodel backend
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, date, timedelta
from typing import Optional, List, Any, Dict

from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc

from src.domain.analytics.infrastructure.models import (
    # Analytics
    KPIDefinitionModel, KPISnapshotModel, DashboardModel, DashboardWidgetModel,
    # Prediction
    PredictionModelRegistryModel, PredictionJobModel, PredictionResultModel,
    # Automation
    AutomationRuleModel, AutomationExecutionModel,
    # Recommendation
    RecommendationModel, RecommendationFeedbackModel,
    # AI
    AIQueryModel,
    # Notification
    NotificationWorkflowModel, NotificationWorkflowStepModel, WorkflowExecutionModel,
    # Enums
    KPICategory, KPIStatus, PredictionDomain, PredictionStatus,
    AutomationStatus, AutomationExecutionStatus, AutomationTriggerType, AutomationActionType,
    RecommendationDomain, RecommendationStatus, AIQueryStatus,
    NotificationWorkflowStatus, WorkflowExecutionStatus,
)


def _uuid() -> str:
    return str(uuid.uuid4())


class AnalyticsIntelligenceService:
    """
    Unified Phase 4 service.
    Contains 6 engine namespaces accessed as svc.kpi_*, svc.predict_*,
    svc.automate_*, svc.recommend_*, svc.ai_*, svc.notify_*.
    """

    def __init__(self, db: Session):
        self.db = db

    # ═══════════════════════════════════════════════════════════════════
    # ENGINE 1: Analytics Engine
    # Cross-domain KPI definitions, snapshots, dashboards, widgets
    # ═══════════════════════════════════════════════════════════════════

    def create_kpi(self, data: dict) -> KPIDefinitionModel:
        kpi = KPIDefinitionModel(id=_uuid(), **data)
        self.db.add(kpi)
        self.db.commit()
        self.db.refresh(kpi)
        return kpi

    def list_kpis(self, category: Optional[str] = None) -> List[KPIDefinitionModel]:
        q = self.db.query(KPIDefinitionModel).filter(KPIDefinitionModel.is_active == True)
        if category:
            q = q.filter(KPIDefinitionModel.category == KPICategory(category))
        return q.order_by(KPIDefinitionModel.kpi_code).all()

    def get_kpi(self, kpi_id: str) -> Optional[KPIDefinitionModel]:
        return self.db.query(KPIDefinitionModel).filter_by(id=kpi_id).first()

    def record_kpi_snapshot(
        self,
        kpi_id: str,
        value: float,
        snapshot_date: date,
        dimension: Optional[str] = None,
        computed_by: str = "SYSTEM",
    ) -> KPISnapshotModel:
        kpi = self.get_kpi(kpi_id)
        if not kpi:
            raise ValueError(f"KPI {kpi_id} not found")

        # Determine status from thresholds
        status = KPIStatus.HEALTHY
        if kpi.critical_threshold is not None:
            if kpi.higher_is_better:
                if value <= kpi.critical_threshold:
                    status = KPIStatus.CRITICAL
                elif kpi.warning_threshold and value <= kpi.warning_threshold:
                    status = KPIStatus.WARNING
            else:
                if value >= kpi.critical_threshold:
                    status = KPIStatus.CRITICAL
                elif kpi.warning_threshold and value >= kpi.warning_threshold:
                    status = KPIStatus.WARNING

        snap = KPISnapshotModel(
            id=_uuid(), kpi_id=kpi_id, snapshot_date=snapshot_date,
            value=value, status=status, dimension=dimension, computed_by=computed_by,
        )
        self.db.add(snap)
        self.db.commit()
        self.db.refresh(snap)
        return snap

    def get_kpi_trend(self, kpi_id: str, days: int = 30) -> List[KPISnapshotModel]:
        cutoff = date.today() - timedelta(days=days)
        return (
            self.db.query(KPISnapshotModel)
            .filter(
                KPISnapshotModel.kpi_id == kpi_id,
                KPISnapshotModel.snapshot_date >= cutoff,
            )
            .order_by(KPISnapshotModel.snapshot_date.asc())
            .all()
        )

    def get_kpi_health_summary(self) -> dict:
        """Aggregate health across all active KPIs from latest snapshots."""
        subq = (
            self.db.query(
                KPISnapshotModel.kpi_id,
                func.max(KPISnapshotModel.snapshot_date).label("latest_date"),
            )
            .group_by(KPISnapshotModel.kpi_id)
            .subquery()
        )
        latest = (
            self.db.query(KPISnapshotModel)
            .join(subq, and_(
                KPISnapshotModel.kpi_id == subq.c.kpi_id,
                KPISnapshotModel.snapshot_date == subq.c.latest_date,
            ))
            .all()
        )
        summary = {
            "total": len(latest),
            "healthy": sum(1 for s in latest if s.status == KPIStatus.HEALTHY),
            "warning": sum(1 for s in latest if s.status == KPIStatus.WARNING),
            "critical": sum(1 for s in latest if s.status == KPIStatus.CRITICAL),
            "unknown": sum(1 for s in latest if s.status == KPIStatus.UNKNOWN),
        }
        summary["health_score"] = (
            round(summary["healthy"] / summary["total"] * 100, 1)
            if summary["total"] > 0 else 100.0
        )
        return summary

    def create_dashboard(self, data: dict, widgets: List[dict]) -> DashboardModel:
        dashboard = DashboardModel(id=_uuid(), **data)
        self.db.add(dashboard)
        self.db.flush()
        for w in widgets:
            widget = DashboardWidgetModel(id=_uuid(), dashboard_id=dashboard.id, **w)
            self.db.add(widget)
        self.db.commit()
        self.db.refresh(dashboard)
        return dashboard

    def list_dashboards(self, role: Optional[str] = None) -> List[DashboardModel]:
        q = self.db.query(DashboardModel).filter(DashboardModel.is_active == True)
        if role:
            q = q.filter(DashboardModel.target_role == role)
        return q.all()

    def get_dashboard(self, dashboard_id: str) -> Optional[DashboardModel]:
        return self.db.query(DashboardModel).filter_by(id=dashboard_id).first()

    # ═══════════════════════════════════════════════════════════════════
    # ENGINE 2: Prediction Engine
    # Model registry, job dispatch, result storage
    # ═══════════════════════════════════════════════════════════════════

    def register_prediction_model(self, data: dict) -> PredictionModelRegistryModel:
        m = PredictionModelRegistryModel(id=_uuid(), **data)
        self.db.add(m)
        self.db.commit()
        self.db.refresh(m)
        return m

    def list_prediction_models(
        self, domain: Optional[str] = None
    ) -> List[PredictionModelRegistryModel]:
        q = self.db.query(PredictionModelRegistryModel).filter_by(is_active=True)
        if domain:
            q = q.filter(PredictionModelRegistryModel.prediction_domain == PredictionDomain(domain))
        return q.all()

    def submit_prediction_job(
        self,
        job_number: str,
        model_id: str,
        input_payload: dict,
        requested_by: Optional[str] = None,
    ) -> PredictionJobModel:
        model = self.db.query(PredictionModelRegistryModel).filter_by(id=model_id).first()
        if not model:
            raise ValueError(f"Prediction model {model_id} not found")

        job = PredictionJobModel(
            id=_uuid(),
            job_number=job_number,
            model_id=model_id,
            prediction_domain=model.prediction_domain,
            input_payload=json.dumps(input_payload),
            status=PredictionStatus.QUEUED,
            requested_by=requested_by,
        )
        self.db.add(job)
        self.db.commit()
        self.db.refresh(job)
        return job

    def run_prediction_job(
        self, job_id: str, results: List[dict]
    ) -> PredictionJobModel:
        """
        Execute a prediction job and store results.
        In production this calls the model artifact; here we accept pre-computed results
        (e.g., from a Celery worker or Lambda that ran the model).
        """
        job = self.db.query(PredictionJobModel).filter_by(id=job_id).first()
        if not job:
            raise ValueError("Job not found")
        if job.status not in (PredictionStatus.QUEUED, PredictionStatus.RUNNING):
            raise ValueError(f"Job is already {job.status.value}")

        job.status = PredictionStatus.RUNNING
        job.started_at = datetime.utcnow()
        self.db.flush()

        try:
            for r in results:
                result = PredictionResultModel(
                    id=_uuid(),
                    job_id=job.id,
                    model_id=job.model_id,
                    prediction_date=date.today(),
                    **r,
                )
                self.db.add(result)
            job.status = PredictionStatus.COMPLETED
            job.completed_at = datetime.utcnow()
        except Exception as e:
            job.status = PredictionStatus.FAILED
            job.error_message = str(e)

        self.db.commit()
        self.db.refresh(job)
        return job

    def get_job_results(self, job_id: str) -> List[PredictionResultModel]:
        return (
            self.db.query(PredictionResultModel)
            .filter_by(job_id=job_id)
            .order_by(PredictionResultModel.confidence_score.desc())
            .all()
        )

    def get_high_risk_predictions(
        self, domain: str, confidence_min: float = 0.7, limit: int = 50
    ) -> List[PredictionResultModel]:
        """Surface high-confidence at-risk predictions for intervention."""
        return (
            self.db.query(PredictionResultModel)
            .join(PredictionJobModel)
            .filter(
                PredictionJobModel.prediction_domain == PredictionDomain(domain),
                PredictionResultModel.confidence_score >= confidence_min,
                PredictionResultModel.predicted_label.contains("RISK"),
            )
            .order_by(desc(PredictionResultModel.confidence_score))
            .limit(limit)
            .all()
        )

    # ═══════════════════════════════════════════════════════════════════
    # ENGINE 3: Automation Engine
    # Rule lifecycle, execution dispatch, execution log
    # ═══════════════════════════════════════════════════════════════════

    def create_automation_rule(self, data: dict) -> AutomationRuleModel:
        rule = AutomationRuleModel(id=_uuid(), **data)
        self.db.add(rule)
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def activate_automation_rule(self, rule_id: str, activated_by: str) -> AutomationRuleModel:
        rule = self._get_rule(rule_id)
        rule.status = AutomationStatus.ACTIVE
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def deactivate_automation_rule(self, rule_id: str) -> AutomationRuleModel:
        rule = self._get_rule(rule_id)
        rule.status = AutomationStatus.INACTIVE
        self.db.commit()
        self.db.refresh(rule)
        return rule

    def _get_rule(self, rule_id: str) -> AutomationRuleModel:
        r = self.db.query(AutomationRuleModel).filter_by(id=rule_id).first()
        if not r:
            raise ValueError(f"Automation rule {rule_id} not found")
        return r

    def trigger_automation_rule(
        self,
        rule_id: str,
        trigger_context: dict,
    ) -> AutomationExecutionModel:
        """
        Dispatch an automation rule execution.
        The actual action (send_notification / call_webhook) is carried out by
        the caller or an async worker; this records the intent and outcome.
        """
        rule = self._get_rule(rule_id)
        if rule.status != AutomationStatus.ACTIVE:
            raise ValueError(f"Rule {rule.rule_code} is not ACTIVE")

        execution = AutomationExecutionModel(
            id=_uuid(),
            rule_id=rule_id,
            status=AutomationExecutionStatus.TRIGGERED,
            trigger_context=json.dumps(trigger_context),
            action_payload=rule.action_config,
            triggered_at=datetime.utcnow(),
        )
        self.db.add(execution)
        self.db.commit()
        self.db.refresh(execution)
        return execution

    def complete_execution(
        self,
        execution_id: str,
        success: bool,
        result: Optional[dict] = None,
        error: Optional[str] = None,
    ) -> AutomationExecutionModel:
        exe = self.db.query(AutomationExecutionModel).filter_by(id=execution_id).first()
        if not exe:
            raise ValueError("Execution not found")
        exe.status = (
            AutomationExecutionStatus.SUCCEEDED if success
            else AutomationExecutionStatus.FAILED
        )
        exe.result = json.dumps(result) if result else None
        exe.error_message = error
        exe.completed_at = datetime.utcnow()
        if exe.triggered_at:
            exe.duration_ms = int(
                (exe.completed_at - exe.triggered_at).total_seconds() * 1000
            )
        self.db.commit()
        self.db.refresh(exe)
        return exe

    def list_automation_rules(
        self, status: Optional[str] = None
    ) -> List[AutomationRuleModel]:
        q = self.db.query(AutomationRuleModel)
        if status:
            q = q.filter(AutomationRuleModel.status == AutomationStatus(status))
        return q.order_by(AutomationRuleModel.priority).all()

    def list_executions(self, rule_id: Optional[str] = None, limit: int = 50) -> List[AutomationExecutionModel]:
        q = self.db.query(AutomationExecutionModel)
        if rule_id:
            q = q.filter(AutomationExecutionModel.rule_id == rule_id)
        return q.order_by(desc(AutomationExecutionModel.triggered_at)).limit(limit).all()

    # ═══════════════════════════════════════════════════════════════════
    # ENGINE 4: Recommendation Engine
    # Generate, review, feedback
    # ═══════════════════════════════════════════════════════════════════

    def create_recommendation(self, data: dict) -> RecommendationModel:
        rec = RecommendationModel(
            id=_uuid(),
            recommendation_code=data.pop("recommendation_code", _uuid()[:8].upper()),
            **data,
        )
        self.db.add(rec)
        self.db.commit()
        self.db.refresh(rec)
        return rec

    def list_recommendations(
        self,
        domain: Optional[str] = None,
        status: Optional[str] = None,
        entity_id: Optional[str] = None,
    ) -> List[RecommendationModel]:
        q = self.db.query(RecommendationModel)
        if domain:
            q = q.filter(RecommendationModel.domain == RecommendationDomain(domain))
        if status:
            q = q.filter(RecommendationModel.status == RecommendationStatus(status))
        if entity_id:
            q = q.filter(RecommendationModel.target_entity_id == entity_id)
        return q.order_by(desc(RecommendationModel.created_at)).all()

    def review_recommendation(
        self,
        rec_id: str,
        action: str,  # ACCEPTED / REJECTED
        reviewed_by: str,
        notes: Optional[str] = None,
    ) -> RecommendationModel:
        rec = self.db.query(RecommendationModel).filter_by(id=rec_id).first()
        if not rec:
            raise ValueError("Recommendation not found")
        if rec.status != RecommendationStatus.PENDING:
            raise ValueError(f"Recommendation is already {rec.status.value}")
        rec.status = RecommendationStatus(action)
        rec.reviewed_by = reviewed_by
        rec.reviewed_at = datetime.utcnow()
        rec.review_notes = notes
        self.db.commit()
        self.db.refresh(rec)
        return rec

    def add_recommendation_feedback(
        self, rec_id: str, feedback: dict
    ) -> RecommendationFeedbackModel:
        fb = RecommendationFeedbackModel(id=_uuid(), recommendation_id=rec_id, **feedback)
        self.db.add(fb)
        self.db.commit()
        self.db.refresh(fb)
        return fb

    # ═══════════════════════════════════════════════════════════════════
    # ENGINE 5: AI Assistant Gateway
    # NL query ingestion, intent detection, answer storage
    # ═══════════════════════════════════════════════════════════════════

    def submit_ai_query(
        self,
        user_id: str,
        query_text: str,
        user_role: Optional[str] = None,
    ) -> AIQueryModel:
        query = AIQueryModel(
            id=_uuid(),
            query_number=f"AIQ-{_uuid()[:6].upper()}",
            user_id=user_id,
            user_role=user_role,
            query_text=query_text,
            status=AIQueryStatus.PENDING,
        )
        self.db.add(query)
        self.db.commit()
        self.db.refresh(query)
        return query

    def answer_ai_query(
        self,
        query_id: str,
        answer_text: str,
        answer_data: Optional[dict] = None,
        sources: Optional[List[str]] = None,
        model_used: Optional[str] = None,
        prompt_tokens: Optional[int] = None,
        completion_tokens: Optional[int] = None,
        latency_ms: Optional[int] = None,
    ) -> AIQueryModel:
        q = self.db.query(AIQueryModel).filter_by(id=query_id).first()
        if not q:
            raise ValueError("Query not found")
        q.status = AIQueryStatus.ANSWERED
        q.answer_text = answer_text
        q.answer_data = json.dumps(answer_data) if answer_data else None
        q.sources = json.dumps(sources) if sources else None
        q.model_used = model_used
        q.prompt_tokens = prompt_tokens
        q.completion_tokens = completion_tokens
        q.latency_ms = latency_ms
        q.answered_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(q)
        return q

    def fail_ai_query(self, query_id: str, error: str) -> AIQueryModel:
        q = self.db.query(AIQueryModel).filter_by(id=query_id).first()
        if not q:
            raise ValueError("Query not found")
        q.status = AIQueryStatus.FAILED
        q.error_message = error
        self.db.commit()
        self.db.refresh(q)
        return q

    def rate_ai_query(self, query_id: str, score: int) -> AIQueryModel:
        if not 1 <= score <= 5:
            raise ValueError("Score must be between 1 and 5")
        q = self.db.query(AIQueryModel).filter_by(id=query_id).first()
        if not q:
            raise ValueError("Query not found")
        q.feedback_score = score
        self.db.commit()
        self.db.refresh(q)
        return q

    def list_ai_queries(
        self, user_id: Optional[str] = None, status: Optional[str] = None, limit: int = 50
    ) -> List[AIQueryModel]:
        q = self.db.query(AIQueryModel)
        if user_id:
            q = q.filter(AIQueryModel.user_id == user_id)
        if status:
            q = q.filter(AIQueryModel.status == AIQueryStatus(status))
        return q.order_by(desc(AIQueryModel.created_at)).limit(limit).all()

    # ═══════════════════════════════════════════════════════════════════
    # ENGINE 6: Notification Orchestrator
    # Multi-step workflow definition, triggering, execution tracking
    # ═══════════════════════════════════════════════════════════════════

    def create_workflow(
        self, data: dict, steps: List[dict]
    ) -> NotificationWorkflowModel:
        workflow = NotificationWorkflowModel(id=_uuid(), **data)
        self.db.add(workflow)
        self.db.flush()
        for i, s in enumerate(steps, start=1):
            s.setdefault("step_number", i)
            step = NotificationWorkflowStepModel(
                id=_uuid(), workflow_id=workflow.id, **s
            )
            self.db.add(step)
        self.db.commit()
        self.db.refresh(workflow)
        return workflow

    def activate_workflow(self, workflow_id: str) -> NotificationWorkflowModel:
        wf = self._get_workflow(workflow_id)
        if not wf.steps:
            raise ValueError("Workflow must have at least one step before activation")
        wf.status = NotificationWorkflowStatus.ACTIVE
        self.db.commit()
        self.db.refresh(wf)
        return wf

    def _get_workflow(self, workflow_id: str) -> NotificationWorkflowModel:
        wf = self.db.query(NotificationWorkflowModel).filter_by(id=workflow_id).first()
        if not wf:
            raise ValueError(f"Workflow {workflow_id} not found")
        return wf

    def trigger_workflow(
        self,
        workflow_id: str,
        trigger_payload: dict,
        entity_id: Optional[str] = None,
        entity_type: Optional[str] = None,
    ) -> WorkflowExecutionModel:
        wf = self._get_workflow(workflow_id)
        if wf.status != NotificationWorkflowStatus.ACTIVE:
            raise ValueError(f"Workflow {wf.workflow_code} is not ACTIVE")

        execution = WorkflowExecutionModel(
            id=_uuid(),
            workflow_id=workflow_id,
            trigger_event=wf.trigger_event,
            trigger_payload=json.dumps(trigger_payload),
            entity_id=entity_id,
            entity_type=entity_type,
            status=WorkflowExecutionStatus.TRIGGERED,
            total_steps=len(wf.steps),
        )
        self.db.add(execution)
        self.db.commit()
        self.db.refresh(execution)
        return execution

    def advance_workflow_execution(
        self, execution_id: str, step_succeeded: bool, error: Optional[str] = None
    ) -> WorkflowExecutionModel:
        exe = self.db.query(WorkflowExecutionModel).filter_by(id=execution_id).first()
        if not exe:
            raise ValueError("Execution not found")

        if step_succeeded:
            exe.steps_completed += 1
        else:
            exe.steps_failed += 1

        exe.current_step += 1
        exe.status = WorkflowExecutionStatus.IN_PROGRESS

        if exe.steps_completed + exe.steps_failed >= exe.total_steps:
            exe.status = (
                WorkflowExecutionStatus.COMPLETED
                if exe.steps_failed == 0
                else WorkflowExecutionStatus.FAILED
            )
            exe.completed_at = datetime.utcnow()
            if error:
                exe.error_message = error

        self.db.commit()
        self.db.refresh(exe)
        return exe

    def list_workflows(self, status: Optional[str] = None) -> List[NotificationWorkflowModel]:
        q = self.db.query(NotificationWorkflowModel)
        if status:
            q = q.filter(NotificationWorkflowModel.status == NotificationWorkflowStatus(status))
        return q.order_by(NotificationWorkflowModel.workflow_code).all()

    def list_workflow_executions(
        self, workflow_id: Optional[str] = None, limit: int = 50
    ) -> List[WorkflowExecutionModel]:
        q = self.db.query(WorkflowExecutionModel)
        if workflow_id:
            q = q.filter(WorkflowExecutionModel.workflow_id == workflow_id)
        return q.order_by(desc(WorkflowExecutionModel.started_at)).limit(limit).all()

    # ═══════════════════════════════════════════════════════════════════
    # CROSS-ENGINE: Platform Intelligence Summary
    # ═══════════════════════════════════════════════════════════════════

    def get_platform_intelligence_summary(self) -> dict:
        """
        Single endpoint for executive dashboard — aggregates all 6 engines.
        """
        kpi_health = self.get_kpi_health_summary()

        active_rules = self.db.query(AutomationRuleModel).filter_by(
            status=AutomationStatus.ACTIVE
        ).count()

        pending_recs = self.db.query(RecommendationModel).filter_by(
            status=RecommendationStatus.PENDING
        ).count()

        active_workflows = self.db.query(NotificationWorkflowModel).filter_by(
            status=NotificationWorkflowStatus.ACTIVE
        ).count()

        recent_queries = self.db.query(AIQueryModel).filter(
            AIQueryModel.created_at >= datetime.utcnow() - timedelta(days=1)
        ).count()

        running_jobs = self.db.query(PredictionJobModel).filter(
            PredictionJobModel.status.in_([PredictionStatus.QUEUED, PredictionStatus.RUNNING])
        ).count()

        return {
            "analytics": kpi_health,
            "automation": {"active_rules": active_rules},
            "recommendations": {"pending": pending_recs},
            "notifications": {"active_workflows": active_workflows},
            "ai_assistant": {"queries_last_24h": recent_queries},
            "predictions": {"running_jobs": running_jobs},
        }
