"""
Phase 3.3 — Milestone 6: Finance & Fee Engine Hardening
REST API Router (/api/v1/finance/v3)

Enforces:
  - RBAC authorization via require_role
  - Tenant resolution exclusively from JWT / TenantContext (no tenant_id in payload)
  - Full OpenAPI documentation and schemas
  - Exception handling returning 400, 404, 409 Conflict
"""

from datetime import date
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext
from src.shared.unit_of_work import UnitOfWork

from src.domain.finance.application.hardening_service import (
    FeeInvoiceService, FeePaymentService, FeeRefundService,
    ScholarshipService, FeeInstallmentService, LateFeeService,
    FeeLedgerService, FeeAssignmentService, FeeAnalyticsService,
    ParentPortalService
)

router = APIRouter(prefix="/api/v1/finance/v3", tags=["Finance Engine Hardening V3"])


def get_uow() -> UnitOfWork:
    return UnitOfWork()


def get_authenticated_claims(claims: dict = Depends(require_auth)) -> dict:
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    if tenant_id:
        TenantContext.set_tenant_id(tenant_id)
    return claims


# ── PYDANTIC SCHEMAS ──────────────────────────────────────────────────────────

class InvoiceItemInput(BaseModel):
    description: str
    fee_category_id: Optional[str] = None
    quantity: float = 1.0
    unit_amount: float


class GenerateInvoiceRequest(BaseModel):
    student_id: str
    fee_plan_id: Optional[str] = None
    installment_id: Optional[str] = None
    academic_year_id: Optional[str] = None
    due_date: Optional[date] = None
    custom_items: Optional[List[InvoiceItemInput]] = None
    notes: Optional[str] = None


class CancelInvoiceRequest(BaseModel):
    reason: str


class PostPaymentRequest(BaseModel):
    amount: float
    payment_mode: str
    transaction_reference: Optional[str] = None
    notes: Optional[str] = None
    is_advance: bool = False


class InitiateRefundRequest(BaseModel):
    invoice_id: str
    refund_amount: float
    reason: str
    payment_id: Optional[str] = None


class CreateScholarshipRequest(BaseModel):
    name: str
    scholarship_type: str
    discount_type: str
    discount_value: float
    max_discount_cap: Optional[float] = None
    applicable_fee_category_id: Optional[str] = None
    academic_year_id: Optional[str] = None
    description: Optional[str] = None


class AssignScholarshipRequest(BaseModel):
    scholarship_id: str
    academic_year_id: Optional[str] = None
    notes: Optional[str] = None


class GenerateInstallmentsRequest(BaseModel):
    frequency: str
    total_amount: float
    start_date: date
    academic_year_id: Optional[str] = None


class LateFeeRuleRequest(BaseModel):
    fee_plan_id: str
    grace_period_days: int = 0
    penalty_type: str = "FIXED"
    penalty_amount: float = 0.0
    penalty_percentage: float = 0.0
    max_penalty_cap: Optional[float] = None
    description: Optional[str] = None


class CreateFeeAssignmentRequest(BaseModel):
    fee_plan_id: str
    scope: str
    scope_id: str
    academic_year_id: Optional[str] = None
    notes: Optional[str] = None


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

# 1. FEE INVOICES

