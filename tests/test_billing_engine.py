import pytest
import asyncio
import json
from datetime import datetime, UTC
from decimal import Decimal
from unittest.mock import AsyncMock, patch
from sqlalchemy import text
from sqlalchemy.orm import Session

from src.shared.events.outbox import SessionLocal
from src.shared.auth.tenant import TenantContext
from src.domain.billing.infrastructure.models import (
    SubscriptionPlanDB, PlanVersionDB, PlanFeatureDB, PlanLimitDB, PlanPricingDB, CouponDB, PromotionDB, TaxRuleDB,
    TenantSubscriptionDB, SaaSInvoiceDB, SaaSCreditNoteDB, SaaSWebhookEventDB
)
from src.domain.billing.presentation.pricing_engine import PricingEngine
from src.domain.billing.presentation.state_machine import SubscriptionStateMachine, SubscriptionStateError
from src.domain.billing.presentation.usage_validator import UsageValidator, SubscriptionLimitError
from src.domain.billing.presentation.event_queue import get_event_queue, AsyncioQueue
from src.domain.billing.presentation.webhook_pipeline import WebhookPipeline

from src.domain.students.infrastructure.models import StudentDB
from src.domain.hr.infrastructure.models import EmployeeModel

@pytest.fixture
def db():
    session = SessionLocal()
    try:
        # Clear out existing billing catalog and states before each test runs
        session.execute(text("DELETE FROM billing_webhook_events"))
        session.execute(text("DELETE FROM billing_credit_notes"))
        session.execute(text("DELETE FROM billing_saas_invoices"))
        session.execute(text("DELETE FROM billing_tenant_subscriptions"))
        session.execute(text("DELETE FROM billing_plan_pricings"))
        session.execute(text("DELETE FROM billing_plan_limits"))
        session.execute(text("DELETE FROM billing_plan_features"))
        session.execute(text("DELETE FROM billing_plan_versions"))
        session.execute(text("DELETE FROM billing_subscription_plans"))
        session.execute(text("DELETE FROM billing_coupons"))
        session.execute(text("DELETE FROM billing_promotions"))
        session.execute(text("DELETE FROM billing_tax_rules"))
        session.execute(text("DELETE FROM students_enrollment"))
        session.commit()
        yield session
    finally:
        session.close()

# ── 1. PRICING ENGINE TESTS (DECIMAL PRECISION) ──

def test_pricing_engine_math():
    # Test flat plan price
    res1 = PricingEngine.calculate_pricing(
        base_price=Decimal("49.00"),
        is_seat_based=False,
        seat_price=Decimal("0.00"),
        quantity=1
    )
    assert res1["subtotal"] == Decimal("49.00")
    assert res1["discount_amount"] == Decimal("0.00")
    assert res1["tax_amount"] == Decimal("0.00")
    assert res1["total_amount"] == Decimal("49.00")

    # Test seat-based scaling pricing
    res2 = PricingEngine.calculate_pricing(
        base_price=Decimal("49.00"),
        is_seat_based=True,
        seat_price=Decimal("2.50"),
        quantity=10
    )
    assert res2["subtotal"] == Decimal("74.00") # 49 + 2.5 * 10 = 74

    # Test coupon discount flat
    res3 = PricingEngine.calculate_pricing(
        base_price=Decimal("100.00"),
        is_seat_based=False,
        seat_price=Decimal("0.00"),
        quantity=1,
        coupon_type="flat",
        coupon_value=Decimal("15.00")
    )
    assert res3["subtotal"] == Decimal("100.00")
    assert res3["discount_amount"] == Decimal("15.00")
    assert res3["total_amount"] == Decimal("85.00")

    # Test coupon discount percentage + tax GST (18%)
    res4 = PricingEngine.calculate_pricing(
        base_price=Decimal("100.00"),
        is_seat_based=False,
        seat_price=Decimal("0.00"),
        quantity=1,
        coupon_type="percentage",
        coupon_value=Decimal("10.00"),
        tax_percentage=Decimal("18.00")
    )
    # subtotal = 100
    # discount = 10% of 100 = 10
    # taxable = 90
    # tax = 18% of 90 = 16.2
    # total = 90 + 16.2 = 106.2
    assert res4["discount_amount"] == Decimal("10.00")
    assert res4["tax_amount"] == Decimal("16.20")
    assert res4["total_amount"] == Decimal("106.20")

# ── 2. STATE MACHINE TRANSITIONS ──

def test_subscription_state_machine():
    sub = TenantSubscriptionDB(status="TRIAL", tenant_id="test_tenant")

    # Legal trial transition
    SubscriptionStateMachine.transition_to(sub, "ACTIVE")
    assert sub.status == "ACTIVE"

    # Legal active transition
    SubscriptionStateMachine.transition_to(sub, "GRACE_PERIOD")
    assert sub.status == "GRACE_PERIOD"

    # Illegal transition
    with pytest.raises(SubscriptionStateError):
        # Grace period cannot transition directly to TRIAL
        SubscriptionStateMachine.transition_to(sub, "TRIAL")

