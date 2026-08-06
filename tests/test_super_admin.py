import pytest
from datetime import datetime, timedelta, UTC
from decimal import Decimal
import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.main import app
from src.shared.events.outbox import SessionLocal
from src.domain.super_admin.infrastructure.models import TenantRegistryDB, ImpersonationSessionDB, TenantFeatureOverrideDB, ScheduledBroadcastDB
from src.domain.super_admin.presentation.tenant_state_machine import TenantStateMachine, TenantStateError
from src.domain.super_admin.presentation.feature_manager import FeatureManager
from src.domain.super_admin.presentation.impersonation import ImpersonationManager, ImpersonationSessionDB
from src.domain.billing.infrastructure.models import SubscriptionPlanDB, PlanVersionDB, PlanFeatureDB, TenantSubscriptionDB, PlanPricingDB
from src.domain.onboarding.infrastructure.models import PlatformSettingDB
from src.shared.events.audit import AuditLog

@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ── 1. Tenant State Machine Tests ───────────────────────────────────────────
def test_tenant_state_machine_transitions(db_session: Session):
    tenant = TenantRegistryDB(
        tenant_id="state_test_school",
        slug="state-test-school",
        display_name="State Test School",
        legal_name="State Test School",
        status="ACTIVE"  # Start from ACTIVE — a valid state in the new machine
    )
    db_session.add(tenant)
    db_session.commit()

    # Valid transitions from ACTIVE
    assert TenantStateMachine.transition_to(tenant, "SUSPENDED") == "SUSPENDED"
    assert TenantStateMachine.transition_to(tenant, "ACTIVE") == "ACTIVE"
    assert TenantStateMachine.transition_to(tenant, "GRACE_PERIOD") == "GRACE_PERIOD"
    assert TenantStateMachine.transition_to(tenant, "EXPIRED") == "EXPIRED"
    assert TenantStateMachine.transition_to(tenant, "ARCHIVED") == "ARCHIVED"

    # Illegal transition: ARCHIVED -> SUSPENDED is not allowed
    with pytest.raises(TenantStateError):
        TenantStateMachine.transition_to(tenant, "SUSPENDED")  # ARCHIVED -> SUSPENDED is illegal

    # Clean up
    db_session.delete(tenant)
    db_session.commit()

# ── 2. Feature Override Precedence Tests ────────────────────────────────────
def test_feature_override_precedence(db_session: Session):
    tenant_id = "feature_precedence_school"
    feature_key = "ai_insights"
    now = datetime.now(UTC).replace(tzinfo=None)

    # Clean prior test state
    db_session.query(PlatformSettingDB).filter_by(key=f"default_feature_{feature_key}").delete()
    db_session.query(TenantSubscriptionDB).filter_by(tenant_id=tenant_id).delete()
    db_session.query(TenantFeatureOverrideDB).filter_by(tenant_id=tenant_id, feature_key=feature_key).delete()
    db_session.commit()

    # Level 1: Platform Default = False
    assert FeatureManager.resolve_feature(db_session, tenant_id, feature_key) is False

    # Let's toggle Platform Default = True
    platform_setting = PlatformSettingDB(key=f"default_feature_{feature_key}", value="true")
    db_session.add(platform_setting)
    db_session.commit()
    assert FeatureManager.resolve_feature(db_session, tenant_id, feature_key) is True

    # Level 2: Subscription Plan Default = False (Should override Platform Default)
    plan = SubscriptionPlanDB(code="PREP", name="Prep Plan")
    db_session.add(plan)
    db_session.commit()

    version = PlanVersionDB(plan_id=plan.id, version_number=1)
    db_session.add(version)
    db_session.commit()

    pricing = PlanPricingDB(plan_version_id=version.id, currency="USD", amount=Decimal("99.00"), region="US", billing_interval="month")
    db_session.add(pricing)
    db_session.commit()

    plan_feature = PlanFeatureDB(plan_version_id=version.id, feature_key=feature_key, is_enabled=False)
    db_session.add(plan_feature)
    db_session.commit()

    sub = TenantSubscriptionDB(
        tenant_id=tenant_id,
        plan_version_id=version.id,
        pricing_id=pricing.id,
        status="ACTIVE",
        trial_start_date=now,
        trial_end_date=now + timedelta(days=14),
        current_period_start=now,
        current_period_end=now + timedelta(days=30)
    )
    db_session.add(sub)
    db_session.commit()

    assert FeatureManager.resolve_feature(db_session, tenant_id, feature_key) is False

    # Level 3: Tenant Override = True (Should override Plan Default)
    override = TenantFeatureOverrideDB(
        tenant_id=tenant_id,
        feature_key=feature_key,
        is_enabled=True,
        expires_at=None # Permanent
    )
    db_session.add(override)
    db_session.commit()

    assert FeatureManager.resolve_feature(db_session, tenant_id, feature_key) is True

    # Level 4: Temporary Override = False (Should override Permanent Override)
    temp_override = TenantFeatureOverrideDB(
        tenant_id=tenant_id,
        feature_key=feature_key,
        is_enabled=False,
        expires_at=now + timedelta(days=1)
    )
    db_session.add(temp_override)
    db_session.commit()

    assert FeatureManager.resolve_feature(db_session, tenant_id, feature_key) is False

    # Conflict check: Expired temporary overrides must fall back to Tenant/Plan Defaults
    temp_override.expires_at = now - timedelta(days=1) # force expired
    db_session.commit()

    # Should fall back to Level 3 Tenant Override which is True
    assert FeatureManager.resolve_feature(db_session, tenant_id, feature_key) is True

    # Clean up
    db_session.delete(platform_setting)
    db_session.delete(sub)
    db_session.delete(plan_feature)
    db_session.delete(pricing)
    db_session.delete(version)
    db_session.delete(plan)
    db_session.delete(override)
    db_session.delete(temp_override)
    db_session.commit()

