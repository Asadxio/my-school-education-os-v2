"""
Phase 4: AI, Analytics, Automation & Prediction — SQLAlchemy Models
CTO-Approved Cross-Cutting Intelligence Layer

6 Engines:
  1. Analytics Engine  — Cross-domain KPIs, dashboards, snapshots
  2. Prediction Engine — ML model registry, prediction jobs, results
  3. Automation Engine — Rule-based workflows, triggers, execution log
  4. Recommendation Engine — Domain recommendations, feedback loop
  5. AI Assistant Gateway — Natural-language ERP queries, response log
  6. Notification Orchestrator — Multi-step event-driven notification workflows

BACKWARD COMPATIBILITY: analytics_reports table (legacy stub) preserved.
"""

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Date,
    Text, Numeric, ForeignKey, Enum as SAEnum
)
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid
from enum import Enum as PyEnum

from src.shared.events.outbox import Base


def _uuid() -> str:
    return str(uuid.uuid4())


# ── Local enums ───────────────────────────────────────────────────────────────

class KPICategory(str, PyEnum):
    ACADEMIC = "ACADEMIC"
    FINANCIAL = "FINANCIAL"
    OPERATIONAL = "OPERATIONAL"
    STUDENT_WELFARE = "STUDENT_WELFARE"
    STAFF = "STAFF"

class KPIStatus(str, PyEnum):
    HEALTHY = "HEALTHY"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"
    UNKNOWN = "UNKNOWN"

class PredictionDomain(str, PyEnum):
    ATTENDANCE = "ATTENDANCE"
    FEE_DEFAULT = "FEE_DEFAULT"
    INVENTORY_DEMAND = "INVENTORY_DEMAND"
    TRANSPORT_ETA = "TRANSPORT_ETA"
    STUDENT_PERFORMANCE = "STUDENT_PERFORMANCE"
    STAFFING = "STAFFING"