# ── 3. INTERCHANGEABLE QUEUE ──

@pytest.mark.anyio
async def test_event_queue_publish_subscribe():
    q = get_event_queue("asyncio")
    assert isinstance(q, AsyncioQueue)

    received_events = []
    async def handler(payload):
        received_events.append(payload)

    await q.subscribe("test_topic", handler)
    await q.start()

    await q.publish("test_topic", {"id": "evt_123", "message": "hello"})
    
    # Wait briefly for worker queue loop to dispatch
    await asyncio.sleep(0.1)
    
    assert len(received_events) == 1
    assert received_events[0]["id"] == "evt_123"
    await q.stop()

# ── 4. USAGE & FEATURE LICENSING VALIDATION ──

def test_usage_and_license_validator(db: Session):
    tenant_id = "test_school_a"
    TenantContext.set_tenant_id(tenant_id)
    
    # Seed pricing catalog
    plan = SubscriptionPlanDB(name="Starter Plan", code="STARTER")
    db.add(plan)
    db.commit()

    version = PlanVersionDB(plan_id=plan.id, version_number=1, is_active=True)
    db.add(version)
    db.commit()

    # Set student count limit to 2
    limit = PlanLimitDB(plan_version_id=version.id, limit_key="max_students", limit_value=2)
    db.add(limit)
    
    # Enable sms_notifications feature
    feature = PlanFeatureDB(plan_version_id=version.id, feature_key="sms_notifications", is_enabled=True)
    db.add(feature)
    
    # Create subscription
    sub = TenantSubscriptionDB(
        tenant_id=tenant_id,
        plan_version_id=version.id,
        pricing_id="pricing_id_mock",
        status="ACTIVE",
        trial_start_date=datetime.now(UTC),
        trial_end_date=datetime.now(UTC)
    )
    db.add(sub)
    db.commit()

    # 1. Feature Licensing verification
    # Allowed feature
    UsageValidator.validate_license(db, tenant_id, "sms_notifications")
    
    # Locked feature should throw SubscriptionLimitError
    with pytest.raises(SubscriptionLimitError):
        UsageValidator.validate_license(db, tenant_id, "ai_insights")

    # 2. Student Limit validation
    # Current student count: 0 (limit: 2) -> should pass
    UsageValidator.validate_limit(db, tenant_id, "max_students", 1)

    # Seed 2 students
    st1 = StudentDB(id="st_1", tenant_id=tenant_id, first_name="A", last_name="B", gender="M")
    st2 = StudentDB(id="st_2", tenant_id=tenant_id, first_name="C", last_name="D", gender="F")
    db.add(st1)
    db.add(st2)
    db.commit()

    # Current student count: 2 (limit: 2) -> adding 1 more should throw LimitError
    with pytest.raises(SubscriptionLimitError):
        UsageValidator.validate_limit(db, tenant_id, "max_students", 1)

# ── 5. EVENT-DRIVEN WEBHOOK PIPELINE ──

@pytest.mark.anyio
async def test_webhook_event_pipeline(db: Session):
    tenant_id = "test_school_b"
    TenantContext.set_tenant_id(tenant_id)
    
    plan = SubscriptionPlanDB(name="Starter Plan 2", code="STARTER2")
    db.add(plan)
    db.commit()

    version = PlanVersionDB(plan_id=plan.id, version_number=1, is_active=True)
    db.add(version)
    db.commit()

    sub = TenantSubscriptionDB(
        tenant_id=tenant_id,
        plan_version_id=version.id,
        pricing_id="mock_pricing",
        status="ACTIVE",
        trial_start_date=datetime.now(UTC),
        trial_end_date=datetime.now(UTC),
        current_period_start=datetime.now(UTC),
        current_period_end=datetime.now(UTC)
    )
    db.add(sub)
    db.commit()

    # Start Webhook processing pipeline background loop
    pipeline = WebhookPipeline("asyncio")
    await pipeline.start()

    # Simulated signature verified webhook payload
    raw_payload = json.dumps({
        "id": "evt_test_webhook_123",
        "type": "subscription.payment_failed",
        "tenant_id": tenant_id
    }).encode("utf-8")

    # Ingest event through controllers (Mocks signature as valid)
    with patch("src.domain.billing.presentation.payment_provider.StripePaymentProvider.verify_webhook_signature", return_value=True):
        ingested = await pipeline.ingest_webhook(
            db=db,
            provider="stripe",
            event_id="evt_test_webhook_123",
            event_type="subscription.payment_failed",
            raw_payload=raw_payload,
            signature="mock_signature",
            secret="webhook_secret_key"
        )
        assert ingested is True

    # Allow worker thread to process event
    await asyncio.sleep(0.5)

    # Verify transition happened in DB: ACTIVE -> GRACE_PERIOD
    db.expire_all()
    sub_updated = db.query(TenantSubscriptionDB).filter_by(tenant_id=tenant_id).execution_options(include_deleted=True).first()
    assert sub_updated.status == "GRACE_PERIOD"
    assert sub_updated.grace_period_ends_at is not None

    await pipeline.stop()
