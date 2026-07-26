import uuid
from sqlalchemy import Column, String, Integer, Numeric, DateTime, ForeignKey, Boolean, JSON, Table
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base

# Many-to-many associations can go here if needed, but standard 1-to-many relationships are cleaner.

class LeadDB(Base):
    """Lead ORM model. Root aggregate for leads."""
    __tablename__ = "crm_leads"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    email = Column(String, nullable=False, index=True)
    source = Column(String, nullable=False, default="organic")
    status = Column(String, nullable=False, default="new")
    score = Column(Integer, nullable=False, default=0)
    parent_org = Column(String, nullable=True)

    # Relationships
    opportunities = relationship("OpportunityDB", back_populates="lead", cascade="all, delete-orphan")

# Keep LeadModel as an alias to LeadDB for backwards compatibility with existing codebase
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
    """Opportunity ORM model. Root aggregate for deals."""
    __tablename__ = "crm_opportunities"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    lead_id = Column(String, ForeignKey("crm_leads.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String, nullable=False)
    stage = Column(String, nullable=False, default="QUALIFICATION")
    expected_revenue = Column(Numeric(10, 2), nullable=False, default=0.00)
    probability = Column(Integer, nullable=False, default=10) # 0 to 100
    forecast_category = Column(String, nullable=False, default="PIPELINE")

    # Relationships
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
    """Unified Activity Timeline Engine for Leads, Opportunities, Support Tickets, etc."""
    __tablename__ = "crm_activity_timelines"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    entity_type = Column(String, nullable=False, index=True) # e.g. "lead", "opportunity", "ticket"
    entity_id = Column(String, nullable=False, index=True)
    event_type = Column(String, nullable=False) # e.g. "status_change", "note_added", "call_logged"
    performed_by = Column(String, nullable=False)
    performed_at = Column(DateTime, nullable=False)
    notes = Column(String, nullable=True)
    metadata_json = Column(JSON, nullable=True)

class AttachmentDB(Base):
    """Generic Attachment Engine."""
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
    customer_id = Column(String, nullable=False, index=True) # References the school tenant ID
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
    channel = Column(String, nullable=False, default="EMAIL") # EMAIL | SMS | PUSH
    status = Column(String, nullable=False, default="DRAFT") # DRAFT | SCHEDULED | SENDING | COMPLETED | CANCELLED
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
    """Dashboard Aggregation Table to avoid runtime query joins."""
    __tablename__ = "crm_materialized_metrics"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    metric_key = Column(String, nullable=False, index=True)
    metric_value = Column(Numeric(12, 2), nullable=False, default=0.00)
    calculated_at = Column(DateTime, nullable=False)

# Keep legacy models EnquiryModel and FollowUpModel for backwards compatibility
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
