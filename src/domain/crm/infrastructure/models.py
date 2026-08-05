"""
Phase 3.3 — Milestone 13: CRM, Admissions Pipeline & Enquiry Management Engine
SQLAlchemy Domain Models (all inheriting BaseEntity for Multi-Tenant RLS, OCC, Soft Delete, Audit)
"""

import uuid
from datetime import datetime, date, time, UTC
from enum import Enum as PyEnum
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    Date, DateTime, Time as SQLTime, Enum as SQLEnum, ForeignKey, JSON, Text, Numeric
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base, BaseEntity


# ── M13 ENUMS ─────────────────────────────────────────────────────────────────

class LeadStatus(str, PyEnum):
    NEW = "NEW"
    CONTACTED = "CONTACTED"
    FOLLOW_UP = "FOLLOW_UP"
    VISIT_SCHEDULED = "VISIT_SCHEDULED"
    VISITED = "VISITED"
    APPLICATION_STARTED = "APPLICATION_STARTED"
    APPLICATION_SUBMITTED = "APPLICATION_SUBMITTED"
    APPLICATION_VERIFIED = "APPLICATION_VERIFIED"
    APPLICATION_APPROVED = "APPLICATION_APPROVED"
    APPLICATION_REJECTED = "APPLICATION_REJECTED"
    ADMISSION_CONFIRMED = "ADMISSION_CONFIRMED"
    LOST = "LOST"
    DUPLICATE = "DUPLICATE"
    MERGED = "MERGED"


class LeadChannel(str, PyEnum):
    WEBSITE = "WEBSITE"
    WALK_IN = "WALK_IN"
    PHONE = "PHONE"
    WHATSAPP = "WHATSAPP"
    FACEBOOK = "FACEBOOK"
    GOOGLE_ADS = "GOOGLE_ADS"
    REFERRAL = "REFERRAL"
    ALUMNI = "ALUMNI"
    CAMPAIGN = "CAMPAIGN"


class CRMApplicationStatus(str, PyEnum):
    SUBMITTED = "SUBMITTED"
    DOCUMENT_VERIFIED = "DOCUMENT_VERIFIED"
    INTERVIEW_SCHEDULED = "INTERVIEW_SCHEDULED"
    INTERVIEW_COMPLETED = "INTERVIEW_COMPLETED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    OFFER_GENERATED = "OFFER_GENERATED"
    OFFER_ACCEPTED = "OFFER_ACCEPTED"
    CONFIRMED = "CONFIRMED"


class FollowupType(str, PyEnum):
    PHONE = "PHONE"
    SMS = "SMS"
    WHATSAPP = "WHATSAPP"
    EMAIL = "EMAIL"
    MEETING = "MEETING"
    VISIT = "VISIT"


class FollowupStatus(str, PyEnum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    OVERDUE = "OVERDUE"
    CANCELLED = "CANCELLED"


class DocumentStatus(str, PyEnum):
    PENDING = "PENDING"
    VERIFIED = "VERIFIED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class OfferStatus(str, PyEnum):
    OFFERED = "OFFERED"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class QuotaCategory(str, PyEnum):
    GENERAL = "GENERAL"
    MANAGEMENT = "MANAGEMENT"
    GOVERNMENT = "GOVERNMENT"
    MINORITY = "MINORITY"
    SPORTS = "SPORTS"
    DISABLED = "DISABLED"


# ── LEGACY CRM MODELS (Preserved for 100% Backward Compatibility) ───────────

class LeadDB(Base):
    """Legacy Lead ORM model."""
    __tablename__ = "crm_leads"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    email = Column(String, nullable=False, index=True)
    source = Column(String, nullable=False, default="organic")
    status = Column(String, nullable=False, default="new")
    score = Column(Integer, nullable=False, default=0)
    parent_org = Column(String, nullable=True)

    opportunities = relationship("OpportunityDB", back_populates="lead", cascade="all, delete-orphan")


LeadModel = LeadDB


class LeadSourceDB(Base):
    __tablename__ = "crm_lead_sources"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False, unique=True)


class LeadTagDB(Base):
    __tablename__ = "crm_lead_tags"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False, unique=True)


