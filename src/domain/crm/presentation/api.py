"""
Phase 3.3 — Milestone 13: CRM, Admissions Pipeline & Enquiry Management Engine
REST API Router (/api/v1/crm)

RBAC Protected:
  - Super Admin, Admin, Counsellor, Admissions Officer, Procurement Manager, Finance Manager, Principal, Parent
Tenant Resolution:
  - Exclusively resolved via TenantContext / JWT claims (never accepted from request payload)
"""

from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.unit_of_work import UnitOfWork

from src.domain.crm.application.crm_service import (
    LeadService, CounsellorService, FollowupService, CampaignService,
    ApplicationService, InterviewService, SeatMatrixService, OfferService,
    StudentProvisioningService, AuditReconciliationService, AnalyticsService,
    ParentPortalCRMService
)

router = APIRouter(prefix="/api/v1/crm", tags=["CRM & Admissions Engine V1"])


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

class CreateLeadRequest(BaseModel):
    first_name: str
    last_name: str
    email: str
    mobile: str
    channel: str = "WEBSITE"
    parent_mobile: Optional[str] = None
    aadhaar_number: Optional[str] = None
    notes: Optional[str] = None


class MergeLeadsRequest(BaseModel):
    primary_lead_id: str
    duplicate_lead_id: str
    reason: str


class AssignLeadRequest(BaseModel):
    lead_id: str
    counsellor_id: str


class ScheduleFollowupRequest(BaseModel):
    lead_id: str
    activity_type: str = "PHONE"
    scheduled_at: datetime
    notes: Optional[str] = None


class CreateCampaignRequest(BaseModel):
    campaign_name: str
    channel: str = "FACEBOOK"
    spend_amount: float = 0.0
    start_date: date


class SubmitApplicationRequest(BaseModel):
    lead_id: str
    applicant_name: str
    email: str
    mobile: str
    parent_name: str
    parent_mobile: str
    dob: date
    campus_id: Optional[str] = None
    course_id: Optional[str] = None
    class_id: Optional[str] = None
    quota_category: str = "GENERAL"


class UploadDocumentRequest(BaseModel):
    application_id: str
    document_type: str
    file_name: str
    storage_key: str


class ScheduleInterviewRequest(BaseModel):
    application_id: str
    interviewer_id: str
    interview_date: datetime


class EvaluateInterviewRequest(BaseModel):
    score: float
    remarks: str
    recommendation: str = "RECOMMENDED"


class CreateSeatMatrixRequest(BaseModel):
    campus_id: str
    course_id: str
    class_id: str
    quota_category: str = "GENERAL"
    total_seats: int = 60


class GenerateOfferRequest(BaseModel):
    application_id: str
    offered_class_id: str
    scholarship_discount: float = 0.0
    expiry_days: int = 15


class AcceptOfferRequest(BaseModel):
    accepted_by: str
    fee_paid_amount: float
    payment_reference: str


class ConfirmAdmissionRequest(BaseModel):
    application_id: str


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

# 1. LEADS & COUNSELLORS

