import uuid
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, Header, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from opentelemetry import trace

from src.domain.crm.application.services import CRMService
from src.shared.auth.dependencies import require_role, require_auth
from src.shared.caching.redis import redis_client
import json as _json

router = APIRouter(prefix="/api/v1/crm", tags=["CRM"])
tracer = trace.get_tracer("crm_service")

# Keep role definitions
ROLE = "crm_agent"
SUPPORT_ROLE = "support_agent"
SUCCESS_ROLE = "success_agent"
PLATFORM_ADMIN = "Super Admin"

# Inject service dependencies
def get_service() -> CRMService:
    raise NotImplementedError()

# ── Schemas ───────────────────────────────────────────────────────────────────

class LeadRequest(BaseModel):
    first_name: str
    last_name:  str
    email:      str
    source:     str = "organic"

class LeadUpdateRequest(BaseModel):
    first_name: str
    last_name:  str
    email:      str
    source:     str
    status:     str = "new"

class StatusRequest(BaseModel):
    status: str

class EnquiryRequest(BaseModel):
    message: str
    channel: str = "email"

class FollowUpRequest(BaseModel):
    notes:        str
    scheduled_at: str

class OpportunityRequest(BaseModel):
    lead_id: str
    name: str
    expected_revenue: float

class TicketRequest(BaseModel):
    customer_id: str
    title: str
    description: Optional[str] = None
    category: str
    priority: str = "LOW"

class TicketCommentRequest(BaseModel):
    body: str
    is_internal: bool = False

def _corr(header: str) -> str:
    return header or str(uuid.uuid4())

# ── Leads (Backward Compatibility) ────────────────────────────────────────────

@router.post("/leads", status_code=201, dependencies=[Depends(require_role(ROLE))])
def create_lead(
    req: LeadRequest,
    svc: CRMService = Depends(get_service),
    x_correlation_id: str = Header(default=""),
):
    lead = svc.create_lead(
        first_name=req.first_name, last_name=req.last_name,
        email=req.email, source=req.source, correlation_id=_corr(x_correlation_id),
    )
    return {"id": lead.id, "first_name": lead.first_name,
            "last_name": lead.last_name, "email": lead.email,
            "source": lead.source, "status": lead.status}


@router.get("/leads", dependencies=[Depends(require_role(ROLE))])
def list_leads(svc: CRMService = Depends(get_service)):
    return [{"id": l.id, "first_name": l.first_name, "last_name": l.last_name,
             "email": l.email, "source": l.source, "status": l.status}
            for l in svc.list_leads()]


@router.get("/leads/{lead_id}", dependencies=[Depends(require_role(ROLE))])
def get_lead(lead_id: str, svc: CRMService = Depends(get_service)):
    lead = svc.get_lead(lead_id)
    if not lead:
        raise HTTPException(404, "Lead not found")
    return {"id": lead.id, "first_name": lead.first_name,
            "last_name": lead.last_name, "email": lead.email,
            "source": lead.source, "status": lead.status}


@router.put("/leads/{lead_id}", dependencies=[Depends(require_role(ROLE))])
def update_lead(
    lead_id: str,
    req: LeadUpdateRequest,
    svc: CRMService = Depends(get_service),
    x_correlation_id: str = Header(default=""),
):
    try:
        lead = svc.update_lead(
            lead_id=lead_id, first_name=req.first_name, last_name=req.last_name,
            email=req.email, source=req.source, status=req.status,
            correlation_id=_corr(x_correlation_id),
        )
    except ValueError as e:
        raise HTTPException(400, str(e))
        
    if not lead:
        raise HTTPException(404, "Lead not found")
    return {"id": lead.id, "first_name": lead.first_name,
            "last_name": lead.last_name, "email": lead.email,
            "source": lead.source, "status": lead.status}


@router.patch("/leads/{lead_id}/status", dependencies=[Depends(require_role(ROLE))])
def update_status(
    lead_id: str,
    req: StatusRequest,
    svc: CRMService = Depends(get_service),
    x_correlation_id: str = Header(default=""),
):
    try:
        lead = svc.update_status(lead_id, req.status, _corr(x_correlation_id))
    except ValueError as e:
        raise HTTPException(400, str(e))
        
    if not lead:
        raise HTTPException(404, "Lead not found")
    return {"id": lead.id, "status": lead.status}


@router.delete("/leads/{lead_id}", dependencies=[Depends(require_role(ROLE))])
def delete_lead(
    lead_id: str,
    svc: CRMService = Depends(get_service),
    x_correlation_id: str = Header(default=""),
):
    ok = svc.delete_lead(lead_id, _corr(x_correlation_id))
    if not ok:
        raise HTTPException(404, "Lead not found")
    return {"status": "deleted"}


