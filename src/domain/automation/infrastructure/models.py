"""
Phase 3.3 — Milestone 15: AI, Automation & Workflow Engine
Infrastructure Domain Models

Table Disambiguation & RLS:
  - All models inherit from BaseEntity (id, tenant_id, created_at, updated_at, is_deleted, version, etc.)
  - All tables mapped to isolated `automation_*_v2` database schemas to prevent declarative base collisions
  - Class names explicitly prefixed with Automation* to avoid mapper collisions with legacy domain models.
"""

import enum
from datetime import datetime, UTC
from typing import Optional, Dict, Any, List
from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Text, JSON, Enum as SQLEnum, ForeignKey
)

from src.shared.repository import BaseEntity


# ── ENUMS ──────────────────────────────────────────────────────────────────────

class WorkflowStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"


class InstanceStatus(str, enum.Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    SUSPENDED = "SUSPENDED"
    SIMULATION = "SIMULATION"


class BPMNNodeType(str, enum.Enum):
    START_EVENT = "START_EVENT"
    END_EVENT = "END_EVENT"
    SERVICE_TASK = "SERVICE_TASK"
    USER_TASK = "USER_TASK"
    GATEWAY = "GATEWAY"
    PARALLEL_GATEWAY = "PARALLEL_GATEWAY"
    TIMER = "TIMER"
    MESSAGE_EVENT = "MESSAGE_EVENT"


class ApprovalStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    DELEGATED = "DELEGATED"
    ESCALATED = "ESCALATED"
    EXPIRED = "EXPIRED"


class TaskPriority(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class LLMProviderType(str, enum.Enum):
    OPENAI = "OPENAI"
    AZURE_OPENAI = "AZURE_OPENAI"
    ANTHROPIC = "ANTHROPIC"
    GEMINI = "GEMINI"
    OLLAMA = "OLLAMA"
    LOCAL = "LOCAL"


class OCRProviderType(str, enum.Enum):
    GOOGLE_VISION = "GOOGLE_VISION"
    AZURE_OCR = "AZURE_OCR"
    AWS_TEXTRACT = "AWS_TEXTRACT"
    TESSERACT = "TESSERACT"


class NotificationChannel(str, enum.Enum):
    EMAIL = "EMAIL"
    SMS = "SMS"
    PUSH = "PUSH"
    WHATSAPP = "WHATSAPP"
    IN_APP = "IN_APP"


class RetryPolicyType(str, enum.Enum):
    IMMEDIATE = "IMMEDIATE"
    EXPONENTIAL_BACKOFF = "EXPONENTIAL_BACKOFF"
    FIXED_DELAY = "FIXED_DELAY"
    MANUAL = "MANUAL"


# ── WORKFLOW & STEP DEFINITIONS ───────────────────────────────────────────────

class AutomationWorkflowDefinitionDB(BaseEntity):
    __tablename__ = "automation_workflow_definitions_v2"

    workflow_key = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(String(100), default="GENERAL")
    status = Column(SQLEnum(WorkflowStatus), default=WorkflowStatus.DRAFT)
    active_version = Column(Integer, default=1)
    designer_json = Column(JSON, nullable=True)


class AutomationWorkflowDefVersionDB(BaseEntity):
    __tablename__ = "automation_workflow_def_versions_v2"

    workflow_id = Column(String(36), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    designer_json = Column(JSON, nullable=False)
    bpmn_xml = Column(Text, nullable=True)
    changelog = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)


class AutomationWorkflowStepDB(BaseEntity):
    __tablename__ = "automation_workflow_steps_v2"

    workflow_id = Column(String(36), nullable=False, index=True)
    step_key = Column(String(100), nullable=False)
    name = Column(String(255), nullable=False)
    bpmn_node_type = Column(SQLEnum(BPMNNodeType), default=BPMNNodeType.SERVICE_TASK)
    step_order = Column(Integer, default=1)
    condition_expression = Column(Text, nullable=True)
    action_config = Column(JSON, nullable=True)
    sla_minutes = Column(Integer, default=60)
    retry_policy = Column(SQLEnum(RetryPolicyType), default=RetryPolicyType.FIXED_DELAY)
    max_retries = Column(Integer, default=3)


class AutomationWorkflowInstanceDB(BaseEntity):
    __tablename__ = "automation_workflow_instances_v2"

    workflow_id = Column(String(36), nullable=False, index=True)
    workflow_version = Column(Integer, default=1)
    entity_type = Column(String(100), nullable=True)
    entity_id = Column(String(36), nullable=True)
    status = Column(SQLEnum(InstanceStatus), default=InstanceStatus.PENDING)
    current_step_key = Column(String(100), nullable=True)
    is_simulation = Column(Boolean, default=False)
    context_data = Column(JSON, nullable=True)
    started_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None))
    completed_at = Column(DateTime, nullable=True)