@router.post("/leads", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_lead(
    payload: CreateLeadRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Counsellor", "Admissions Officer"]))
):
    svc = LeadService(uow)
    return svc.create_lead(
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=payload.email,
        mobile=payload.mobile,
        channel=payload.channel,
        parent_mobile=payload.parent_mobile,
        aadhaar_number=payload.aadhaar_number,
        notes=payload.notes
    )


@router.get("/leads", response_model=List[dict])
def list_leads(
    counsellor_id: Optional[str] = Query(None),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = LeadService(uow)
    return svc.list_leads(counsellor_id)


@router.get("/leads/duplicates", response_model=List[dict])
def detect_duplicates(
    mobile: Optional[str] = Query(None),
    email: Optional[str] = Query(None),
    aadhaar: Optional[str] = Query(None),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = LeadService(uow)
    return svc.detect_duplicates(mobile, email, aadhaar)


@router.post("/leads/merge", response_model=dict)
def merge_leads(
    payload: MergeLeadsRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Admissions Officer"]))
):
    svc = LeadService(uow)
    try:
        return svc.merge_leads(payload.primary_lead_id, payload.duplicate_lead_id, payload.reason)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/leads/assign", response_model=dict)
def assign_lead(
    payload: AssignLeadRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Admissions Officer"]))
):
    svc = CounsellorService(uow)
    try:
        return svc.assign_lead(payload.lead_id, payload.counsellor_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 2. FOLLOWUPS & CAMPAIGNS

@router.post("/followups", response_model=dict, status_code=status.HTTP_201_CREATED)
def schedule_followup(
    payload: ScheduleFollowupRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Counsellor", "Admissions Officer"]))
):
    svc = FollowupService(uow)
    return svc.schedule_followup(payload.lead_id, payload.activity_type, payload.scheduled_at, payload.notes)


@router.post("/campaigns", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_campaign(
    payload: CreateCampaignRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Admissions Officer"]))
):
    svc = CampaignService(uow)
    return svc.create_campaign(payload.campaign_name, payload.channel, payload.spend_amount, payload.start_date)


# 3. APPLICATIONS, DOCUMENTS, INTERVIEWS & SEAT MATRIX

@router.post("/applications", response_model=dict, status_code=status.HTTP_201_CREATED)
def submit_application(
    payload: SubmitApplicationRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ApplicationService(uow)
    return svc.submit_application(
        lead_id=payload.lead_id,
        applicant_name=payload.applicant_name,
        email=payload.email,
        mobile=payload.mobile,
        parent_name=payload.parent_name,
        parent_mobile=payload.parent_mobile,
        dob=payload.dob,
        campus_id=payload.campus_id,
        course_id=payload.course_id,
        class_id=payload.class_id,
        quota_category=payload.quota_category
    )


@router.post("/applications/documents", response_model=dict, status_code=status.HTTP_201_CREATED)
def upload_document(
    payload: UploadDocumentRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ApplicationService(uow)
    return svc.upload_document(payload.application_id, payload.document_type, payload.file_name, payload.storage_key)


@router.post("/interviews/schedule", response_model=dict, status_code=status.HTTP_201_CREATED)
def schedule_interview(
    payload: ScheduleInterviewRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Admissions Officer"]))
):
    svc = InterviewService(uow)
    return svc.schedule_interview(payload.application_id, payload.interviewer_id, payload.interview_date)


@router.post("/interviews/{id}/evaluate", response_model=dict)
def evaluate_interview(
    id: str,
    payload: EvaluateInterviewRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Admissions Officer"]))
):
    svc = InterviewService(uow)
    try:
        return svc.evaluate_interview(id, payload.score, payload.remarks, payload.recommendation)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/seat-matrix", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_seat_matrix(
    payload: CreateSeatMatrixRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Admissions Officer"]))
):
    svc = SeatMatrixService(uow)
    return svc.create_seat_matrix(payload.campus_id, payload.course_id, payload.class_id, payload.quota_category, payload.total_seats)


# 4. OFFERS & ADMISSION CONFIRMATION

@router.post("/offers/generate", response_model=dict, status_code=status.HTTP_201_CREATED)
def generate_offer(
    payload: GenerateOfferRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Admissions Officer", "Principal"]))
):
    svc = OfferService(uow)
    try:
        return svc.generate_offer(payload.application_id, payload.offered_class_id, payload.scholarship_discount, payload.expiry_days)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/offers/{id}/accept", response_model=dict)
def accept_offer(
    id: str,
    payload: AcceptOfferRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = OfferService(uow)
    try:
        return svc.accept_offer(id, payload.accepted_by, payload.fee_paid_amount, payload.payment_reference)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/admissions/confirm", response_model=dict)
def confirm_admission_and_provision(
    payload: ConfirmAdmissionRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Admissions Officer", "Principal"]))
):
    svc = StudentProvisioningService(uow)
    try:
        return svc.confirm_admission_and_provision(payload.application_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 5. PARENT PORTAL, ANALYTICS & AUDIT RECONCILIATION

@router.get("/portal/application-status/{id}", response_model=dict)
def get_parent_application_status(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ParentPortalCRMService(uow)
    try:
        return svc.get_parent_application_status(id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/analytics/dashboard", response_model=dict)
def get_analytics_dashboard(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Admissions Officer", "Principal", "Finance Manager"]))
):
    svc = AnalyticsService(uow)
    return svc.get_dashboard_analytics()


@router.get("/audit/reconciliation", response_model=dict)
def reconcile_admissions_audit(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Admissions Officer"]))
):
    svc = AuditReconciliationService(uow)
    return svc.reconcile_admissions_audit()