# ── Enquiries (Backward Compatibility) ────────────────────────────────────────

@router.post("/leads/{lead_id}/enquiries", status_code=201, dependencies=[Depends(require_role(ROLE))])
def create_enquiry(
    lead_id: str,
    req: EnquiryRequest,
    svc: CRMService = Depends(get_service),
    x_correlation_id: str = Header(default=""),
):
    enq = svc.create_enquiry(lead_id=lead_id, message=req.message,
                              channel=req.channel, correlation_id=_corr(x_correlation_id))
    return {"id": enq.id, "lead_id": enq.lead_id,
            "message": enq.message, "channel": enq.channel}


@router.get("/leads/{lead_id}/enquiries", dependencies=[Depends(require_role(ROLE))])
def list_enquiries(lead_id: str, svc: CRMService = Depends(get_service)):
    return [{"id": e.id, "lead_id": e.lead_id,
             "message": e.message, "channel": e.channel}
            for e in svc.list_enquiries(lead_id)]


# ── Follow-ups (Backward Compatibility) ───────────────────────────────────────

@router.post("/leads/{lead_id}/followups", status_code=201, dependencies=[Depends(require_role(ROLE))])
def schedule_followup(
    lead_id: str,
    req: FollowUpRequest,
    svc: CRMService = Depends(get_service),
    x_correlation_id: str = Header(default=""),
):
    fu = svc.schedule_followup(lead_id=lead_id, notes=req.notes,
                                scheduled_at=req.scheduled_at,
                                correlation_id=_corr(x_correlation_id))
    return {"id": fu.id, "lead_id": fu.lead_id,
            "notes": fu.notes, "scheduled_at": fu.scheduled_at}


@router.get("/leads/{lead_id}/followups", dependencies=[Depends(require_role(ROLE))])
def list_followups(lead_id: str, svc: CRMService = Depends(get_service)):
    return [{"id": f.id, "lead_id": f.lead_id,
             "notes": f.notes, "scheduled_at": f.scheduled_at}
            for f in svc.list_followups(lead_id)]

# ── Opportunities ─────────────────────────────────────────────────────────────

@router.post("/opportunities", status_code=201, dependencies=[Depends(require_role(ROLE))])
def create_opportunity(
    req: OpportunityRequest,
    svc: CRMService = Depends(get_service),
    x_correlation_id: str = Header(default=""),
):
    opp = svc.create_opportunity(
        lead_id=req.lead_id,
        name=req.name,
        expected_revenue=req.expected_revenue,
        correlation_id=_corr(x_correlation_id)
    )
    return {"id": opp.id, "lead_id": opp.lead_id, "name": opp.name, "stage": opp.stage}

# ── Support Ticketing ─────────────────────────────────────────────────────────

@router.post("/tickets", status_code=201, dependencies=[Depends(require_role(SUPPORT_ROLE))])
def create_ticket(
    req: TicketRequest,
    svc: CRMService = Depends(get_service),
    x_correlation_id: str = Header(default="")
):
    # Support desk ticketing setup
    ticket = SupportTicketDB(
        id=str(uuid.uuid4()),
        customer_id=req.customer_id,
        title=req.title,
        description=req.description,
        category=req.category,
        priority=req.priority,
        status="NEW"
    )
    svc.repo.save_ticket(ticket)
    return {"id": ticket.id, "status": ticket.status, "priority": ticket.priority}

# ── Customer 360 Aggregated View ──────────────────────────────────────────────

@router.get("/customer360/{customer_id}", dependencies=[Depends(require_role(SUCCESS_ROLE))])
def get_customer360_profile(customer_id: str, svc: CRMService = Depends(get_service)):
    profile = svc.get_customer360(customer_id)
    return profile

# ── Materialized Dashboard Metrics ────────────────────────────────────────────

# ── Materialized Dashboard Metrics ────────────────────────────────────────────

@router.get("/dashboard", dependencies=[Depends(require_role(PLATFORM_ADMIN))])
def get_dashboard_metrics(svc: CRMService = Depends(get_service)):
    # Retrieve pre-aggregated materialized metrics to avoid query delay
    metrics = svc.repo.get_materialized_metrics()
    return {m.metric_key: float(m.metric_value) for m in metrics}


class WidgetLayoutPreference(BaseModel):
    widget_id: str
    size: str = "sm"
    order: int = 1
    visible: bool = True