class AutomationWorkflowExecutionDB(BaseEntity):
    __tablename__ = "automation_workflow_executions_v2"

    instance_id = Column(String(36), nullable=False, index=True)
    step_key = Column(String(100), nullable=False)
    status = Column(SQLEnum(InstanceStatus), default=InstanceStatus.COMPLETED)
    input_payload = Column(JSON, nullable=True)
    output_payload = Column(JSON, nullable=True)
    execution_time_ms = Column(Float, default=0.0)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)


# ── HUMAN TASK INBOX & APPROVALS ─────────────────────────────────────────────

class AutomationWorkflowApprovalDB(BaseEntity):
    __tablename__ = "automation_workflow_approvals_v2"

    instance_id = Column(String(36), nullable=False, index=True)
    step_key = Column(String(100), nullable=False)
    approver_id = Column(String(36), nullable=False, index=True)
    approver_role = Column(String(100), nullable=True)
    status = Column(SQLEnum(ApprovalStatus), default=ApprovalStatus.PENDING)
    decision = Column(String(50), nullable=True)
    comments = Column(Text, nullable=True)
    delegated_to = Column(String(36), nullable=True)
    responded_at = Column(DateTime, nullable=True)


class PendingTaskDB(BaseEntity):
    __tablename__ = "automation_pending_tasks_v2"

    instance_id = Column(String(36), nullable=False, index=True)
    task_name = Column(String(255), nullable=False)
    assigned_user_id = Column(String(36), nullable=True, index=True)
    assigned_role = Column(String(100), nullable=True, index=True)
    priority = Column(SQLEnum(TaskPriority), default=TaskPriority.MEDIUM)
    status = Column(SQLEnum(ApprovalStatus), default=ApprovalStatus.PENDING)
    due_date = Column(DateTime, nullable=True)
    is_escalated = Column(Boolean, default=False)
    is_delegated = Column(Boolean, default=False)


class TaskAssignmentDB(BaseEntity):
    __tablename__ = "automation_task_assignments_v2"

    task_id = Column(String(36), nullable=False, index=True)
    assignee_id = Column(String(36), nullable=False)
    assigned_by = Column(String(36), nullable=False)
    assignment_type = Column(String(50), default="DIRECT")


# ── AUTOMATION RULES, TRIGGERS & ACTIONS ─────────────────────────────────────

class AutomationRuleDB(BaseEntity):
    __tablename__ = "automation_rules_v2"

    rule_key = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    event_topic = Column(String(100), nullable=False, index=True)
    condition_expression = Column(Text, nullable=True)
    action_type = Column(String(100), nullable=False)
    action_config = Column(JSON, nullable=True)
    priority = Column(Integer, default=1)
    is_active = Column(Boolean, default=True)


class AutomationTriggerDB(BaseEntity):
    __tablename__ = "automation_triggers_v2"

    rule_id = Column(String(36), nullable=False, index=True)
    trigger_type = Column(String(100), nullable=False)
    payload_pattern = Column(JSON, nullable=True)