class PredictionStatus(str, PyEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class AutomationTriggerType(str, PyEnum):
    SCHEDULE = "SCHEDULE"
    EVENT = "EVENT"
    THRESHOLD = "THRESHOLD"
    MANUAL = "MANUAL"

class AutomationActionType(str, PyEnum):
    SEND_NOTIFICATION = "SEND_NOTIFICATION"
    CREATE_TASK = "CREATE_TASK"
    ESCALATE = "ESCALATE"
    GENERATE_REPORT = "GENERATE_REPORT"
    CALL_WEBHOOK = "CALL_WEBHOOK"
    POST_JOURNAL = "POST_JOURNAL"

class AutomationStatus(str, PyEnum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    DRAFT = "DRAFT"

class AutomationExecutionStatus(str, PyEnum):
    TRIGGERED = "TRIGGERED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"

class RecommendationDomain(str, PyEnum):
    STAFFING = "STAFFING"
    TIMETABLE = "TIMETABLE"
    PROCUREMENT = "PROCUREMENT"
    INTERVENTION = "INTERVENTION"
    TRANSPORT = "TRANSPORT"
    BUDGET = "BUDGET"

class RecommendationStatus(str, PyEnum):
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"

class AIQueryStatus(str, PyEnum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    ANSWERED = "ANSWERED"
    FAILED = "FAILED"

class NotificationWorkflowStatus(str, PyEnum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    ARCHIVED = "ARCHIVED"

class WorkflowExecutionStatus(str, PyEnum):
    TRIGGERED = "TRIGGERED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


# ── PRESERVED LEGACY MODEL ────────────────────────────────────────────────────

class ReportModel(Base):
    """Legacy analytics report model — preserved for backward compatibility."""
    __tablename__ = "analytics_reports"
    id = Column(String, primary_key=True)
    report_type = Column(String, nullable=False)
    generated_by = Column(String, nullable=False)
    s3_key = Column(String, nullable=False)
    generated_at = Column(DateTime, nullable=False)


# ── ENGINE 1: Analytics Engine ────────────────────────────────────────────────

class KPIDefinitionModel(Base):
    """
    Cross-domain KPI definition.
    A KPI formula reads from any certified domain (Attendance, Finance, etc.)
    and produces a scalar value compared against thresholds.
    """
    __tablename__ = "analytics_kpi_definitions"

    id = Column(String, primary_key=True, default=_uuid)
    kpi_code = Column(String(30), unique=True, nullable=False)
    name = Column(String(120), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(SAEnum(KPICategory), nullable=False)
    unit = Column(String(20), nullable=True)          # %, count, INR, days
    source_domain = Column(String(40), nullable=False) # ATTENDANCE / FINANCE / etc.
    formula = Column(Text, nullable=True)              # Human-readable formula
    warning_threshold = Column(Float, nullable=True)
    critical_threshold = Column(Float, nullable=True)
    higher_is_better = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    refresh_frequency = Column(String(20), default="DAILY")  # REALTIME/HOURLY/DAILY
    created_at = Column(DateTime, default=datetime.utcnow)

    snapshots = relationship("KPISnapshotModel", back_populates="kpi")


class KPISnapshotModel(Base):
    """
    Point-in-time KPI reading.
    Immutable — snapshots are never edited, only appended.
    """
    __tablename__ = "analytics_kpi_snapshots"

    id = Column(String, primary_key=True, default=_uuid)
    kpi_id = Column(String, ForeignKey("analytics_kpi_definitions.id"), nullable=False)
    snapshot_date = Column(Date, nullable=False)
    value = Column(Float, nullable=False)
    status = Column(SAEnum(KPIStatus), nullable=False)
    dimension = Column(String(80), nullable=True)    # e.g. "CLASS-5A", "DEPT-SCIENCE"
    notes = Column(Text, nullable=True)
    computed_by = Column(String(40), nullable=True)   # SYSTEM / user_id
    created_at = Column(DateTime, default=datetime.utcnow)

    kpi = relationship("KPIDefinitionModel", back_populates="snapshots")


class DashboardModel(Base):
    """
    Saved dashboard configuration.
    Stores layout and widget config as JSON; actual data is fetched at runtime.
    """
    __tablename__ = "analytics_dashboards"

    id = Column(String, primary_key=True, default=_uuid)
    dashboard_code = Column(String(30), unique=True, nullable=False)
    name = Column(String(120), nullable=False)
    description = Column(Text, nullable=True)
    target_role = Column(String(40), nullable=True)   # PRINCIPAL / TEACHER / CFO
    layout_config = Column(Text, nullable=True)        # JSON widget config
    is_default = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    widgets = relationship("DashboardWidgetModel", back_populates="dashboard")


class DashboardWidgetModel(Base):
    """Individual widget in a dashboard — links to KPI or a custom query."""
    __tablename__ = "analytics_dashboard_widgets"

    id = Column(String, primary_key=True, default=_uuid)
    dashboard_id = Column(String, ForeignKey("analytics_dashboards.id"), nullable=False)
    widget_type = Column(String(30), nullable=False)  # KPI_CARD / CHART / TABLE / HEATMAP
    title = Column(String(80), nullable=False)
    kpi_id = Column(String, ForeignKey("analytics_kpi_definitions.id"), nullable=True)
    config = Column(Text, nullable=True)               # JSON: chart type, filters, etc.
    position_x = Column(Integer, default=0)
    position_y = Column(Integer, default=0)
    width = Column(Integer, default=4)
    height = Column(Integer, default=3)
    created_at = Column(DateTime, default=datetime.utcnow)

    dashboard = relationship("DashboardModel", back_populates="widgets")


# ── ENGINE 2: Prediction Engine ───────────────────────────────────────────────

class PredictionModelRegistryModel(Base):
    """
    ML model registry entry.
    Finance owns accounting; Prediction Engine consumes read-only domain data
    to train and serve prediction models without altering source domains.
    """
    __tablename__ = "analytics_prediction_models"

    id = Column(String, primary_key=True, default=_uuid)
    model_code = Column(String(40), unique=True, nullable=False)
    name = Column(String(120), nullable=False)
    prediction_domain = Column(SAEnum(PredictionDomain), nullable=False)
    algorithm = Column(String(60), nullable=True)      # RANDOM_FOREST / LSTM / LINEAR
    version = Column(String(10), nullable=False, default="1.0")
    accuracy = Column(Float, nullable=True)            # 0.0 – 1.0
    precision = Column(Float, nullable=True)
    recall = Column(Float, nullable=True)
    f1_score = Column(Float, nullable=True)
    feature_list = Column(Text, nullable=True)          # JSON list
    training_data_from = Column(Date, nullable=True)
    training_data_to = Column(Date, nullable=True)
    trained_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    model_artifact_path = Column(String(200), nullable=True)  # S3/GCS path
    created_at = Column(DateTime, default=datetime.utcnow)

    predictions = relationship("PredictionResultModel", back_populates="model")


class PredictionJobModel(Base):
    """Prediction job request — async execution."""
    __tablename__ = "analytics_prediction_jobs"

    id = Column(String, primary_key=True, default=_uuid)
    job_number = Column(String(40), unique=True, nullable=False)
    model_id = Column(String, ForeignKey("analytics_prediction_models.id"), nullable=False)
    prediction_domain = Column(SAEnum(PredictionDomain), nullable=False)
    input_payload = Column(Text, nullable=True)         # JSON input features
    status = Column(SAEnum(PredictionStatus), default=PredictionStatus.QUEUED)
    requested_by = Column(String, nullable=True)
    requested_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)

    results = relationship("PredictionResultModel", back_populates="job")


class PredictionResultModel(Base):
    """
    Immutable prediction result.
    Each prediction carries a confidence score and an explanation
    (feature importances, SHAP values summary) for auditability.
    """
    __tablename__ = "analytics_prediction_results"

    id = Column(String, primary_key=True, default=_uuid)
    job_id = Column(String, ForeignKey("analytics_prediction_jobs.id"), nullable=False)
    model_id = Column(String, ForeignKey("analytics_prediction_models.id"), nullable=False)
    entity_id = Column(String, nullable=True)           # student_id / item_id etc.
    entity_type = Column(String(40), nullable=True)
    predicted_value = Column(Float, nullable=True)
    predicted_label = Column(String(80), nullable=True) # "HIGH_RISK" / "LOW_RISK" etc.
    confidence_score = Column(Float, nullable=True)     # 0.0 – 1.0
    explanation = Column(Text, nullable=True)            # JSON feature importances
    prediction_date = Column(Date, nullable=False)
    is_verified = Column(Boolean, default=False)        # Manual ground-truth verification
    actual_value = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    job = relationship("PredictionJobModel", back_populates="results")
    model = relationship("PredictionModelRegistryModel", back_populates="predictions")


# ── ENGINE 3: Automation Engine ───────────────────────────────────────────────

class AutomationRuleModel(Base):
    """
    IF–THEN automation rule.
    Trigger: SCHEDULE / EVENT / THRESHOLD / MANUAL
    Action:  SEND_NOTIFICATION / CREATE_TASK / ESCALATE / GENERATE_REPORT / CALL_WEBHOOK
    Rules are purely declarative — execution is logged in AutomationExecutionModel.
    """
    __tablename__ = "analytics_automation_rules"

    id = Column(String, primary_key=True, default=_uuid)
    rule_code = Column(String(40), unique=True, nullable=False)
    name = Column(String(120), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(SAEnum(AutomationStatus), default=AutomationStatus.DRAFT)
    trigger_type = Column(SAEnum(AutomationTriggerType), nullable=False)
    trigger_config = Column(Text, nullable=True)        # JSON: cron / event_type / kpi_id+threshold
    condition = Column(Text, nullable=True)              # Optional extra condition expression
    action_type = Column(SAEnum(AutomationActionType), nullable=False)
    action_config = Column(Text, nullable=True)          # JSON: recipients, template, webhook_url
    priority = Column(Integer, default=5)               # 1=highest, 10=lowest
    max_executions_per_day = Column(Integer, nullable=True)
    cooldown_minutes = Column(Integer, default=0)
    source_domain = Column(String(40), nullable=True)    # domain that triggered this rule
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    executions = relationship("AutomationExecutionModel", back_populates="rule")


class AutomationExecutionModel(Base):
    """
    Immutable execution log for each automation rule firing.
    Records trigger context, action taken, and outcome.
    """
    __tablename__ = "analytics_automation_executions"

    id = Column(String, primary_key=True, default=_uuid)
    rule_id = Column(String, ForeignKey("analytics_automation_rules.id"), nullable=False)
    status = Column(SAEnum(AutomationExecutionStatus), default=AutomationExecutionStatus.TRIGGERED)
    trigger_context = Column(Text, nullable=True)        # JSON: what triggered this execution
    action_payload = Column(Text, nullable=True)         # JSON: what action was dispatched
    result = Column(Text, nullable=True)                 # JSON: action result / HTTP response
    error_message = Column(Text, nullable=True)
    triggered_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    duration_ms = Column(Integer, nullable=True)

    rule = relationship("AutomationRuleModel", back_populates="executions")


# ── ENGINE 4: Recommendation Engine ──────────────────────────────────────────

class RecommendationModel(Base):
    """
    AI-generated recommendation for a specific domain.
    Recommendations are additive — they do not modify source domains directly.
    Human review → ACCEPTED / REJECTED closes the feedback loop.
    """
    __tablename__ = "analytics_recommendations"

    id = Column(String, primary_key=True, default=_uuid)
    recommendation_code = Column(String(40), unique=True, nullable=False)
    domain = Column(SAEnum(RecommendationDomain), nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    rationale = Column(Text, nullable=True)              # Why this is recommended
    impact_estimate = Column(Text, nullable=True)        # JSON: expected impact metrics
    confidence = Column(Float, nullable=True)            # 0.0 – 1.0
    status = Column(SAEnum(RecommendationStatus), default=RecommendationStatus.PENDING)
    target_entity_id = Column(String, nullable=True)     # student_id / staff_id / store_id
    target_entity_type = Column(String(40), nullable=True)
    source_model_id = Column(String, ForeignKey("analytics_prediction_models.id"), nullable=True)
    valid_until = Column(Date, nullable=True)
    reviewed_by = Column(String, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    review_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    feedback = relationship("RecommendationFeedbackModel", back_populates="recommendation")


class RecommendationFeedbackModel(Base):
    """Structured feedback on a recommendation — closes the learning loop."""
    __tablename__ = "analytics_recommendation_feedback"

    id = Column(String, primary_key=True, default=_uuid)
    recommendation_id = Column(String, ForeignKey("analytics_recommendations.id"), nullable=False)
    feedback_by = Column(String, nullable=False)
    was_helpful = Column(Boolean, nullable=True)
    outcome = Column(Text, nullable=True)                # What actually happened after action
    outcome_value = Column(Float, nullable=True)         # Quantified outcome
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    recommendation = relationship("RecommendationModel", back_populates="feedback")


# ── ENGINE 5: AI Assistant Gateway ───────────────────────────────────────────

class AIQueryModel(Base):
    """
    Natural-language query submitted to the AI Assistant.
    The gateway routes queries to the appropriate domain service or LLM,
    attaches source citations, and returns structured answers.
    """
    __tablename__ = "analytics_ai_queries"

    id = Column(String, primary_key=True, default=_uuid)
    query_number = Column(String(30), unique=True, nullable=False)
    user_id = Column(String, nullable=False)
    user_role = Column(String(40), nullable=True)
    query_text = Column(Text, nullable=False)
    intent = Column(String(60), nullable=True)           # REPORT / DRILL_DOWN / EXPLAIN / COMPARE
    detected_domain = Column(String(40), nullable=True)  # ATTENDANCE / FINANCE / INVENTORY etc.
    status = Column(SAEnum(AIQueryStatus), default=AIQueryStatus.PENDING)
    answer_text = Column(Text, nullable=True)
    answer_data = Column(Text, nullable=True)            # JSON: structured data payload
    sources = Column(Text, nullable=True)                # JSON: list of domain citations
    model_used = Column(String(60), nullable=True)       # LLM model name
    prompt_tokens = Column(Integer, nullable=True)
    completion_tokens = Column(Integer, nullable=True)
    latency_ms = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    feedback_score = Column(Integer, nullable=True)      # 1-5 user rating
    created_at = Column(DateTime, default=datetime.utcnow)
    answered_at = Column(DateTime, nullable=True)


# ── ENGINE 6: Notification Orchestrator ──────────────────────────────────────

class NotificationWorkflowModel(Base):
    """
    Multi-step event-driven notification workflow.
    Each workflow responds to a domain event and orchestrates
    a sequence of notification steps (email, SMS, in-app, escalation).
    """
    __tablename__ = "analytics_notification_workflows"

    id = Column(String, primary_key=True, default=_uuid)
    workflow_code = Column(String(40), unique=True, nullable=False)
    name = Column(String(120), nullable=False)
    description = Column(Text, nullable=True)
    trigger_event = Column(String(80), nullable=False)   # e.g. "ATTENDANCE_BELOW_75"
    source_domain = Column(String(40), nullable=True)
    status = Column(SAEnum(NotificationWorkflowStatus), default=NotificationWorkflowStatus.DRAFT)
    max_retries = Column(Integer, default=3)
    cooldown_hours = Column(Integer, default=24)         # Prevent duplicate triggers
    is_active = Column(Boolean, default=True)
    created_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    steps = relationship("NotificationWorkflowStepModel", back_populates="workflow")
    executions = relationship("WorkflowExecutionModel", back_populates="workflow")


class NotificationWorkflowStepModel(Base):
    """Individual step in a notification workflow (send → wait → escalate → etc.)."""
    __tablename__ = "analytics_notification_workflow_steps"

    id = Column(String, primary_key=True, default=_uuid)
    workflow_id = Column(String, ForeignKey("analytics_notification_workflows.id"), nullable=False)
    step_number = Column(Integer, nullable=False)        # Execution order
    step_name = Column(String(80), nullable=False)
    action_type = Column(SAEnum(AutomationActionType), nullable=False)
    action_config = Column(Text, nullable=True)          # JSON: channel, template, recipient logic
    delay_minutes = Column(Integer, default=0)           # Wait before this step
    condition = Column(Text, nullable=True)              # Only execute if condition is true
    is_escalation = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    workflow = relationship("NotificationWorkflowModel", back_populates="steps")


class WorkflowExecutionModel(Base):
    """
    Execution instance of a notification workflow.
    Tracks which steps completed, which failed, and overall status.
    """
    __tablename__ = "analytics_workflow_executions"

    id = Column(String, primary_key=True, default=_uuid)
    workflow_id = Column(String, ForeignKey("analytics_notification_workflows.id"), nullable=False)
    trigger_event = Column(String(80), nullable=True)
    trigger_payload = Column(Text, nullable=True)        # JSON: triggering event data
    entity_id = Column(String, nullable=True)            # student_id / staff_id etc.
    entity_type = Column(String(40), nullable=True)
    status = Column(SAEnum(WorkflowExecutionStatus), default=WorkflowExecutionStatus.TRIGGERED)
    current_step = Column(Integer, default=1)
    total_steps = Column(Integer, default=0)
    steps_completed = Column(Integer, default=0)
    steps_failed = Column(Integer, default=0)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)

    workflow = relationship("NotificationWorkflowModel", back_populates="executions")