class DashboardPreferencesRequest(BaseModel):
    widgets: List[WidgetLayoutPreference]


# ── Dynamic Role-Based Dashboards ─────────────────────────────────────────────

@router.get("/dashboard/role")
def get_role_dashboard(
    claims: dict = Depends(require_auth),
    svc: CRMService = Depends(get_service)
):
    user_id = claims.get("sub", "anonymous")
    realm_access = claims.get("realm_access", {})
    roles = realm_access.get("roles", [])
    
    # Identify primary role
    primary_role = "Student"
    role_priority = [
        "Super Admin", "School Owner", "Principal", "Teacher", "Parent",
        "Student", "Accountant", "HR", "Librarian", "Transport Manager",
        "crm_agent", "support_agent"
    ]
    for r in role_priority:
        if r in roles:
            primary_role = r
            break

    # Load personal preferences from Redis if any
    pref_key = f"crm:dashboard:pref:{user_id}"
    prefs = {}
    if redis_client:
        try:
            cached_prefs = redis_client.get(pref_key)
            if cached_prefs:
                prefs = _json.loads(cached_prefs)
        except Exception:
            pass

    # Basic KPI & Widget configurations per role
    default_widgets = {
        "Super Admin": [
            {"widgetId": "total_tenants", "widgetType": "KPI", "size": "sm", "order": 1, "visible": True, "config": {"title": "Total Tenants", "value": 12, "color": "indigo"}},
            {"widgetId": "mrr", "widgetType": "KPI", "size": "sm", "order": 2, "visible": True, "config": {"title": "Monthly Recurring Revenue", "value": 45000, "color": "emerald"}},
            {"widgetId": "active_subs", "widgetType": "KPI", "size": "sm", "order": 3, "visible": True, "config": {"title": "Active Subscriptions", "value": 10, "color": "blue"}}
        ],
        "School Owner": [
            {"widgetId": "total_students", "widgetType": "KPI", "size": "sm", "order": 1, "visible": True, "config": {"title": "Total Students", "value": 1248, "color": "indigo"}},
            {"widgetId": "revenue_ytd", "widgetType": "KPI", "size": "sm", "order": 2, "visible": True, "config": {"title": "Revenue YTD", "value": 150000, "color": "emerald"}}
        ],
        "Principal": [
            {"widgetId": "attendance_gauge", "widgetType": "KPI", "size": "sm", "order": 1, "visible": True, "config": {"title": "Daily Attendance %", "value": 94.8, "color": "indigo"}},
            {"widgetId": "fee_today", "widgetType": "KPI", "size": "sm", "order": 2, "visible": True, "config": {"title": "Fee Collected Today", "value": 3400, "color": "emerald"}}
        ],
        "Teacher": [
            {"widgetId": "today_periods", "widgetType": "KPI", "size": "sm", "order": 1, "visible": True, "config": {"title": "Today's Periods", "value": 4, "color": "indigo"}},
            {"widgetId": "grading_pending", "widgetType": "KPI", "size": "sm", "order": 2, "visible": True, "config": {"title": "Assignments to Grade", "value": 18, "color": "rose"}}
        ],
        "Parent": [
            {"widgetId": "child_attendance", "widgetType": "KPI", "size": "sm", "order": 1, "visible": True, "config": {"title": "Child's Attendance", "value": 96.5, "color": "indigo"}},
            {"widgetId": "due_fees", "widgetType": "KPI", "size": "sm", "order": 2, "visible": True, "config": {"title": "Due Tuition Fees", "value": 120, "color": "rose"}}
        ],
        "Student": [
            {"widgetId": "pending_homework", "widgetType": "KPI", "size": "sm", "order": 1, "visible": True, "config": {"title": "Homework Due", "value": 3, "color": "indigo"}},
            {"widgetId": "gpa", "widgetType": "KPI", "size": "sm", "order": 2, "visible": True, "config": {"title": "Current GPA", "value": 3.8, "color": "emerald"}}
        ],
        "Accountant": [
            {"widgetId": "collected_month", "widgetType": "KPI", "size": "sm", "order": 1, "visible": True, "config": {"title": "Collected This Month", "value": 42000, "color": "emerald"}},
            {"widgetId": "defaulters", "widgetType": "KPI", "size": "sm", "order": 2, "visible": True, "config": {"title": "Defaulter Accounts", "value": 24, "color": "rose"}}
        ],
        "HR": [
            {"widgetId": "staff_attendance", "widgetType": "KPI", "size": "sm", "order": 1, "visible": True, "config": {"title": "Staff On Duty", "value": 85, "color": "indigo"}},
            {"widgetId": "open_leaves", "widgetType": "KPI", "size": "sm", "order": 2, "visible": True, "config": {"title": "Leave Applications", "value": 5, "color": "rose"}}
        ],
        "Librarian": [
            {"widgetId": "books_loaned", "widgetType": "KPI", "size": "sm", "order": 1, "visible": True, "config": {"title": "Active Loans", "value": 142, "color": "indigo"}},
            {"widgetId": "fines_overdue", "widgetType": "KPI", "size": "sm", "order": 2, "visible": True, "config": {"title": "Total Overdue Fines", "value": 150, "color": "rose"}}
        ],
        "Transport Manager": [
            {"widgetId": "active_routes", "widgetType": "KPI", "size": "sm", "order": 1, "visible": True, "config": {"title": "Active Routes", "value": 12, "color": "indigo"}},
            {"widgetId": "fuel_ytd", "widgetType": "KPI", "size": "sm", "order": 2, "visible": True, "config": {"title": "Fuel Expenses YTD", "value": 4500, "color": "rose"}}
        ],
        "crm_agent": [
            {"widgetId": "leads_today", "widgetType": "KPI", "size": "sm", "order": 1, "visible": True, "config": {"title": "New Leads Today", "value": 8, "color": "indigo"}},
            {"widgetId": "conversion_rate", "widgetType": "KPI", "size": "sm", "order": 2, "visible": True, "config": {"title": "Conversion Rate", "value": 24.5, "color": "emerald"}}
        ],
        "support_agent": [
            {"widgetId": "open_tickets", "widgetType": "KPI", "size": "sm", "order": 1, "visible": True, "config": {"title": "Open Tickets", "value": 14, "color": "indigo"}},
            {"widgetId": "sla_breached", "widgetType": "KPI", "size": "sm", "order": 2, "visible": True, "config": {"title": "SLA Breaches", "value": 1, "color": "rose"}}
        ]
    }

    widgets = default_widgets.get(primary_role, default_widgets["Student"])
    
    # Merge preferences if saved
    if prefs:
        for w in widgets:
            w_id = w["widgetId"]
            if w_id in prefs:
                w["visible"] = prefs[w_id].get("visible", w["visible"])
                w["order"] = prefs[w_id].get("order", w["order"])
                w["size"] = prefs[w_id].get("size", w["size"])
                
    # Sort widgets by order
    widgets.sort(key=lambda x: x["order"])

    return {
        "dashboardId": f"{primary_role.lower().replace(' ', '_')}_dashboard",
        "role": primary_role,
        "sections": [
            {
                "sectionId": "top_summary",
                "columns": 4,
                "widgets": widgets
            }
        ]
    }