class AutomationActionDB(BaseEntity):
    __tablename__ = "automation_actions_v2"

    rule_id = Column(String(36), nullable=False, index=True)
    action_name = Column(String(100), nullable=False)
    parameters = Column(JSON, nullable=True)
    delay_seconds = Column(Integer, default=0)


class AutomationScheduleDB(BaseEntity):
    __tablename__ = "automation_schedules_v2"

    rule_id = Column(String(36), nullable=False, index=True)
    cron_expression = Column(String(100), nullable=False)
    last_run_at = Column(DateTime, nullable=True)
    next_run_at = Column(DateTime, nullable=True)


# ── AI ASSISTANTS, CONVERSATIONS & PROMPTS ───────────────────────────────────

class AIAssistantDB(BaseEntity):
    __tablename__ = "automation_ai_assistants_v2"

    name = Column(String(100), nullable=False)
    persona_type = Column(String(100), nullable=False)
    provider = Column(SQLEnum(LLMProviderType), default=LLMProviderType.OPENAI)
    model_name = Column(String(100), default="gpt-4o")
    system_prompt = Column(Text, nullable=False)
    temperature = Column(Float, default=0.7)


class AIConversationDB(BaseEntity):
    __tablename__ = "automation_ai_conversations_v2"

    assistant_id = Column(String(36), nullable=False, index=True)
    user_id = Column(String(36), nullable=False, index=True)
    title = Column(String(255), default="New Chat")


class AIConversationMessageDB(BaseEntity):
    __tablename__ = "automation_ai_messages_v2"

    conversation_id = Column(String(36), nullable=False, index=True)
    sender_role = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    tokens_used = Column(Integer, default=0)