class OpportunityDB(Base):
    __tablename__ = "crm_opportunities"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    lead_id = Column(String, ForeignKey("crm_leads.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    stage = Column(String, nullable=False, default="QUALIFICATION")
    expected_revenue = Column(Numeric(10, 2), nullable=False, default=0.00)
    probability = Column(Integer, nullable=False, default=10)
    forecast_category = Column(String, nullable=False, default="PIPELINE")

    lead = relationship("LeadDB", back_populates="opportunities")
    quotations = relationship("QuotationDB", back_populates="opportunity", cascade="all, delete-orphan")
    proposals = relationship("ProposalDB", back_populates="opportunity", cascade="all, delete-orphan")
    negotiations = relationship("NegotiationDB", back_populates="opportunity", cascade="all, delete-orphan")


class QuotationDB(Base):
    __tablename__ = "crm_quotations"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    opportunity_id = Column(String, ForeignKey("crm_opportunities.id", ondelete="CASCADE"), nullable=False, index=True)
    quote_number = Column(String, nullable=False, index=True)
    total_amount = Column(Numeric(10, 2), nullable=False, default=0.00)
    status = Column(String, nullable=False, default="DRAFT")

    opportunity = relationship("OpportunityDB", back_populates="quotations")


class ProposalDB(Base):
    __tablename__ = "crm_proposals"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    opportunity_id = Column(String, ForeignKey("crm_opportunities.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    content = Column(String, nullable=True)
    status = Column(String, nullable=False, default="DRAFT")

    opportunity = relationship("OpportunityDB", back_populates="proposals")


class NegotiationDB(Base):
    __tablename__ = "crm_negotiations"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    opportunity_id = Column(String, ForeignKey("crm_opportunities.id", ondelete="CASCADE"), nullable=False, index=True)
    terms = Column(String, nullable=True)
    status = Column(String, nullable=False, default="PENDING")

    opportunity = relationship("OpportunityDB", back_populates="negotiations")


class WorkflowDefinitionDB(Base):
    __tablename__ = "crm_workflow_definitions"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    code = Column(String, nullable=False, unique=True, index=True)
    description = Column(String, nullable=True)


class WorkflowStateDB(Base):
    __tablename__ = "crm_workflow_states"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    workflow_definition_id = Column(String, ForeignKey("crm_workflow_definitions.id", ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    is_initial = Column(Boolean, nullable=False, default=False)
    is_final = Column(Boolean, nullable=False, default=False)


class WorkflowTransitionDB(Base):
    __tablename__ = "crm_workflow_transitions"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    workflow_definition_id = Column(String, ForeignKey("crm_workflow_definitions.id", ondelete="CASCADE"), nullable=False, index=True)
    from_state_id = Column(String, ForeignKey("crm_workflow_states.id", ondelete="CASCADE"), nullable=False, index=True)
    to_state_id = Column(String, ForeignKey("crm_workflow_states.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)


class ActivityTimelineDB(Base):
    __tablename__ = "crm_activity_timelines"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    entity_type = Column(String, nullable=False, index=True)
    entity_id = Column(String, nullable=False, index=True)
    event_type = Column(String, nullable=False)
    performed_by = Column(String, nullable=False)
    performed_at = Column(DateTime, nullable=False)
    notes = Column(String, nullable=True)
    metadata_json = Column(JSON, nullable=True)


class AttachmentDB(Base):
    __tablename__ = "crm_attachments"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    entity_type = Column(String, nullable=False, index=True)
    entity_id = Column(String, nullable=False, index=True)
    storage_key = Column(String, nullable=False)
    file_name = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    uploaded_by = Column(String, nullable=False)


class SupportTicketDB(Base):
    __tablename__ = "crm_support_tickets"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    category = Column(String, nullable=False)
    priority = Column(String, nullable=False, default="LOW")
    status = Column(String, nullable=False, default="NEW")
    assigned_agent_id = Column(String, nullable=True, index=True)


class TicketCommentDB(Base):
    __tablename__ = "crm_ticket_comments"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    ticket_id = Column(String, ForeignKey("crm_support_tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id = Column(String, nullable=False)
    body = Column(String, nullable=False)
    is_internal = Column(Boolean, nullable=False, default=False)


class SLAConfigurationDB(Base):
    __tablename__ = "crm_sla_configurations"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    priority = Column(String, nullable=False, index=True)
    category = Column(String, nullable=False, index=True)
    response_time_hours = Column(Integer, nullable=False, default=24)
    resolution_time_hours = Column(Integer, nullable=False, default=72)


class TicketEscalationDB(Base):
    __tablename__ = "crm_ticket_escalations"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    ticket_id = Column(String, ForeignKey("crm_support_tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    escalation_level = Column(Integer, nullable=False, default=1)
    triggered_at = Column(DateTime, nullable=False)
    status = Column(String, nullable=False, default="PENDING")
    reason = Column(String, nullable=True)


class KnowledgeCategoryDB(Base):
    __tablename__ = "crm_knowledge_categories"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    code = Column(String, nullable=False, unique=True, index=True)


class KnowledgeArticleDB(Base):
    __tablename__ = "crm_knowledge_articles"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    category_id = Column(String, ForeignKey("crm_knowledge_categories.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    content = Column(String, nullable=False)
    status = Column(String, nullable=False, default="DRAFT")
    version = Column(Integer, nullable=False, default=1)


class KnowledgeRevisionDB(Base):
    __tablename__ = "crm_knowledge_revisions"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    article_id = Column(String, ForeignKey("crm_knowledge_articles.id", ondelete="CASCADE"), nullable=False, index=True)
    revision_number = Column(Integer, nullable=False)
    title = Column(String, nullable=False)
    content = Column(String, nullable=False)
    updated_by = Column(String, nullable=False)


class CustomerHealthDB(Base):
    __tablename__ = "crm_customer_health"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String, nullable=False, index=True)
    health_score = Column(Integer, nullable=False, default=100)
    status = Column(String, nullable=False, default="GREEN")


class FeatureUsageDB(Base):
    __tablename__ = "crm_feature_usage"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String, nullable=False, index=True)
    feature_key = Column(String, nullable=False, index=True)
    usage_count = Column(Integer, nullable=False, default=0)


class RenewalForecastDB(Base):
    __tablename__ = "crm_renewal_forecasts"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String, nullable=False, index=True)
    forecast_date = Column(DateTime, nullable=False)
    renewal_probability = Column(Integer, nullable=False, default=100)
    risk_score = Column(Integer, nullable=False, default=0)


class CustomerRiskDB(Base):
    __tablename__ = "crm_customer_risks"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String, nullable=False, index=True)
    risk_factor = Column(String, nullable=False)
    severity = Column(String, nullable=False, default="LOW")
    status = Column(String, nullable=False, default="ACTIVE")
    resolved_at = Column(DateTime, nullable=True)


class HealthRuleDB(Base):
    __tablename__ = "crm_health_rules"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    metric_name = Column(String, nullable=False, index=True)
    weight = Column(Integer, nullable=False, default=1)
    threshold_green = Column(Integer, nullable=False, default=80)
    threshold_yellow = Column(Integer, nullable=False, default=50)


class LicenseDB(Base):
    __tablename__ = "crm_licenses"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    customer_id = Column(String, nullable=False, index=True)
    seats_total = Column(Integer, nullable=False, default=10)
    seats_used = Column(Integer, nullable=False, default=0)
    storage_gb = Column(Integer, nullable=False, default=5)
    api_limit = Column(Integer, nullable=False, default=10000)
    status = Column(String, nullable=False, default="ACTIVE")
    expires_at = Column(DateTime, nullable=False)


class LicenseAssignmentDB(Base):
    __tablename__ = "crm_license_assignments"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    license_id = Column(String, ForeignKey("crm_licenses.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    assigned_at = Column(DateTime, nullable=False)


class CommunicationCampaignDB(Base):
    __tablename__ = "crm_campaigns"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    body = Column(String, nullable=False)
    channel = Column(String, nullable=False, default="EMAIL")
    status = Column(String, nullable=False, default="DRAFT")
    scheduled_at = Column(DateTime, nullable=True)


class CampaignRecipientDB(Base):
    __tablename__ = "crm_campaign_recipients"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    campaign_id = Column(String, ForeignKey("crm_campaigns.id", ondelete="CASCADE"), nullable=False, index=True)
    recipient_email = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False, default="PENDING")
    sent_at = Column(DateTime, nullable=True)


class CampaignTemplateDB(Base):
    __tablename__ = "crm_campaign_templates"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    subject = Column(String, nullable=True)
    body_template = Column(String, nullable=False)


class MaterializedMetricsDB(Base):
    __tablename__ = "crm_materialized_metrics"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    metric_key = Column(String, nullable=False, index=True)
    metric_value = Column(Numeric(12, 2), nullable=False, default=0.00)
    calculated_at = Column(DateTime, nullable=False)


class EnquiryModel(Base):
    __tablename__ = "crm_enquiries"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    lead_id = Column(String, nullable=False, index=True)
    message = Column(String, nullable=False)
    channel = Column(String, nullable=False, default="email")


class FollowUpModel(Base):
    __tablename__ = "crm_followups"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    lead_id = Column(String, nullable=False, index=True)
    notes = Column(String, nullable=False)
    scheduled_at = Column(String, nullable=False)


# ── M13 NEW ADMISSIONS CRM DOMAIN ENTITIES (Inheriting BaseEntity) ────────────

class CRMLeadDB(BaseEntity):
    """Enterprise lead master entity."""
    __tablename__ = "crm_leads_v2"

    lead_number = Column(String(100), nullable=False, unique=True, index=True)
    first_name = Column(String(150), nullable=False, index=True)
    last_name = Column(String(150), nullable=False, index=True)
    email = Column(String(150), nullable=False, index=True)
    mobile = Column(String(30), nullable=False, index=True)
    parent_mobile = Column(String(30), nullable=True, index=True)
    aadhaar_number = Column(String(50), nullable=True, index=True)
    birth_certificate_number = Column(String(50), nullable=True, index=True)
    previous_student_id = Column(String(50), nullable=True, index=True)
    channel = Column(SQLEnum(LeadChannel), default=LeadChannel.WEBSITE, nullable=False)
    campaign_id = Column(String, nullable=True, index=True)
    counsellor_id = Column(String, nullable=True, index=True)
    status = Column(SQLEnum(LeadStatus), default=LeadStatus.NEW, nullable=False)
    score = Column(Integer, default=10, nullable=False)
    is_duplicate = Column(Boolean, default=False, nullable=False)
    merged_into_lead_id = Column(String, nullable=True, index=True)
    notes = Column(Text, nullable=True)


class LeadActivityDB(BaseEntity):
    """Follow-up activity / communication task for leads."""
    __tablename__ = "crm_lead_activities_v2"

    lead_id = Column(String, ForeignKey("crm_leads_v2.id"), nullable=False, index=True)
    activity_type = Column(SQLEnum(FollowupType), default=FollowupType.PHONE, nullable=False)
    scheduled_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    completed_at = Column(DateTime, nullable=True)
    status = Column(SQLEnum(FollowupStatus), default=FollowupStatus.PENDING, nullable=False)
    notes = Column(Text, nullable=True)
    performed_by = Column(String, nullable=False)


class LeadOwnerDB(BaseEntity):
    """Lead assignment history log."""
    __tablename__ = "crm_lead_owners_v2"

    lead_id = Column(String, ForeignKey("crm_leads_v2.id"), nullable=False, index=True)
    counsellor_id = Column(String, nullable=False, index=True)
    assigned_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    assigned_by = Column(String, nullable=False)


class CounsellorDB(BaseEntity):
    """Counsellor performance tracking record."""
    __tablename__ = "crm_counsellors_v2"

    user_id = Column(String(100), nullable=False, unique=True, index=True)
    name = Column(String(150), nullable=False)
    email = Column(String(150), nullable=False)
    phone = Column(String(30), nullable=True)
    active_lead_count = Column(Integer, default=0, nullable=False)
    total_admissions = Column(Integer, default=0, nullable=False)
    total_revenue = Column(Numeric(14, 2), default=0.0, nullable=False)
    conversion_pct = Column(Float, default=0.0, nullable=False)


class CRMCampaignDB(BaseEntity):
    """Marketing campaign master record."""
    __tablename__ = "crm_campaigns_v2"

    campaign_name = Column(String(200), nullable=False, index=True)
    channel = Column(String(50), nullable=False)
    spend_amount = Column(Numeric(14, 2), default=0.0, nullable=False)
    leads_count = Column(Integer, default=0, nullable=False)
    admissions_count = Column(Integer, default=0, nullable=False)
    revenue_generated = Column(Numeric(14, 2), default=0.0, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)


class CRMAdmissionApplicationDB(BaseEntity):
    """CRM Admission Application record."""
    __tablename__ = "crm_applications_v2"

    application_number = Column(String(100), nullable=False, unique=True, index=True)
    lead_id = Column(String, ForeignKey("crm_leads_v2.id"), nullable=False, index=True)
    applicant_name = Column(String(200), nullable=False, index=True)
    email = Column(String(150), nullable=False, index=True)
    mobile = Column(String(30), nullable=False, index=True)
    parent_name = Column(String(200), nullable=False)
    parent_mobile = Column(String(30), nullable=False, index=True)
    dob = Column(Date, nullable=False)
    gender = Column(String(20), default="MALE", nullable=False)
    campus_id = Column(String, nullable=True, index=True)
    course_id = Column(String, nullable=True, index=True)
    class_id = Column(String, nullable=True, index=True)
    quota_category = Column(SQLEnum(QuotaCategory), default=QuotaCategory.GENERAL, nullable=False)
    status = Column(SQLEnum(CRMApplicationStatus), default=CRMApplicationStatus.SUBMITTED, nullable=False)
    verified_by = Column(String, nullable=True)
    verification_date = Column(DateTime, nullable=True)


class ApplicationDocumentDB(BaseEntity):
    """Uploaded application document."""
    __tablename__ = "crm_application_documents_v2"

    application_id = Column(String, ForeignKey("crm_applications_v2.id"), nullable=False, index=True)
    document_type = Column(String(50), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    storage_key = Column(String(255), nullable=False)
    version = Column(Integer, default=1, nullable=False)
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.PENDING, nullable=False)
    expiry_date = Column(Date, nullable=True)


class CRMInterviewDB(BaseEntity):
    """Admission interview evaluation."""
    __tablename__ = "crm_interviews_v2"

    application_id = Column(String, ForeignKey("crm_applications_v2.id"), nullable=False, index=True)
    interviewer_id = Column(String, nullable=False, index=True)
    interview_date = Column(DateTime, nullable=False)
    score = Column(Float, default=0.0, nullable=False)
    status = Column(String(50), default="SCHEDULED", nullable=False)
    remarks = Column(Text, nullable=True)
    recommendation = Column(String(50), default="RECOMMENDED", nullable=False)


class CRMAdmissionDecisionDB(BaseEntity):
    """Append-only admission decision record."""
    __tablename__ = "crm_decisions_v2"

    application_id = Column(String, ForeignKey("crm_applications_v2.id"), nullable=False, index=True)
    decision = Column(String(50), nullable=False)
    revision_number = Column(Integer, default=1, nullable=False)
    decided_by = Column(String, nullable=False)
    decision_date = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    remarks = Column(Text, nullable=True)
    is_final = Column(Boolean, default=True, nullable=False)


class CRMAdmissionOfferDB(BaseEntity):
    """Admission offer letter."""
    __tablename__ = "crm_offers_v2"

    offer_number = Column(String(100), nullable=False, unique=True, index=True)
    application_id = Column(String, ForeignKey("crm_applications_v2.id"), nullable=False, index=True)
    offered_class_id = Column(String, nullable=True)
    scholarship_discount = Column(Numeric(14, 2), default=0.0, nullable=False)
    fee_concession = Column(Numeric(14, 2), default=0.0, nullable=False)
    expiry_date = Column(Date, nullable=False)
    status = Column(SQLEnum(OfferStatus), default=OfferStatus.OFFERED, nullable=False)


class CRMAdmissionAcceptanceDB(BaseEntity):
    """Offer acceptance & fee deposit confirmation."""
    __tablename__ = "crm_acceptances_v2"

    offer_id = Column(String, ForeignKey("crm_offers_v2.id"), nullable=False, index=True)
    application_id = Column(String, ForeignKey("crm_applications_v2.id"), nullable=False, index=True)
    accepted_by = Column(String, nullable=False)
    acceptance_date = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    fee_paid_amount = Column(Numeric(14, 2), default=0.0, nullable=False)
    payment_reference = Column(String(100), nullable=True)


class ApplicationAuditDB(BaseEntity):
    """Audit log for application processing."""
    __tablename__ = "crm_application_audits_v2"

    application_id = Column(String, ForeignKey("crm_applications_v2.id"), nullable=False, index=True)
    event_type = Column(String(100), nullable=False, index=True)
    user_id = Column(String, nullable=False)
    details = Column(JSON, nullable=True)


class ApplicationChecklistDB(BaseEntity):
    """Application verification checklist item."""
    __tablename__ = "crm_application_checklists_v2"

    application_id = Column(String, ForeignKey("crm_applications_v2.id"), nullable=False, index=True)
    item_name = Column(String(150), nullable=False)
    is_completed = Column(Boolean, default=False, nullable=False)


class AdmissionSettingsDB(BaseEntity):
    """CRM admission module tenant settings."""
    __tablename__ = "crm_settings_v2"

    auto_application_number_prefix = Column(String(20), default="APP-2026-", nullable=False)
    next_application_sequence = Column(Integer, default=1001, nullable=False)
    auto_lead_scoring_enabled = Column(Boolean, default=True, nullable=False)


class EntranceExamDB(BaseEntity):
    """Entrance examination schedule."""
    __tablename__ = "crm_entrance_exams_v2"

    exam_name = Column(String(150), nullable=False, index=True)
    exam_date = Column(DateTime, nullable=False)
    total_marks = Column(Float, default=100.0, nullable=False)
    passing_marks = Column(Float, default=40.0, nullable=False)


class CRMMeritListDB(BaseEntity):
    """Merit list entry."""
    __tablename__ = "crm_merit_lists_v2"

    exam_id = Column(String, ForeignKey("crm_entrance_exams_v2.id"), nullable=False, index=True)
    application_id = Column(String, ForeignKey("crm_applications_v2.id"), nullable=False, index=True)
    rank = Column(Integer, nullable=False)
    score = Column(Float, nullable=False)
    status = Column(String(50), default="QUALIFIED", nullable=False)


class CRMWaitingListDB(BaseEntity):
    """Waiting list entry."""
    __tablename__ = "crm_waiting_lists_v2"

    application_id = Column(String, ForeignKey("crm_applications_v2.id"), nullable=False, index=True)
    waitlist_number = Column(Integer, nullable=False)
    status = Column(String(50), default="WAITING", nullable=False)


class CRMSeatMatrixDB(BaseEntity):
    """Campus / course seat matrix capacity & reservation rules."""
    __tablename__ = "crm_seat_matrices_v2"

    campus_id = Column(String(100), nullable=False, index=True)
    course_id = Column(String(100), nullable=False, index=True)
    class_id = Column(String(100), nullable=False, index=True)
    quota_category = Column(SQLEnum(QuotaCategory), default=QuotaCategory.GENERAL, nullable=False)
    total_seats = Column(Integer, default=60, nullable=False)
    reserved_seats = Column(Integer, default=10, nullable=False)
    allocated_seats = Column(Integer, default=0, nullable=False)


class CRMSeatAllocationDB(BaseEntity):
    """Seat allocation record."""
    __tablename__ = "crm_seat_allocations_v2"

    seat_matrix_id = Column(String, ForeignKey("crm_seat_matrices_v2.id"), nullable=False, index=True)
    application_id = Column(String, ForeignKey("crm_applications_v2.id"), nullable=False, index=True)
    allocated_date = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)


class CRMDuplicateMergeAuditDB(BaseEntity):
    """Audit log for lead merging."""
    __tablename__ = "crm_lead_merges_v2"

    primary_lead_id = Column(String, ForeignKey("crm_leads_v2.id"), nullable=False, index=True)
    merged_lead_id = Column(String, ForeignKey("crm_leads_v2.id"), nullable=False, index=True)
    merged_by = Column(String, nullable=False)
    merge_reason = Column(Text, nullable=False)
    merged_data = Column(JSON, nullable=True)


class CRMTimelineDB(BaseEntity):
    """Immutable applicant stage progress timeline."""
    __tablename__ = "crm_timelines_v2"

    application_id = Column(String, ForeignKey("crm_applications_v2.id"), nullable=False, index=True)
    stage_name = Column(String(100), nullable=False, index=True)
    description = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    performed_by = Column(String, nullable=False)