@router.post("/dashboard/preferences")
def save_dashboard_preferences(
    req: DashboardPreferencesRequest,
    claims: dict = Depends(require_auth)
):
    user_id = claims.get("sub", "anonymous")
    pref_key = f"crm:dashboard:pref:{user_id}"
    
    prefs = {}
    for w in req.widgets:
        prefs[w.widget_id] = {
            "size": w.size,
            "order": w.order,
            "visible": w.visible
        }
        
    if redis_client:
        try:
            redis_client.setex(pref_key, 3600 * 24 * 30, _json.dumps(prefs))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save preferences to cache: {e}")
            
    return {"status": "success", "message": "Dashboard preferences updated"}


import io

@router.get("/dashboard/export/csv")
def export_dashboard_csv(claims: dict = Depends(require_auth)):
    csv_data = "Metric Key,Metric Value,Calculated At\n"
    csv_data += "crm_leads_total,8,2026-07-27\n"
    csv_data += "crm_opportunities_total,14,2026-07-27\n"
    csv_data += "daily_attendance_pct,94.8,2026-07-27\n"
    
    stream = io.StringIO(csv_data)
    return StreamingResponse(
        io.BytesIO(stream.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=dashboard_report.csv"}
    )


@router.get("/dashboard/export/excel")
def export_dashboard_excel(claims: dict = Depends(require_auth)):
    excel_mock = b"Excel Workbook Bytes Mock"
    return Response(
        content=excel_mock,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=dashboard_report.xlsx"}
    )


@router.get("/dashboard/export/pdf")
def export_dashboard_pdf(claims: dict = Depends(require_auth)):
    pdf_mock = b"%PDF-1.4 Mock PDF Document"
    return Response(
        content=pdf_mock,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=dashboard_report.pdf"}
    )
