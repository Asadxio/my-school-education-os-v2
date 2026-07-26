import json as _json
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from src.domain.crm.domain.models import Lead, Enquiry, FollowUp
from src.domain.crm.infrastructure.models import (
    LeadDB, LeadModel, EnquiryModel, FollowUpModel, OpportunityDB,
    QuotationDB, ProposalDB, NegotiationDB, WorkflowDefinitionDB,
    WorkflowStateDB, WorkflowTransitionDB, ActivityTimelineDB,
    AttachmentDB, SupportTicketDB, TicketCommentDB, SLAConfigurationDB,
    TicketEscalationDB, KnowledgeCategoryDB, KnowledgeArticleDB,
    KnowledgeRevisionDB, CustomerHealthDB, FeatureUsageDB,
    RenewalForecastDB, CustomerRiskDB, HealthRuleDB, LicenseDB,
    LicenseAssignmentDB, CommunicationCampaignDB, CampaignRecipientDB,
    CampaignTemplateDB, MaterializedMetricsDB
)
from src.shared.events.envelope import EventEnvelope
from src.shared.events.outbox import OutboxMessage


def _outbox(event: EventEnvelope) -> OutboxMessage:
    return OutboxMessage(
        id=event.metadata.event_id,
        topic=event.topic,
        event_type=event.event_type,
        payload=_json.loads(event.json()),
    )


