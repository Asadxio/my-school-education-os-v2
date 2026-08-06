"""
Sprint 2.1 Enterprise Multi-Tenant Foundation — Integration Tests
Covers: Saga provisioning, compensation, isolation, domain resolution, feature flags, invitations.
"""
import pytest
import uuid
import hashlib
from datetime import datetime, UTC, timedelta
from sqlalchemy.orm import Session

from src.shared.events.outbox import SessionLocal
from src.shared.auth.tenant import TenantContext
from src.domain.super_admin.infrastructure.models import (
    TenantRegistryDB, TenantCustomDomainDB, TenantInvitationDB,
    TenantFeatureFlagDB, StorageObjectDB, ProvisionLogDB, BackgroundJobDB
)
from src.domain.billing.infrastructure.models import TenantSubscriptionDB
from src.domain.onboarding.infrastructure.models import OnboardingRequestDB
from src.domain.academics.infrastructure.models import CampusDB
from src.shared.events.outbox import OutboxMessage


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture
def db():
    """Return a scoped DB session for testing."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def _all_no_filter(session, model, **filters):
    """Helper: query bypassing tenant and soft-delete ORM event filters."""
    q = session.query(model).execution_options(include_deleted=True)
    for k, v in filters.items():
        q = q.filter(getattr(model, k) == v)
    return q


# ─────────────────────────────────────────────────────────────────────────────
# 1. Tenant Provisioning Saga — Success Path
# ─────────────────────────────────────────────────────────────────────────────

def test_tenant_provisioner_saga_success(db: Session, monkeypatch):
    """
    Full Saga executes through all steps: REGISTERED -> ACTIVE.
    Verifies: TenantRegistry, Campus seeded, Trial Subscription created.
    """
    class MockKeycloakAdminClient:
        async def create_user(self, email, name, phone, password, tenant_id):
            return "mock-kc-user-id"

        async def assign_role(self, user_id, role):
            pass

        async def close(self):
            pass

    monkeypatch.setattr(
        "src.domain.onboarding.application.provisioner.KeycloakAdminClient",
        lambda *args, **kwargs: MockKeycloakAdminClient()
    )

    unique_email = f"saga_success_{uuid.uuid4().hex[:6]}@myschool.local"
    req = OnboardingRequestDB(
        school_name="Saga School Test",
        school_email=unique_email,
        school_phone="1234567890",
        location="Earth",
        school_type="Trial",
        principal_name="Saga Principal",
        principal_email=unique_email,
        principal_phone="1234567890",
        principal_password_hash=hashlib.sha256(b"SagaPassword123!").hexdigest(),
        status="REGISTERED",
        wizard_step=1,
        draft_data={"principal_password": "SagaPassword123!"}
    )
    db.add(req)
    db.commit()

    from src.domain.onboarding.application.provisioner import TenantProvisionerSaga
    saga = TenantProvisionerSaga(db, req.id)
    tenant_id = saga.execute()

    assert tenant_id is not None

    from tests.test_onboarding import drain_outbox
    drain_outbox(db)

    # Tenant Registry: status should be ACTIVE
    registry = _all_no_filter(db, TenantRegistryDB, tenant_id=tenant_id).first()
    assert registry is not None, "TenantRegistryDB record not created"
    assert registry.status == "ACTIVE"
    assert registry.display_name == "Saga School Test"

    # Campus seeded
    campus = _all_no_filter(db, CampusDB, tenant_id=tenant_id).first()
    assert campus is not None, "Default Campus was not seeded"

    # Trial Subscription created
    sub = _all_no_filter(db, TenantSubscriptionDB, tenant_id=tenant_id).first()
    assert sub is not None, "Trial Subscription not created"
    assert sub.status == "TRIAL"

    # Cleanup
    _all_no_filter(db, CampusDB, tenant_id=tenant_id).delete(synchronize_session=False)
    _all_no_filter(db, TenantSubscriptionDB, tenant_id=tenant_id).delete(synchronize_session=False)
    _all_no_filter(db, TenantRegistryDB, tenant_id=tenant_id).delete(synchronize_session=False)
    db.query(OnboardingRequestDB).execution_options(include_deleted=True).filter_by(id=req.id).delete()
    db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# 2. Tenant Provisioning Saga — Compensation Path
# ─────────────────────────────────────────────────────────────────────────────

def test_tenant_provisioner_saga_compensation(db: Session, monkeypatch):
    """
    When IAM (Keycloak) step fails, Saga should rollback all prior steps
    and set request status to FAILED.
    """
    class FaultyKeycloakAdminClient:
        async def create_user(self, email, name, phone, password, tenant_id):
            raise RuntimeError("Keycloak Service Unavailable")

        async def close(self):
            pass

    monkeypatch.setattr(
        "src.domain.onboarding.application.provisioner.KeycloakAdminClient",
        lambda *args, **kwargs: FaultyKeycloakAdminClient()
    )

    unique_email = f"saga_comp_{uuid.uuid4().hex[:6]}@myschool.local"
    req = OnboardingRequestDB(
        school_name="Compensation Test School",
        school_email=unique_email,
        school_phone="1234567890",
        location="Earth",
        school_type="Trial",
        principal_name="Comp Principal",
        principal_email=unique_email,
        principal_phone="1234567890",
        principal_password_hash=hashlib.sha256(b"SagaPassword123!").hexdigest(),
        status="REGISTERED",
        wizard_step=1,
        draft_data={"principal_password": "SagaPassword123!"}
    )
    db.add(req)
    db.commit()

    from src.domain.onboarding.application.provisioner import TenantProvisionerSaga
    saga = TenantProvisionerSaga(db, req.id)

    # Should raise the underlying error after rollback
    with pytest.raises(Exception):
        saga.execute()

    # Request should now be marked FAILED
    db.expire(req)
    refreshed = db.query(OnboardingRequestDB).execution_options(include_deleted=True).filter_by(id=req.id).first()
    assert refreshed.status == "FAILED", f"Expected FAILED, got {refreshed.status}"

    # Compensation: TenantRegistryDB should have been rolled back
    tenant_id = saga.context.get("tenant_id")
    if tenant_id:
        registry = _all_no_filter(db, TenantRegistryDB, tenant_id=tenant_id).first()
        assert registry is None, "Compensation did not delete TenantRegistryDB"

    # Cleanup
    db.query(OnboardingRequestDB).execution_options(include_deleted=True).filter_by(id=req.id).delete()
    db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# 3. Duplicate Slug Rejection
# ─────────────────────────────────────────────────────────────────────────────

def test_duplicate_slug_handling(db: Session):
    """Two tenants with the same slug should cause an IntegrityError on commit."""
    slug = f"test-slug-{uuid.uuid4().hex[:8]}"

    t1 = TenantRegistryDB(
        tenant_id=str(uuid.uuid4()),
        slug=slug,
        display_name="First School",
        legal_name="First School",
        status="ACTIVE"
    )
    db.add(t1)
    db.commit()

    t2 = TenantRegistryDB(
        tenant_id=str(uuid.uuid4()),
        slug=slug,  # same slug — must be rejected
        display_name="Second School",
        legal_name="Second School",
        status="ACTIVE"
    )
    db.add(t2)

    with pytest.raises(Exception):
        db.commit()

    db.rollback()
    _all_no_filter(db, TenantRegistryDB, slug=slug).delete(synchronize_session=False)
    db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# 4. Cross-Tenant Isolation
# ─────────────────────────────────────────────────────────────────────────────

def test_cross_tenant_isolation(db: Session):
    """
    When TenantContext is set to Tenant A, queries should ONLY return
    records belonging to Tenant A, not Tenant B.
    """
    tenant_a = f"school-a-{uuid.uuid4().hex[:6]}"
    tenant_b = f"school-b-{uuid.uuid4().hex[:6]}"

    # Use include_deleted=True on the flush path to bypass isolation during insert
    with TenantContext.execute_in_tenant(tenant_a):
        rec_a = TenantFeatureFlagDB(
            tenant_id=tenant_a,
            scope_type="tenant",
            scope_value=tenant_a,
            feature_key="Transport",
            is_enabled=True
        )
        db.add(rec_a)
        db.commit()

    with TenantContext.execute_in_tenant(tenant_b):
        rec_b = TenantFeatureFlagDB(
            tenant_id=tenant_b,
            scope_type="tenant",
            scope_value=tenant_b,
            feature_key="Library",
            is_enabled=True
        )
        db.add(rec_b)
        db.commit()

    # Now query under Tenant A context — should ONLY see Tenant A's record
    with TenantContext.execute_in_tenant(tenant_a):
        flags = db.query(TenantFeatureFlagDB).all()
        tenant_ids_seen = {f.tenant_id for f in flags}
        assert tenant_b not in tenant_ids_seen, \
            f"CROSS-TENANT LEAK: Tenant B record visible in Tenant A context! Got: {tenant_ids_seen}"
        assert tenant_a in tenant_ids_seen, \
            f"Tenant A's own record not visible. Got: {tenant_ids_seen}"

    # Cleanup using escape hatch
    _all_no_filter(db, TenantFeatureFlagDB, tenant_id=tenant_a).delete(synchronize_session=False)
    _all_no_filter(db, TenantFeatureFlagDB, tenant_id=tenant_b).delete(synchronize_session=False)
    db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# 5. Domain Resolution Priority Chain
# ─────────────────────────────────────────────────────────────────────────────

def test_domain_resolution_priorities(db: Session, monkeypatch):
    """
    Validates the 4-priority resolution chain:
      1. JWT claim  →  absolute priority
      2. Verified custom domain  →  DB lookup
      3. Subdomain/slug  →  DB lookup
      4. X-Tenant-ID header  →  dev/test only
    """
    from src.shared.auth.tenant import TenantResolver

    monkeypatch.setenv("TESTING", "1")
    tenant_id = str(uuid.uuid4())

    # Seed TenantRegistry with slug under the "default" context
    # We use execution_options(include_deleted=True) for setup to bypass event filter
    with TenantContext.execute_in_tenant("default"):
        registry = TenantRegistryDB(
            tenant_id=tenant_id,
            slug="st-johns-unique",
            display_name="St Johns",
            legal_name="St Johns",
            status="ACTIVE"
        )
        db.add(registry)
        custom_domain = TenantCustomDomainDB(
            tenant_id=tenant_id,
            domain=f"portal-{tenant_id[:8]}.stjohns.edu",
            is_verified=True
        )
        db.add(custom_domain)
        db.commit()

    custom_domain_name = custom_domain.domain

    # ── Priority 1: JWT claim ────────────────────────────────────────────────
    resolved = TenantResolver.resolve_tenant(
        host="someotherdomain.com",
        x_tenant_id="some-header",
        jwt_tenant_id="jwt-tenant-uuid"
    )
    assert resolved == "jwt-tenant-uuid", f"Priority 1 failed: got {resolved}"

    # ── Priority 2: Verified Custom Domain ──────────────────────────────────
    resolved = TenantResolver.resolve_tenant(
        host=custom_domain_name,
        x_tenant_id="some-header"
    )
    assert resolved == tenant_id, \
        f"Priority 2 failed: custom domain lookup returned '{resolved}', expected '{tenant_id}'"

    # ── Priority 3: Subdomain / Slug ────────────────────────────────────────
    resolved = TenantResolver.resolve_tenant(
        host="st-johns-unique.myschools.app",
        x_tenant_id="some-header"
    )
    assert resolved == tenant_id, \
        f"Priority 3 failed: slug lookup returned '{resolved}', expected '{tenant_id}'"

    # ── Priority 4: X-Tenant-ID header (dev/test only) ──────────────────────
    resolved = TenantResolver.resolve_tenant(
        host=None,
        x_tenant_id=tenant_id
    )
    assert resolved == tenant_id, f"Priority 4 failed: got {resolved}"

    # Cleanup
    _all_no_filter(db, TenantCustomDomainDB, tenant_id=tenant_id).delete(synchronize_session=False)
    _all_no_filter(db, TenantRegistryDB, tenant_id=tenant_id).delete(synchronize_session=False)
    db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# 6. Feature Flags Scoped Evaluation
# ─────────────────────────────────────────────────────────────────────────────

def test_feature_flags_scope_evaluations(db: Session):
    """
    Tenant-level and role-level flags should be stored and retrievable
    with appropriate tenant isolation semantics.
    """
    tenant_id = f"ff-tenant-{uuid.uuid4().hex[:6]}"

    with TenantContext.execute_in_tenant(tenant_id):
        flag_tenant = TenantFeatureFlagDB(
            tenant_id=tenant_id,
            scope_type="tenant",
            scope_value=tenant_id,
            feature_key="AI",
            is_enabled=True
        )
        flag_role = TenantFeatureFlagDB(
            tenant_id=tenant_id,
            scope_type="role",
            scope_value="Teacher",
            feature_key="AI",
            is_enabled=False
        )
        db.add(flag_tenant)
        db.add(flag_role)
        db.commit()

        flags = db.query(TenantFeatureFlagDB).filter_by(feature_key="AI").all()
        assert len(flags) == 2

        enabled_flags = [f for f in flags if f.scope_type == "tenant"]
        disabled_flags = [f for f in flags if f.scope_type == "role"]
        assert enabled_flags[0].is_enabled is True
        assert disabled_flags[0].is_enabled is False

    # Cleanup
    _all_no_filter(db, TenantFeatureFlagDB, tenant_id=tenant_id).delete(synchronize_session=False)
    db.commit()


# ─────────────────────────────────────────────────────────────────────────────
# 7. Invitation Lifecycle
# ─────────────────────────────────────────────────────────────────────────────

def test_tenant_invitations(db: Session):
    """
    Create, retrieve, and accept a tenant invitation.
    Uses TenantContext so the global isolation filter doesn't block the query.
    """
    tenant_id = f"invite-tenant-{uuid.uuid4().hex[:6]}"
    token = f"secure-invite-token-{uuid.uuid4().hex}"

    with TenantContext.execute_in_tenant(tenant_id):
        invite = TenantInvitationDB(
            tenant_id=tenant_id,
            email="new_teacher@myschool.local",
            role="TEACHER",
            invite_token=token,
            expires_at=datetime.now(UTC) + timedelta(hours=24),
            max_uses=1,
            used_count=0
        )
        db.add(invite)
        db.commit()

        # Fetch by token — must succeed within same tenant context
        retrieved = db.query(TenantInvitationDB).filter_by(invite_token=token).first()
        assert retrieved is not None, "Invitation not found after commit"
        assert retrieved.is_used is False

        # Simulate accept
        retrieved.used_count += 1
        retrieved.is_used = True
        retrieved.accepted_at = datetime.now(UTC)
        db.commit()

        db.expire(retrieved)
        db.refresh(retrieved)
        assert retrieved.is_used is True
        assert retrieved.used_count == 1

    # Cleanup
    _all_no_filter(db, TenantInvitationDB, tenant_id=tenant_id).delete(synchronize_session=False)
    db.commit()
