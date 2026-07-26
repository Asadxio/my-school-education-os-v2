import logging
import uuid
from decimal import Decimal
from datetime import datetime, UTC
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func

from src.shared.events.outbox import SessionLocal
from src.shared.auth.dependencies import require_role
from src.domain.billing.infrastructure.models import TenantSubscriptionDB, SaaSInvoiceDB, SaaSRefundDB, CouponDB, PlanPricingDB, PlanVersionDB, SubscriptionPlanDB
from src.domain.billing.presentation.payment_provider import RefundEngine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/billing/admin", tags=["billing-admin"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ── Pydantic Schemas ────────────────────────────────────────────────────────
class RefundRequest(BaseModel):
    invoice_id: str
    amount: float
    payment_provider: str
    provider_payment_id: str

class CouponCreateRequest(BaseModel):
    code: str
    discount_type: str # percentage, flat
    discount_value: float
    currency: Optional[str] = "USD"
    max_redemptions: Optional[int] = None

class CustomPlanRequest(BaseModel):
    tenant_id: str
    name: str
    code: str
    price: float
    max_students: int
    max_teachers: int
    max_storage_gb: int
    currency: str = "USD"
    region: str = "US"
    interval: str = "month"

# ── Endpoints ───────────────────────────────────────────────────────────────

@router.get("/dashboard", status_code=status.HTTP_200_OK)
async def get_dashboard_metrics(
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["Super Admin"]))
):
    """
    Calculate platform metrics (MRR, ARR, active trials, expired plans, failed payments).
    """
    # 1. Active and Trial counts
    active_count = db.query(func.count(TenantSubscriptionDB.id)).filter_by(status="ACTIVE").scalar() or 0
    trial_count = db.query(func.count(TenantSubscriptionDB.id)).filter_by(status="TRIAL").scalar() or 0
    expired_count = db.query(func.count(TenantSubscriptionDB.id)).filter_by(status="EXPIRED").scalar() or 0
    failed_payments_count = db.query(func.count(SaaSInvoiceDB.id)).filter_by(status="UNPAID").scalar() or 0

    # 2. MRR / ARR calculation based on active subscription pricing amounts
    active_subs = db.query(TenantSubscriptionDB).filter_by(status="ACTIVE").execution_options(include_deleted=True).all()
    mrr = Decimal("0.00")
    
    for sub in active_subs:
        pricing = db.query(PlanPricingDB).filter_by(id=sub.pricing_id).execution_options(include_deleted=True).first()
        if pricing:
            amount = pricing.amount
            if pricing.is_seat_based:
                amount += pricing.seat_price * sub.quantity
                
            if pricing.billing_interval == "month":
                mrr += amount
            elif pricing.billing_interval == "year":
                mrr += amount / Decimal("12")

    arr = mrr * Decimal("12")

    return {
        "mrr": float(mrr),
        "arr": float(arr),
        "active_subscriptions": active_count,
        "active_trials": trial_count,
        "expired_subscriptions": expired_count,
        "failed_payments": failed_payments_count
    }

@router.post("/refund", status_code=status.HTTP_200_OK)
async def trigger_refund(
    payload: RefundRequest,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["Super Admin"]))
):
    """Trigger refund through RefundEngine."""
    refund_record = await RefundEngine.initiate_refund(
        db=db,
        invoice_id=payload.invoice_id,
        amount=Decimal(str(payload.amount)),
        provider_name=payload.payment_provider,
        provider_payment_id=payload.provider_payment_id
    )

    if refund_record.status == "FAILED":
        raise HTTPException(status_code=400, detail=f"Refund failed: {refund_record.error_message}")

    return {
        "refund_number": refund_record.refund_number,
        "status": refund_record.status,
        "provider_refund_id": refund_record.provider_refund_id
    }

@router.post("/coupon", status_code=status.HTTP_201_CREATED)
async def create_coupon(
    payload: CouponCreateRequest,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["Super Admin"]))
):
    """Create coupon codes."""
    existing = db.query(CouponDB).filter_by(code=payload.code).first()
    if existing:
        raise HTTPException(status_code=400, detail="Coupon code already exists.")

    new_coupon = CouponDB(
        code=payload.code,
        discount_type=payload.discount_type,
        discount_value=Decimal(str(payload.discount_value)),
        currency=payload.currency,
        max_redemptions=payload.max_redemptions
    )
    db.add(new_coupon)
    db.commit()
    db.refresh(new_coupon)

    return {"code": new_coupon.code, "discount_type": new_coupon.discount_type}

@router.post("/custom-plan", status_code=status.HTTP_201_CREATED)
async def create_custom_plan(
    payload: CustomPlanRequest,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["Super Admin"]))
):
    """Dynamically configure and associate a custom plan version to a tenant."""
    # 1. Create global custom SubscriptionPlan if not exists
    plan = db.query(SubscriptionPlanDB).filter_by(code=payload.code).execution_options(include_deleted=True).first()
    if not plan:
        plan = SubscriptionPlanDB(
            name=payload.name,
            code=payload.code,
            description=f"Custom configuration for tenant {payload.tenant_id}"
        )
        db.add(plan)
        db.commit()
        db.refresh(plan)

    # 2. Create PlanVersion
    version = PlanVersionDB(plan_id=plan.id, version_number=1, is_active=True)
    db.add(version)
    db.commit()
    db.refresh(version)

    # 3. Create Limits
    limits = [
        PlanLimitDB(plan_version_id=version.id, limit_key="max_students", limit_value=payload.max_students),
        PlanLimitDB(plan_version_id=version.id, limit_key="max_teachers", limit_value=payload.max_teachers),
        PlanLimitDB(plan_version_id=version.id, limit_key="max_storage_gb", limit_value=payload.max_storage_gb)
    ]
    for limit in limits:
        db.add(limit)

    # 4. Create Pricing
    pricing = PlanPricingDB(
        plan_version_id=version.id,
        currency=payload.currency,
        region=payload.region,
        amount=Decimal(str(payload.price)),
        billing_interval=payload.interval
    )
    db.add(pricing)
    db.commit()

    return {"plan_code": plan.code, "plan_version_id": version.id}