@router.post("/invoices", response_model=dict, status_code=status.HTTP_201_CREATED)
def generate_invoice(
    payload: GenerateInvoiceRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = FeeInvoiceService(uow)
    try:
        items = [i.model_dump() for i in payload.custom_items] if payload.custom_items else None
        return svc.generate_invoice(
            student_id=payload.student_id,
            fee_plan_id=payload.fee_plan_id,
            installment_id=payload.installment_id,
            academic_year_id=payload.academic_year_id,
            due_date=payload.due_date,
            custom_items=items,
            notes=payload.notes
        )
    except RuntimeError as e:
        if "LOCK_CONTENTION" in str(e):
            raise HTTPException(status_code=409, detail="Concurrent invoice creation in progress for this student. Please retry.")
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/invoices/search", response_model=dict)
def search_invoices(
    q: Optional[str] = None,
    status_filter: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = FeeInvoiceService(uow)
    items, total = svc.search_invoices(q=q, status=status_filter, skip=skip, limit=limit)
    return {
        "items": items,
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get("/invoices/{invoice_id}", response_model=dict)
def get_invoice(
    invoice_id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin", "student", "parent"]))
):
    svc = FeeInvoiceService(uow)
    inv = svc.get_invoice(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return inv


@router.get("/invoices", response_model=List[dict])
def list_invoices(
    student_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = FeeInvoiceService(uow)
    return svc.list_invoices(student_id=student_id, status=status_filter, skip=skip, limit=limit)


@router.post("/invoices/{invoice_id}/cancel", response_model=dict)
def cancel_invoice(
    invoice_id: str,
    payload: CancelInvoiceRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "admin"]))
):
    svc = FeeInvoiceService(uow)
    try:
        return svc.cancel_invoice(invoice_id, payload.reason)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 2. PAYMENTS

@router.post("/invoices/{invoice_id}/payments", response_model=dict, status_code=status.HTTP_201_CREATED)
def post_payment(
    invoice_id: str,
    payload: PostPaymentRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = FeePaymentService(uow)
    try:
        return svc.post_payment(
            invoice_id=invoice_id,
            amount=payload.amount,
            payment_mode=payload.payment_mode,
            transaction_reference=payload.transaction_reference,
            notes=payload.notes,
            is_advance=payload.is_advance
        )
    except RuntimeError as e:
        if "LOCK_CONTENTION" in str(e):
            raise HTTPException(status_code=409, detail="Concurrent payment operation on this invoice. Retry shortly.")
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/payments", response_model=List[dict])
def list_payments(
    invoice_id: Optional[str] = None,
    student_id: Optional[str] = None,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = FeePaymentService(uow)
    return svc.list_payments(invoice_id=invoice_id, student_id=student_id)


# 3. REFUNDS

@router.post("/refunds", response_model=dict, status_code=status.HTTP_201_CREATED)
def initiate_refund(
    payload: InitiateRefundRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = FeeRefundService(uow)
    try:
        return svc.initiate_refund(
            invoice_id=payload.invoice_id,
            refund_amount=payload.refund_amount,
            reason=payload.reason,
            payment_id=payload.payment_id
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/refunds/{refund_id}/approve", response_model=dict)
def approve_refund(
    refund_id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "admin"]))
):
    svc = FeeRefundService(uow)
    try:
        return svc.approve_refund(refund_id)
    except RuntimeError as e:
        if "LOCK_CONTENTION" in str(e):
            raise HTTPException(status_code=409, detail="Concurrent refund operation in progress.")
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/refunds/{refund_id}/complete", response_model=dict)
def complete_refund(
    refund_id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "admin"]))
):
    svc = FeeRefundService(uow)
    try:
        return svc.complete_refund(refund_id)
    except RuntimeError as e:
        if "LOCK_CONTENTION" in str(e):
            raise HTTPException(status_code=409, detail="Concurrent refund operation in progress.")
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 4. SCHOLARSHIPS

@router.post("/scholarships", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_scholarship(
    payload: CreateScholarshipRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "admin"]))
):
    svc = ScholarshipService(uow)
    try:
        return svc.create_scholarship(
            name=payload.name,
            scholarship_type=payload.scholarship_type,
            discount_type=payload.discount_type,
            discount_value=payload.discount_value,
            max_discount_cap=payload.max_discount_cap,
            applicable_fee_category_id=payload.applicable_fee_category_id,
            academic_year_id=payload.academic_year_id,
            description=payload.description
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/scholarships", response_model=List[dict])
def list_scholarships(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = ScholarshipService(uow)
    return svc.list_scholarships()


@router.post("/students/{student_id}/scholarships/assign", response_model=dict, status_code=status.HTTP_201_CREATED)
def assign_scholarship(
    student_id: str,
    payload: AssignScholarshipRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "admin"]))
):
    svc = ScholarshipService(uow)
    return svc.assign_to_student(student_id, payload.scholarship_id, payload.academic_year_id, payload.notes)