class CRMRepository:
    def __init__(self, session: Session):
        self.session = session

    # ── Leads & Core CRM ──────────────────────────────────────────────────────

    @staticmethod
    def _lead_to_domain(m: LeadDB) -> Lead:
        return Lead(id=m.id, first_name=m.first_name, last_name=m.last_name,
                    email=m.email, source=m.source, status=m.status)

    def save_lead(self, lead: Lead, event: EventEnvelope) -> None:
        model = self.session.query(LeadDB).filter(LeadDB.id == lead.id).first()
        if not model:
            model = LeadDB(id=lead.id)
            self.session.add(model)
        model.first_name = lead.first_name
        model.last_name  = lead.last_name
        model.email      = lead.email
        model.source     = lead.source
        model.status     = lead.status
        self.session.add(_outbox(event))
        self.session.commit()

    def get_lead(self, lead_id: str) -> Lead | None:
        m = self.session.query(LeadDB).filter(LeadDB.id == lead_id).first()
        return self._lead_to_domain(m) if m else None

    def list_leads(self) -> list[Lead]:
        return [self._lead_to_domain(m) for m in self.session.query(LeadDB).all()]

    def delete_lead(self, lead_id: str, event: EventEnvelope) -> bool:
        m = self.session.query(LeadDB).filter(LeadDB.id == lead_id).first()
        if not m:
            return False
        self.session.delete(m)
        self.session.add(_outbox(event))
        self.session.commit()
        return True

    # ── Enquiries (Compatibility) ─────────────────────────────────────────────

    @staticmethod
    def _enquiry_to_domain(m: EnquiryModel) -> Enquiry:
        return Enquiry(id=m.id, lead_id=m.lead_id, message=m.message, channel=m.channel)

    def save_enquiry(self, enq: Enquiry, event: EventEnvelope) -> None:
        model = EnquiryModel(id=enq.id, lead_id=enq.lead_id,
                             message=enq.message, channel=enq.channel)
        self.session.add(model)
        self.session.add(_outbox(event))
        self.session.commit()

    def list_enquiries(self, lead_id: str) -> list[Enquiry]:
        return [self._enquiry_to_domain(m)
                for m in self.session.query(EnquiryModel)
                              .filter(EnquiryModel.lead_id == lead_id).all()]

    # ── Follow-ups (Compatibility) ────────────────────────────────────────────

    @staticmethod
    def _followup_to_domain(m: FollowUpModel) -> FollowUp:
        return FollowUp(id=m.id, lead_id=m.lead_id,
                        notes=m.notes, scheduled_at=m.scheduled_at)

    def save_followup(self, fu: FollowUp, event: EventEnvelope) -> None:
        model = FollowUpModel(id=fu.id, lead_id=fu.lead_id,
                              notes=fu.notes, scheduled_at=fu.scheduled_at)
        self.session.add(model)
        self.session.add(_outbox(event))
        self.session.commit()

    def list_followups(self, lead_id: str) -> list[FollowUp]:
        return [self._followup_to_domain(m)
                for m in self.session.query(FollowUpModel)
                              .filter(FollowUpModel.lead_id == lead_id).all()]

    # ── Opportunities ─────────────────────────────────────────────────────────

    def save_opportunity(self, opp: OpportunityDB, event: Optional[EventEnvelope] = None) -> None:
        self.session.add(opp)
        if event:
            self.session.add(_outbox(event))
        self.session.commit()

    def get_opportunity(self, opp_id: str) -> Optional[OpportunityDB]:
        return self.session.query(OpportunityDB).filter(OpportunityDB.id == opp_id).first()

    def list_opportunities(self) -> List[OpportunityDB]:
        return self.session.query(OpportunityDB).all()

    # ── Quotations & Proposals ────────────────────────────────────────────────

    def save_quotation(self, q: QuotationDB, event: Optional[EventEnvelope] = None) -> None:
        self.session.add(q)
        if event:
            self.session.add(_outbox(event))
        self.session.commit()

    def save_proposal(self, p: ProposalDB) -> None:
        self.session.add(p)
        self.session.commit()

    def save_negotiation(self, n: NegotiationDB) -> None:
        self.session.add(n)
        self.session.commit()

    # ── Workflow Engine ───────────────────────────────────────────────────────

    def save_workflow_definition(self, wf: WorkflowDefinitionDB) -> None:
        self.session.add(wf)
        self.session.commit()

    def get_workflow_definition(self, code: str) -> Optional[WorkflowDefinitionDB]:
        return self.session.query(WorkflowDefinitionDB).filter(WorkflowDefinitionDB.code == code).first()

    def get_workflow_states(self, definition_id: str) -> List[WorkflowStateDB]:
        return self.session.query(WorkflowStateDB).filter(WorkflowStateDB.workflow_definition_id == definition_id).all()

    def get_workflow_transitions(self, definition_id: str) -> List[WorkflowTransitionDB]:
        return self.session.query(WorkflowTransitionDB).filter(WorkflowTransitionDB.workflow_definition_id == definition_id).all()

    def save_workflow_state(self, state: WorkflowStateDB) -> None:
        self.session.add(state)
        self.session.commit()

    def save_workflow_transition(self, t: WorkflowTransitionDB) -> None:
        self.session.add(t)
        self.session.commit()

    # ── Activity Timeline & Attachment Engines ───────────────────────────────

    def save_activity(self, act: ActivityTimelineDB) -> None:
        self.session.add(act)
        self.session.commit()

    def get_timeline(self, entity_type: str, entity_id: str) -> List[ActivityTimelineDB]:
        return (
            self.session.query(ActivityTimelineDB)
            .filter(ActivityTimelineDB.entity_type == entity_type,
                    ActivityTimelineDB.entity_id == entity_id)
            .order_by(desc(ActivityTimelineDB.performed_at))
            .all()
        )

    def save_attachment(self, att: AttachmentDB) -> None:
        self.session.add(att)
        self.session.commit()

    def get_attachments(self, entity_type: str, entity_id: str) -> List[AttachmentDB]:
        return (
            self.session.query(AttachmentDB)
            .filter(AttachmentDB.entity_type == entity_type,
                    AttachmentDB.entity_id == entity_id)
            .all()
        )

    # ── Support Desk & SLA Engine ─────────────────────────────────────────────

    def save_ticket(self, t: SupportTicketDB, event: Optional[EventEnvelope] = None) -> None:
        self.session.add(t)
        if event:
            self.session.add(_outbox(event))
        self.session.commit()

    def get_ticket(self, ticket_id: str) -> Optional[SupportTicketDB]:
        return self.session.query(SupportTicketDB).filter(SupportTicketDB.id == ticket_id).first()

    def list_tickets(self, customer_id: Optional[str] = None) -> List[SupportTicketDB]:
        q = self.session.query(SupportTicketDB)
        if customer_id:
            q = q.filter(SupportTicketDB.customer_id == customer_id)
        return q.all()

    def save_comment(self, comment: TicketCommentDB) -> None:
        self.session.add(comment)
        self.session.commit()

    def get_comments(self, ticket_id: str) -> List[TicketCommentDB]:
        return self.session.query(TicketCommentDB).filter(TicketCommentDB.ticket_id == ticket_id).all()

    def save_sla_config(self, config: SLAConfigurationDB) -> None:
        self.session.add(config)
        self.session.commit()

    def get_sla_config(self, priority: str, category: str) -> Optional[SLAConfigurationDB]:
        return (
            self.session.query(SLAConfigurationDB)
            .filter(SLAConfigurationDB.priority == priority,
                    SLAConfigurationDB.category == category)
            .first()
        )

    def save_escalation(self, esc: TicketEscalationDB) -> None:
        self.session.add(esc)
        self.session.commit()

    # ── Knowledge Base ────────────────────────────────────────────────────────

    def save_knowledge_category(self, cat: KnowledgeCategoryDB) -> None:
        self.session.add(cat)
        self.session.commit()

    def save_knowledge_article(self, art: KnowledgeArticleDB) -> None:
        self.session.add(art)
        self.session.commit()

    def get_article(self, article_id: str) -> Optional[KnowledgeArticleDB]:
        return self.session.query(KnowledgeArticleDB).filter(KnowledgeArticleDB.id == article_id).first()

    def search_articles(self, query: str) -> List[KnowledgeArticleDB]:
        pattern = f"%{query}%"
        return (
            self.session.query(KnowledgeArticleDB)
            .filter(KnowledgeArticleDB.status == "PUBLISHED")
            .filter(KnowledgeArticleDB.title.ilike(pattern) | KnowledgeArticleDB.content.ilike(pattern))
            .all()
        )

    def save_article_revision(self, rev: KnowledgeRevisionDB) -> None:
        self.session.add(rev)
        self.session.commit()

    # ── Customer Success & Health Engine ──────────────────────────────────────

    def save_customer_health(self, ch: CustomerHealthDB) -> None:
        self.session.add(ch)
        self.session.commit()

    def get_customer_health(self, customer_id: str) -> Optional[CustomerHealthDB]:
        return self.session.query(CustomerHealthDB).filter(CustomerHealthDB.customer_id == customer_id).first()

    def save_feature_usage(self, fu: FeatureUsageDB) -> None:
        self.session.add(fu)
        self.session.commit()

    def get_feature_usages(self, customer_id: str) -> List[FeatureUsageDB]:
        return self.session.query(FeatureUsageDB).filter(FeatureUsageDB.customer_id == customer_id).all()

    def save_renewal_forecast(self, rf: RenewalForecastDB) -> None:
        self.session.add(rf)
        self.session.commit()

    def get_renewal_forecast(self, customer_id: str) -> Optional[RenewalForecastDB]:
        return self.session.query(RenewalForecastDB).filter(RenewalForecastDB.customer_id == customer_id).first()

    def save_customer_risk(self, cr: CustomerRiskDB) -> None:
        self.session.add(cr)
        self.session.commit()

    def get_customer_risks(self, customer_id: str) -> List[CustomerRiskDB]:
        return self.session.query(CustomerRiskDB).filter(CustomerRiskDB.customer_id == customer_id).all()

    def save_health_rule(self, rule: HealthRuleDB) -> None:
        self.session.add(rule)
        self.session.commit()

    def get_health_rules(self) -> List[HealthRuleDB]:
        return self.session.query(HealthRuleDB).all()

    # ── Licenses ──────────────────────────────────────────────────────────────

    def save_license(self, lic: LicenseDB) -> None:
        self.session.add(lic)
        self.session.commit()

    def get_license(self, lic_id: str) -> Optional[LicenseDB]:
        return self.session.query(LicenseDB).filter(LicenseDB.id == lic_id).first()

    def get_license_by_customer(self, customer_id: str) -> Optional[LicenseDB]:
        return self.session.query(LicenseDB).filter(LicenseDB.customer_id == customer_id).first()

    def save_license_assignment(self, ass: LicenseAssignmentDB) -> None:
        self.session.add(ass)
        self.session.commit()

    # ── Campaign Communications ───────────────────────────────────────────────

    def save_campaign(self, camp: CommunicationCampaignDB) -> None:
        self.session.add(camp)
        self.session.commit()

    def get_campaign(self, camp_id: str) -> Optional[CommunicationCampaignDB]:
        return self.session.query(CommunicationCampaignDB).filter(CommunicationCampaignDB.id == camp_id).first()

    def save_campaign_recipient(self, rec: CampaignRecipientDB) -> None:
        self.session.add(rec)
        self.session.commit()

    def save_campaign_template(self, temp: CampaignTemplateDB) -> None:
        self.session.add(temp)
        self.session.commit()

    # ── Materialized Metrics ──────────────────────────────────────────────────

    def save_materialized_metric(self, metric: MaterializedMetricsDB) -> None:
        self.session.add(metric)
        self.session.commit()

    def get_materialized_metrics(self) -> List[MaterializedMetricsDB]:
        return self.session.query(MaterializedMetricsDB).all()