class AIInsightDB(BaseEntity):
    __tablename__ = "automation_ai_insights_v2"

    domain = Column(String(100), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    insight_text = Column(Text, nullable=False)
    confidence_score = Column(Float, default=0.95)


class AIRecommendationDB(BaseEntity):
    __tablename__ = "automation_ai_recommendations_v2"

    domain = Column(String(100), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    recommended_action = Column(Text, nullable=False)
    impact_level = Column(String(50), default="HIGH")


class AIReportDB(BaseEntity):
    __tablename__ = "automation_ai_reports_v2"

    report_type = Column(String(100), nullable=False)
    summary_text = Column(Text, nullable=False)
    metadata_json = Column(JSON, nullable=True)


class PromptTemplateDB(BaseEntity):
    __tablename__ = "automation_prompt_templates_v2"

    template_key = Column(String(100), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    active_version = Column(Integer, default=1)


class PromptVersionDB(BaseEntity):
    __tablename__ = "automation_prompt_versions_v2"

    template_id = Column(String(36), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    prompt_text = Column(Text, nullable=False)
    variables = Column(JSON, nullable=True)


# ── OCR & DOCUMENT PROCESSING ─────────────────────────────────────────────────

class OCRDocumentDB(BaseEntity):
    __tablename__ = "automation_ocr_documents_v2"

    document_name = Column(String(255), nullable=False)
    provider = Column(SQLEnum(OCRProviderType), default=OCRProviderType.GOOGLE_VISION)
    file_path = Column(String(500), nullable=False)
    status = Column(String(50), default="PROCESSED")


class OCRResultDB(BaseEntity):
    __tablename__ = "automation_ocr_results_v2"

    document_id = Column(String(36), nullable=False, index=True)
    extracted_text = Column(Text, nullable=True)
    structured_json = Column(JSON, nullable=True)
    confidence = Column(Float, default=0.98)


# ── NOTIFICATIONS, AUDIT & SYSTEM RECOVERY ───────────────────────────────────

class AutomationWorkflowNotificationDB(BaseEntity):
    __tablename__ = "automation_workflow_notifications_v2"

    channel = Column(SQLEnum(NotificationChannel), default=NotificationChannel.IN_APP)
    recipient_id = Column(String(36), nullable=False, index=True)
    subject = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    is_sent = Column(Boolean, default=True)


class AutomationWorkflowAuditDB(BaseEntity):
    __tablename__ = "automation_workflow_audits_v2"

    action = Column(String(100), nullable=False, index=True)
    entity_name = Column(String(100), nullable=False)
    entity_id = Column(String(36), nullable=False)
    performed_by = Column(String(36), nullable=False)
    details = Column(JSON, nullable=True)


class AutomationWorkflowTemplateDB(BaseEntity):
    __tablename__ = "automation_workflow_templates_v2"

    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False)
    designer_json = Column(JSON, nullable=False)


class EventSubscriptionDB(BaseEntity):
    __tablename__ = "automation_event_subscriptions_v2"

    event_topic = Column(String(100), nullable=False, index=True)
    handler_service = Column(String(100), nullable=False)


class EventExecutionDB(BaseEntity):
    __tablename__ = "automation_event_executions_v2"

    event_id = Column(String(36), nullable=False, index=True)
    event_topic = Column(String(100), nullable=False)
    status = Column(String(50), default="COMPLETED")


class AutomationWorkflowSettingsDB(BaseEntity):
    __tablename__ = "automation_settings_v2"

    auto_approval_enabled = Column(Boolean, default=True)
    default_sla_minutes = Column(Integer, default=120)
    ai_enabled = Column(Boolean, default=True)


class AutomationWorkflowSLAConstraintDB(BaseEntity):
    __tablename__ = "automation_sla_constraints_v2"

    step_key = Column(String(100), nullable=False)
    max_duration_minutes = Column(Integer, default=60)


class AutomationWorkflowRollbackLogDB(BaseEntity):
    __tablename__ = "automation_rollback_logs_v2"

    instance_id = Column(String(36), nullable=False, index=True)
    rollback_reason = Column(Text, nullable=False)


class ApprovalRuleDB(BaseEntity):
    __tablename__ = "automation_approval_rules_v2"

    domain = Column(String(100), nullable=False)
    min_amount = Column(Float, default=0.0)
    required_role = Column(String(100), nullable=False)


class ApprovalDelegateDB(BaseEntity):
    __tablename__ = "automation_approval_delegates_v2"

    delegator_id = Column(String(36), nullable=False, index=True)
    delegate_id = Column(String(36), nullable=False)
    valid_until = Column(DateTime, nullable=False)


class AIProviderConfigDB(BaseEntity):
    __tablename__ = "automation_ai_provider_configs_v2"

    provider_name = Column(SQLEnum(LLMProviderType), nullable=False)
    api_key_masked = Column(String(100), default="sk-****")
    is_active = Column(Boolean, default=True)


class OCRProviderConfigDB(BaseEntity):
    __tablename__ = "automation_ocr_provider_configs_v2"

    provider_name = Column(SQLEnum(OCRProviderType), nullable=False)
    is_active = Column(Boolean, default=True)


class DeadLetterAutomationDB(BaseEntity):
    __tablename__ = "automation_dead_letters_v2"

    instance_id = Column(String(36), nullable=True, index=True)
    rule_id = Column(String(36), nullable=True)
    error_details = Column(Text, nullable=False)
    status = Column(String(50), default="PENDING_RETRY")


class EventReplayLogDB(BaseEntity):
    __tablename__ = "automation_event_replays_v2"

    event_id = Column(String(36), nullable=False, index=True)
    replayed_by = Column(String(36), nullable=False)
    idempotency_key = Column(String(100), nullable=False, unique=True)


class AutomationAnalyticsSummaryDB(BaseEntity):
    __tablename__ = "automation_analytics_summaries_v2"

    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Float, default=0.0)


class AutomationWorkflowDashboardSummaryDB(BaseEntity):
    __tablename__ = "automation_dashboard_summaries_v2"

    total_workflows = Column(Integer, default=0)
    total_executions = Column(Integer, default=0)
    total_pending_approvals = Column(Integer, default=0)