@router.get("/students/{student_id}/scholarships", response_model=List[dict])
def get_student_scholarships(
    student_id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin", "student", "parent"]))
):
    svc = ScholarshipService(uow)
    return svc.list_student_scholarships(student_id)


# 5. INSTALLMENTS

@router.post("/fee-plans/{fee_plan_id}/installments", response_model=List[dict], status_code=status.HTTP_201_CREATED)
def generate_installments(
    fee_plan_id: str,
    payload: GenerateInstallmentsRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "admin"]))
):
    svc = FeeInstallmentService(uow)
    try:
        from decimal import Decimal
        return svc.generate_schedule(
            fee_plan_id=fee_plan_id,
            frequency=payload.frequency,
            total_amount=Decimal(str(payload.total_amount)),
            start_date=payload.start_date,
            academic_year_id=payload.academic_year_id
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/fee-plans/{fee_plan_id}/installments", response_model=List[dict])
def list_installments(
    fee_plan_id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = FeeInstallmentService(uow)
    return svc.list_installments(fee_plan_id)


# 6. LATE FEE RULES

@router.post("/late-fee-rules", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_late_fee_rule(
    payload: LateFeeRuleRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "admin"]))
):
    svc = LateFeeService(uow)
    return svc.create_or_update_rule(
        fee_plan_id=payload.fee_plan_id,
        grace_period_days=payload.grace_period_days,
        penalty_type=payload.penalty_type,
        penalty_amount=payload.penalty_amount,
        penalty_percentage=payload.penalty_percentage,
        max_penalty_cap=payload.max_penalty_cap,
        description=payload.description
    )


# 7. FEE ASSIGNMENTS

@router.post("/assignments", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_fee_assignment(
    payload: CreateFeeAssignmentRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "admin"]))
):
    svc = FeeAssignmentService(uow)
    try:
        return svc.assign_fee_plan(
            fee_plan_id=payload.fee_plan_id,
            scope=payload.scope,
            scope_id=payload.scope_id,
            academic_year_id=payload.academic_year_id,
            notes=payload.notes
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 8. LEDGER

@router.get("/ledger", response_model=List[dict])
def list_ledger_entries(
    student_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = FeeLedgerService(uow)
    return svc.list_entries(student_id=student_id, skip=skip, limit=limit)


@router.get("/ledger/balance", response_model=dict)
def verify_ledger_balance(
    student_id: Optional[str] = None,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = FeeLedgerService(uow)
    total_dr, total_cr, is_balanced = svc.verify_ledger_balance(student_id=student_id)
    return {
        "total_debits": float(total_dr),
        "total_credits": float(total_cr),
        "is_balanced": is_balanced
    }


@router.get("/ledger/audit-reconciliation", response_model=dict)
def audit_reconciliation(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "admin"]))
):
    svc = FeeLedgerService(uow)
    return svc.audit_reconciliation()


# 9. ANALYTICS

@router.get("/analytics/dashboard", response_model=dict)
def get_analytics_dashboard(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = FeeAnalyticsService(uow)
    return svc.get_dashboard_metrics()


@router.get("/analytics/daily", response_model=dict)
def get_daily_analytics(
    target_date: Optional[date] = None,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = FeeAnalyticsService(uow)
    val = svc.get_daily_collection(target_date)
    return {"date": (target_date or date.today()).isoformat(), "daily_collection": val}


@router.get("/analytics/monthly", response_model=dict)
def get_monthly_analytics(
    year: int = Query(..., ge=2020, le=2050),
    month: int = Query(..., ge=1, le=12),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin"]))
):
    svc = FeeAnalyticsService(uow)
    val = svc.get_monthly_collection(year, month)
    return {"year": year, "month": month, "monthly_collection": val}


# 10. PARENT PORTAL

@router.get("/portal/student/{student_id}", response_model=dict)
def get_parent_portal_data(
    student_id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["finance_admin", "accountant", "admin", "student", "parent"]))
):
    svc = ParentPortalService(uow)
    return svc.get_student_portal_data(student_id)
