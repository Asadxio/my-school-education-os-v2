import uuid
from datetime import datetime, UTC
from typing import Dict, Any, List, Optional
import json as _json

from src.domain.crm.domain.models import Lead, Enquiry, FollowUp
from src.domain.crm.infrastructure.repositories import CRMRepository
from src.domain.crm.infrastructure.models import (
    LeadDB, OpportunityDB, QuotationDB, ProposalDB, NegotiationDB,
    WorkflowDefinitionDB, WorkflowStateDB, WorkflowTransitionDB,
    ActivityTimelineDB, AttachmentDB, SupportTicketDB, TicketCommentDB,
    SLAConfigurationDB, TicketEscalationDB, KnowledgeCategoryDB,
    KnowledgeArticleDB, KnowledgeRevisionDB, CustomerHealthDB,
    FeatureUsageDB, RenewalForecastDB, CustomerRiskDB, HealthRuleDB,
    LicenseDB, LicenseAssignmentDB, CommunicationCampaignDB,
    CampaignRecipientDB, CampaignTemplateDB, MaterializedMetricsDB,
    EnquiryModel, FollowUpModel
)
from src.shared.events.envelope import EventEnvelope
from src.shared.caching.redis import redis_client


class CRMService:
    def __init__(self, repo: CRMRepository):
        self.repo = repo

    # ── Leads (Backward Compatibility) ────────────────────────────────────────

    def create_lead(self, first_name: str, last_name: str, email: str,
                    source: str, correlation_id: str) -> Lead:
        lead = Lead(id=str(uuid.uuid4()), first_name=first_name,
                    last_name=last_name, email=email, source=source, status="new")
        self.repo.save_lead(lead, lead.event_created(correlation_id))
        
        # Log to Unified Activity Timeline Engine
        self.log_activity(
            entity_type="lead",
            entity_id=lead.id,
            event_type="LeadCreated",
            performed_by="system",
            notes=f"Lead created via source: {source}"
        )
        return lead

    def get_lead(self, lead_id: str) -> Lead | None:
        return self.repo.get_lead(lead_id)

    def list_leads(self) -> list[Lead]:
        return self.repo.list_leads()

    def update_lead(self, lead_id: str, first_name: str, last_name: str,
                    email: str, source: str, status: str,
                    correlation_id: str) -> Lead | None:
        lead = self.repo.get_lead(lead_id)
        if not lead:
            return None
        
        # Validate status change via Workflow State Engine
        if not self.validate_workflow_transition("lead_pipeline", lead.status, status):
            raise ValueError(f"Invalid workflow transition from {lead.status} to {status}")
            
        lead.first_name = first_name
        lead.last_name  = last_name
        lead.email      = email
        lead.source     = source
        lead.status     = status
        self.repo.save_lead(lead, lead.event_updated(correlation_id))
        
        self.log_activity(
            entity_type="lead",
            entity_id=lead.id,
            event_type="LeadUpdated",
            performed_by="system",
            notes=f"Lead profile updated. Status: {status}"
        )
        return lead

    def update_status(self, lead_id: str, status: str,
                      correlation_id: str) -> Lead | None:
        lead = self.repo.get_lead(lead_id)
        if not lead:
            return None
            
        if not self.validate_workflow_transition("lead_pipeline", lead.status, status):
            raise ValueError(f"Invalid workflow transition from {lead.status} to {status}")
            
        lead.status = status
        self.repo.save_lead(lead, lead.event_updated(correlation_id))
        
        self.log_activity(
            entity_type="lead",
            entity_id=lead.id,
            event_type="LeadStatusChanged",
            performed_by="system",
            notes=f"Lead status transitioned to: {status}"
        )
        return lead

    def delete_lead(self, lead_id: str, correlation_id: str) -> bool:
        lead = self.repo.get_lead(lead_id)
        if not lead:
            return False
        return self.repo.delete_lead(lead_id, lead.event_deleted(correlation_id))

    # ── Enquiries & Follow-ups (Backward Compatibility) ───────────────────────

    def create_enquiry(self, lead_id: str, message: str, channel: str,
                       correlation_id: str) -> Enquiry:
        enq = Enquiry(id=str(uuid.uuid4()), lead_id=lead_id,
                       message=message, channel=channel)
        self.repo.save_enquiry(enq, enq.event_created(correlation_id))
        return enq

    def list_enquiries(self, lead_id: str) -> list[Enquiry]:
        return self.repo.list_enquiries(lead_id)

    def schedule_followup(self, lead_id: str, notes: str, scheduled_at: str,
                          correlation_id: str) -> FollowUp:
        fu = FollowUp(id=str(uuid.uuid4()), lead_id=lead_id,
                      notes=notes, scheduled_at=scheduled_at)
        self.repo.save_followup(fu, fu.event_scheduled(correlation_id))
        return fu

    def list_followups(self, lead_id: str) -> list[FollowUp]:
        return self.repo.list_followups(lead_id)

    # ── A. Reusable Activity Timeline Engine ──────────────────────────────────

    def log_activity(self, entity_type: str, entity_id: str, event_type: str,
                     performed_by: str, notes: Optional[str] = None,
                     metadata: Optional[Dict[str, Any]] = None) -> ActivityTimelineDB:
        act = ActivityTimelineDB(
            id=str(uuid.uuid4()),
            entity_type=entity_type,
            entity_id=entity_id,
            event_type=event_type,
            performed_by=performed_by,
            performed_at=datetime.utcnow(),
            notes=notes,
            metadata_json=metadata
        )
        self.repo.save_activity(act)
        return act

    def get_timeline(self, entity_type: str, entity_id: str) -> List[ActivityTimelineDB]:
        return self.repo.get_timeline(entity_type, entity_id)

    # ── B. Generic Attachment Engine ──────────────────────────────────────────

    def upload_attachment(self, entity_type: str, entity_id: str, storage_key: str,
                          file_name: str, mime_type: str, size_bytes: int,
                          uploaded_by: str) -> AttachmentDB:
        # Perform security validation metadata removal & SVG sanitization hooks are handled in storage factory
        att = AttachmentDB(
            id=str(uuid.uuid4()),
            entity_type=entity_type,
            entity_id=entity_id,
            storage_key=storage_key,
            file_name=file_name,
            mime_type=mime_type,
            size_bytes=size_bytes,
            uploaded_by=uploaded_by
        )
        self.repo.save_attachment(att)
        return att

    # ── C. Generic Workflow State Engine ──────────────────────────────────────

    def validate_workflow_transition(self, workflow_code: str, from_state_code: str,
                                     to_state_code: str) -> bool:
        """Validates if a state transition is allowed per registered workflow configuration."""
        wf = self.repo.get_workflow_definition(workflow_code)
        if not wf:
            # If no custom workflow is registered, fallback to letting all transitions pass by default
            return True
            
        states = self.repo.get_workflow_states(wf.id)
        transitions = self.repo.get_workflow_transitions(wf.id)
        
        from_state = next((s for s in states if s.code == from_state_code), None)
        to_state = next((s for s in states if s.code == to_state_code), None)
        
        if not from_state or not to_state:
            return False
            
        # Check transition validation
        return any(t.from_state_id == from_state.id and t.to_state_id == to_state.id for t in transitions)

    # ── D. Opportunities Pipeline ─────────────────────────────────────────────

    def create_opportunity(self, lead_id: str, name: str, expected_revenue: float,
                           correlation_id: str) -> OpportunityDB:
        opp = OpportunityDB(
            id=str(uuid.uuid4()),
            lead_id=lead_id,
            name=name,
            stage="QUALIFICATION",
            expected_revenue=expected_revenue,
            probability=10,
            forecast_category="PIPELINE"
        )
        # Event envelope mapping
        ev = EventEnvelope.create(
            event_type="OpportunityCreated",
            aggregate_id=opp.id,
            correlation_id=correlation_id,
            payload={"opportunity_id": opp.id, "lead_id": lead_id, "expected_revenue": float(expected_revenue)}
        )
        self.repo.save_opportunity(opp, ev)
        
        self.log_activity(
            entity_type="opportunity",
            entity_id=opp.id,
            event_type="OpportunityCreated",
            performed_by="system",
            notes=f"Opportunity created for lead {lead_id}"
        )
        
        self.invalidate_customer360_cache(lead_id)
        return opp

    # ── E. Support SLA Engine ──────────────────────────────────────────────────

    def resolve_sla_breach(self, ticket_id: str) -> bool:
        """Evaluates ticket priority SLA response configurations and logs breaches."""
        t = self.repo.get_ticket(ticket_id)
        if not t or t.status in ["RESOLVED", "CLOSED"]:
            return False
            
        config = self.repo.get_sla_config(t.priority, t.category)
        if not config:
            return False
            
        # Calculate time since created_at
        created_time = t.created_at or datetime.utcnow()
        hours_elapsed = (datetime.utcnow() - created_time).total_seconds() / 3600.0
        
        if hours_elapsed > config.resolution_time_hours:
            esc = TicketEscalationDB(
                id=str(uuid.uuid4()),
                ticket_id=t.id,
                escalation_level=1,
                triggered_at=datetime.utcnow(),
                status="BREACHED",
                reason="SLA resolution time limit exceeded"
            )
            self.repo.save_escalation(esc)
            return True
        return False

    # ── F. Customer Health score engine ───────────────────────────────────────

    def evaluate_customer_health(self, customer_id: str) -> CustomerHealthDB:
        rules = self.repo.get_health_rules()
        usages = self.repo.get_feature_usages(customer_id)
        tickets = self.repo.list_tickets(customer_id)
        
        total_weight = sum(r.weight for r in rules) or 1
        weighted_score = 0
        
        # Default starting values
        adoption_score = 100
        ticket_penalty = sum(10 for t in tickets if t.priority == "HIGH" and t.status != "RESOLVED")
        
        for rule in rules:
            usage = next((u for u in usages if u.feature_key == rule.metric_name), None)
            val = usage.usage_count if usage else 0
            
            # Simple threshold check
            if val >= rule.threshold_green:
                score = 100
            elif val >= rule.threshold_yellow:
                score = 60
            else:
                score = 20
                
            weighted_score += score * rule.weight
            
        raw_score = (weighted_score / total_weight) - ticket_penalty
        final_score = max(0, min(100, int(raw_score)))
        
        status = "GREEN" if final_score >= 80 else "YELLOW" if final_score >= 50 else "RED"
        
        ch = self.repo.get_customer_health(customer_id)
        if not ch:
            ch = CustomerHealthDB(id=str(uuid.uuid4()), customer_id=customer_id)
        ch.health_score = final_score
        ch.status = status
        
        self.repo.save_customer_health(ch)
        self.invalidate_customer360_cache(customer_id)
        return ch

    # ── G. Customer 360 Aggregator Layer (with Caching) ──────────────────────

    def get_customer360(self, customer_id: str) -> Dict[str, Any]:
        """Provides a consolidated Customer 360 profile, utilizing Redis caching."""
        cache_key = f"crm:customer360:{customer_id}"
        
        if redis_client:
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    return _json.loads(cached)
            except Exception:
                pass # Redis connection issue
                
        # Perform heavy aggregation
        health = self.repo.get_customer_health(customer_id)
        tickets = self.repo.list_tickets(customer_id)
        usages = self.repo.get_feature_usages(customer_id)
        forecast = self.repo.get_renewal_forecast(customer_id)
        risks = self.repo.get_customer_risks(customer_id)
        license_info = self.repo.get_license_by_customer(customer_id)
        
        profile = {
            "customer_id": customer_id,
            "health_score": health.health_score if health else 100,
            "health_status": health.status if health else "GREEN",
            "active_tickets_count": len([t for t in tickets if t.status != "RESOLVED"]),
            "adopted_features": [u.feature_key for u in usages if u.usage_count > 0],
            "renewal_probability": forecast.renewal_probability if forecast else 100,
            "risk_status": "HIGH" if any(r.severity == "HIGH" for r in risks if r.status == "ACTIVE") else "LOW",
            "license": {
                "seats_used": license_info.seats_used if license_info else 0,
                "seats_total": license_info.seats_total if license_info else 10,
                "status": license_info.status if license_info else "ACTIVE"
            },
            "retrieved_at": datetime.utcnow().isoformat()
        }
        
        if redis_client:
            try:
                redis_client.setex(cache_key, 1800, _json.dumps(profile))
            except Exception:
                pass
                
        return profile

    def invalidate_customer360_cache(self, customer_id: str) -> None:
        if redis_client:
            try:
                redis_client.delete(f"crm:customer360:{customer_id}")
            except Exception:
                pass

    # ── H. Materialized Dashboard metrics ──────────────────────────────────────

    def materialize_dashboard_metrics(self) -> None:
        """Aggregates and writes business metrics into crm_materialized_metrics table."""
        # Simple count aggregates
        total_leads = len(self.repo.list_leads())
        total_opportunities = len(self.repo.list_opportunities())
        
        # Update metrics DB entries
        def _update(key: str, val: float):
            m = self.session_query_metric(key)
            if not m:
                m = MaterializedMetricsDB(id=str(uuid.uuid4()), metric_key=key)
            m.metric_value = val
            m.calculated_at = datetime.utcnow()
            self.repo.save_materialized_metric(m)
            
        _update("crm_leads_total", float(total_leads))
        _update("crm_opportunities_total", float(total_opportunities))

    def session_query_metric(self, key: str) -> Optional[MaterializedMetricsDB]:
        return (
            self.repo.session.query(MaterializedMetricsDB)
            .filter(MaterializedMetricsDB.metric_key == key)
            .first()
        )
