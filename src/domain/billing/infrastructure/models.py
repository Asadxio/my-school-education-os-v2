from sqlalchemy import Column, String, Integer, JSON, DateTime, Boolean, ForeignKey, Numeric, Date
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base, GlobalScopeMixin
import uuid
from datetime import datetime, UTC

def _uuid():
    return str(uuid.uuid4())

class SubscriptionPlanDB(Base):
    __tablename__ = "billing_subscription_plans"
    
    id = Column(String, primary_key=True, default=_uuid)
    name = Column(String, nullable=False, unique=True)
    code = Column(String, nullable=False, unique=True) # Starter, Professional, Enterprise, Custom
    description = Column(String, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    versions = relationship("PlanVersionDB", back_populates="plan")

class PlanVersionDB(Base):
    __tablename__ = "billing_plan_versions"
    
    id = Column(String, primary_key=True, default=_uuid)
    plan_id = Column(String, ForeignKey("billing_subscription_plans.id"), nullable=False)
    version_number = Column(Integer, default=1, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    effective_from = Column(DateTime, nullable=False, default=lambda: datetime.now(UTC))
    effective_to = Column(DateTime, nullable=True)
    is_current = Column(Boolean, default=True, nullable=False)
    
    plan = relationship("SubscriptionPlanDB", back_populates="versions")
    features = relationship("PlanFeatureDB", back_populates="plan_version")
    limits = relationship("PlanLimitDB", back_populates="plan_version")
    pricings = relationship("PlanPricingDB", back_populates="plan_version")

class PlanFeatureDB(Base):
    __tablename__ = "billing_plan_features"
    
    id = Column(String, primary_key=True, default=_uuid)
    plan_version_id = Column(String, ForeignKey("billing_plan_versions.id"), nullable=False)
    feature_key = Column(String, nullable=False) # e.g. ai_insights, sms_notifications, portal_branding
    is_enabled = Column(Boolean, default=True, nullable=False)

    plan_version = relationship("PlanVersionDB", back_populates="features")

class PlanLimitDB(Base):
    __tablename__ = "billing_plan_limits"
    
    id = Column(String, primary_key=True, default=_uuid)
    plan_version_id = Column(String, ForeignKey("billing_plan_versions.id"), nullable=False)
    limit_key = Column(String, nullable=False) # max_students, max_teachers, max_storage_gb, max_api_calls_monthly
    limit_value = Column(Integer, nullable=False) # -1 for unlimited

    plan_version = relationship("PlanVersionDB", back_populates="limits")

class PlanPricingDB(Base):
    __tablename__ = "billing_plan_pricings"
    
    id = Column(String, primary_key=True, default=_uuid)
    plan_version_id = Column(String, ForeignKey("billing_plan_versions.id"), nullable=False)
    currency = Column(String(3), nullable=False) # USD, INR, EUR
    region = Column(String, nullable=False) # US, IN, EU, Global
    amount = Column(Numeric(12, 2), nullable=False)
    billing_interval = Column(String(10), nullable=False) # month, year
    is_seat_based = Column(Boolean, default=False, nullable=False)
    seat_price = Column(Numeric(12, 2), default=0.0, nullable=False)

    plan_version = relationship("PlanVersionDB", back_populates="pricings")

class CouponDB(Base):
    __tablename__ = "billing_coupons"
    
    id = Column(String, primary_key=True, default=_uuid)
    code = Column(String, unique=True, nullable=False)
    discount_type = Column(String, nullable=False) # percentage, flat
    discount_value = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(3), nullable=True)
    expires_at = Column(DateTime, nullable=True)
    max_redemptions = Column(Integer, nullable=True)
    redemptions_count = Column(Integer, default=0, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

class PromotionDB(Base):
    __tablename__ = "billing_promotions"
    
    id = Column(String, primary_key=True, default=_uuid)
    name = Column(String, nullable=False)
    discount_percentage = Column(Numeric(5, 2), nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

class TaxRuleDB(Base):
    __tablename__ = "billing_tax_rules"
    
    id = Column(String, primary_key=True, default=_uuid)
    country = Column(String, nullable=False)
    state = Column(String, nullable=True)
    tax_name = Column(String, nullable=False) # GST, VAT, Sales Tax
    tax_rate_percentage = Column(Numeric(5, 2), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

class TenantSubscriptionDB(Base):
    __tablename__ = "billing_tenant_subscriptions"
    
    id = Column(String, primary_key=True, default=_uuid)
    tenant_id = Column(String, unique=True, nullable=False, index=True)
    plan_version_id = Column(String, ForeignKey("billing_plan_versions.id"), nullable=False)
    pricing_id = Column(String, ForeignKey("billing_plan_pricings.id"), nullable=False)
    status = Column(String, nullable=False, default="TRIAL") # TRIAL, ACTIVE, EXPIRED, SUSPENDED, CANCELLED, GRACE_PERIOD
    trial_start_date = Column(DateTime, nullable=False)
    trial_end_date = Column(DateTime, nullable=False)
    current_period_start = Column(DateTime, nullable=True)
    current_period_end = Column(DateTime, nullable=True)
    grace_period_ends_at = Column(DateTime, nullable=True)
    quantity = Column(Integer, default=1, nullable=False) # number of seats/students
    payment_provider = Column(String, nullable=True) # stripe, razorpay, manual
    provider_subscription_id = Column(String, nullable=True)
    provider_customer_id = Column(String, nullable=True)
    max_student_licenses = Column(Integer, nullable=True)
    max_staff_licenses = Column(Integer, nullable=True)
    max_storage_gb = Column(Integer, nullable=True)
    max_api_calls_monthly = Column(Integer, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    suspended_at = Column(DateTime, nullable=True)

class SaaSInvoiceDB(Base):
    __tablename__ = "billing_saas_invoices"
    
    id = Column(String, primary_key=True, default=_uuid)
    invoice_number = Column(String, unique=True, nullable=False)
    tenant_id = Column(String, nullable=False, index=True)
    status = Column(String, nullable=False, default="DRAFT") # DRAFT, UNPAID, PAID, OVERDUE, VOID
    subtotal = Column(Numeric(12, 2), nullable=False)
    discount_amount = Column(Numeric(12, 2), default=0.0, nullable=False)
    tax_amount = Column(Numeric(12, 2), default=0.0, nullable=False)
    total_amount = Column(Numeric(12, 2), nullable=False)
    currency = Column(String(3), nullable=False)
    billing_period_start = Column(DateTime, nullable=False)
    billing_period_end = Column(DateTime, nullable=False)
    due_date = Column(DateTime, nullable=False)
    paid_at = Column(DateTime, nullable=True)
    pdf_url = Column(String, nullable=True)
    payment_provider = Column(String, nullable=True)
    provider_invoice_id = Column(String, nullable=True)

class SaaSCreditNoteDB(Base):
    __tablename__ = "billing_credit_notes"
    
    id = Column(String, primary_key=True, default=_uuid)
    credit_note_number = Column(String, unique=True, nullable=False)
    invoice_id = Column(String, ForeignKey("billing_saas_invoices.id"), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    reason = Column(String, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

class SaaSDebitNoteDB(Base):
    __tablename__ = "billing_debit_notes"
    
    id = Column(String, primary_key=True, default=_uuid)
    debit_note_number = Column(String, unique=True, nullable=False)
    invoice_id = Column(String, ForeignKey("billing_saas_invoices.id"), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    reason = Column(String, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

class SaaSRefundDB(Base):
    __tablename__ = "billing_refunds"
    
    id = Column(String, primary_key=True, default=_uuid)
    refund_number = Column(String, unique=True, nullable=False)
    invoice_id = Column(String, ForeignKey("billing_saas_invoices.id"), nullable=False)
    amount = Column(Numeric(12, 2), nullable=False)
    status = Column(String, nullable=False, default="PENDING") # PENDING, SUCCESS, FAILED
    error_message = Column(String, nullable=True)
    provider_refund_id = Column(String, nullable=True)
    retry_count = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)

class SaaSWebhookEventDB(GlobalScopeMixin, Base):
    __tablename__ = "billing_webhook_events"
    
    id = Column(String, primary_key=True, default=_uuid)
    provider = Column(String, nullable=False)
    event_id = Column(String, unique=True, nullable=False)
    event_type = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    status = Column(String, nullable=False, default="PENDING") # PENDING, PROCESSED, FAILED
    error_message = Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)
    processed_at = Column(DateTime, nullable=True)