# ── 3. Impersonation Guard Tests ────────────────────────────────────────────
def test_impersonation_session_guard(db_session: Session):
    admin_id = "admin_john"
    target_tenant = "target_school"
    ip = "127.0.0.1"
    ua = "Mozilla/5.0"
    fingerprint = "xyz_fp_123"

    # Start impersonation
    sess = ImpersonationManager.start_session(
        db=db_session,
        admin_user_id=admin_id,
        target_tenant_id=target_tenant,
        reason="Testing support issue",
        ip=ip,
        ua=ua,
        fingerprint=fingerprint,
        duration_minutes=30
    )

    assert sess.admin_user_id == admin_id
    assert sess.target_tenant_id == target_tenant
    assert sess.ip_address == ip
    assert sess.user_agent == ua
    assert sess.device_fingerprint == fingerprint
    assert sess.is_revoked is False

    # Test concurrent session locks (starting a new session must automatically revoke the old one)
    sess2 = ImpersonationManager.start_session(
        db=db_session,
        admin_user_id=admin_id,
        target_tenant_id="another_school",
        reason="Testing dual concurrent block",
        ip=ip,
        ua=ua,
        fingerprint=fingerprint,
        duration_minutes=30
    )

    db_session.refresh(sess)
    assert sess.is_revoked is True # Automatically revoked by second session
    assert sess2.is_revoked is False

    # Test validation (Idle timeout)
    assert ImpersonationManager.validate_session(db_session, sess2.id) is True

    sess2.last_activity_at = datetime.now(UTC).replace(tzinfo=None) - timedelta(minutes=20) # force idle limit
    db_session.commit()
    assert ImpersonationManager.validate_session(db_session, sess2.id) is False
    assert sess2.is_revoked is True

    # Test validation (Absolute timeout)
    sess3 = ImpersonationManager.start_session(
        db=db_session,
        admin_user_id=admin_id,
        target_tenant_id=target_tenant,
        reason="Testing absolute",
        ip=ip,
        ua=ua,
        fingerprint=fingerprint,
        duration_minutes=30
    )
    sess3.expires_at = datetime.now(UTC).replace(tzinfo=None) - timedelta(seconds=1)
    db_session.commit()
    assert ImpersonationManager.validate_session(db_session, sess3.id) is False
    assert sess3.is_revoked is True

    # Test Revoke-All
    sess4 = ImpersonationManager.start_session(
        db=db_session,
        admin_user_id=admin_id,
        target_tenant_id=target_tenant,
        reason="Testing revoke all",
        ip=ip,
        ua=ua,
        fingerprint=fingerprint,
        duration_minutes=30
    )
    assert sess4.is_revoked is False
    ImpersonationManager.revoke_all_sessions(db_session, admin_id)
    db_session.refresh(sess4)
    assert sess4.is_revoked is True

    # Clean up
    db_session.delete(sess)
    db_session.delete(sess2)
    db_session.delete(sess3)
    db_session.delete(sess4)
    db_session.commit()

# ── 4. API & Privileged Audit Logging Tests ──────────────────────────────────
def test_super_admin_endpoints(db_session: Session):
    client = TestClient(app)
    
    # 1. Create a tenant registry entry
    tenant = TenantRegistryDB(
        tenant_id="test_admin_school",
        slug="test-admin-school",
        display_name="Admin Academy",
        legal_name="Admin Academy",
        status="ACTIVE"  # PROVISIONED is no longer a valid state; use ACTIVE
    )
    db_session.add(tenant)
    db_session.commit()

    # 2. Get tenant list
    response = client.get("/api/v1/superadmin/tenants")
    assert response.status_code == 200
    assert any(x["tenant_id"] == "test_admin_school" for x in response.json())

    # 3. Transition status via POST
    response = client.post(
        f"/api/v1/superadmin/tenants/{tenant.tenant_id}/status",
        json={"status": "ACTIVE", "reason": "Approved onboarding verification"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ACTIVE"

    # Verify privileged action generated a standardized audit event
    audit = db_session.query(AuditLog).filter_by(
        tenant_id=tenant.tenant_id,
        action="STATUS_CHANGE_SUCCESS"
    ).first()
    assert audit is not None
    assert "Correlation ID:" in audit.changes
    assert "Outcome: SUCCESS" in audit.changes

    # Clean up — refresh first to pick up latest version (avoid StaleDataError from optimistic locking)
    db_session.expire(tenant)
    db_session.refresh(tenant)
    db_session.delete(tenant)
    db_session.commit()
