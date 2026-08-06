import pytest
import uuid
import hashlib
from datetime import datetime, UTC, timedelta
from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from src.main import app
from src.shared.auth.tenant import TenantContext
from src.shared.events.outbox import SessionLocal
from src.domain.auth.infrastructure.models import (
    UserIdentityDB, UserCredentialsDB, UserSessionDB,
    AuthRoleDB, AuthPermissionDB, AuthRolePermissionDB, AuthUserRoleDB,
    AuthPermissionCategoryDB, AuthPermissionGroupDB
)
from src.domain.auth.application.permission_resolver import PermissionResolver, PermissionCache

client = TestClient(app)

@pytest.fixture
def clean_db():
    session = SessionLocal()
    # Wipe the staging tables
    session.execute(text("DELETE FROM auth_user_roles"))
    session.execute(text("DELETE FROM auth_role_permissions"))
    session.execute(text("DELETE FROM auth_roles"))
    session.execute(text("DELETE FROM auth_permissions"))
    session.execute(text("DELETE FROM auth_permission_groups"))
    session.execute(text("DELETE FROM auth_permission_categories"))
    session.execute(text("DELETE FROM users_sessions"))
    session.execute(text("DELETE FROM users_credentials"))
    session.execute(text("DELETE FROM users_identity"))
    session.commit()
    try:
        yield session
    finally:
        session.close()

def test_iam_credential_login_and_lockout(clean_db: Session):
    # 1. Create Identity & Credentials in DB
    identity_id = str(uuid.uuid4())
    now = datetime.utcnow()
    
    identity = UserIdentityDB(
        id=identity_id,
        tenant_id="default",
        canonical_login="testuser@myschool.edu",
        primary_email="testuser@myschool.edu",
        lifecycle_status="ACTIVE",
        created_at=now,
        updated_at=now
    )
    clean_db.add(identity)
    clean_db.flush()

    # Hash password via sha256 (matching presentation layer)
    h = hashlib.sha256()
    h.update(b"SecretPassword123")
    pass_hash = h.hexdigest()

    credentials = UserCredentialsDB(
        id=str(uuid.uuid4()),
        tenant_id="default",
        identity_id=identity_id,
        password_hash=pass_hash,
        created_at=now,
        updated_at=now
    )
    clean_db.add(credentials)
    clean_db.commit()

    # 2. Test successful login
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "testuser@myschool.edu", "password": "SecretPassword123"}
    )
    assert login_resp.status_code == 200
    data = login_resp.json()
    assert data["user_id"] == identity_id
    assert data["role"] == "student" # Default fallback role if none is assigned

    # 3. Verify session was recorded in DB
    session = clean_db.query(UserSessionDB).filter_by(identity_id=identity_id).first()
    assert session is not None
    assert session.is_active is True

    # 4. Test brute force lockout (5 failed attempts)
    for _ in range(5):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "testuser@myschool.edu", "password": "WrongPassword"}
        )
        assert resp.status_code == 401
    
    # Next attempt should be blocked with 403 Forbidden
    locked_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "testuser@myschool.edu", "password": "SecretPassword123"}
    )
    assert locked_resp.status_code == 403
    assert "locked" in locked_resp.json()["detail"].lower()

def test_rbac_hierarchical_permissions_with_explicit_deny(clean_db: Session):
    PermissionCache.invalidate_all()

    # 0. Seed Category and Group
    cat = AuthPermissionCategoryDB(id=str(uuid.uuid4()), tenant_id="default", name="Academics")
    clean_db.add(cat)
    clean_db.flush()

    grp = AuthPermissionGroupDB(id=str(uuid.uuid4()), tenant_id="default", category_id=cat.id, name="Academic Year Management")
    clean_db.add(grp)
    clean_db.flush()

    # 1. Register Permissions
    perm1 = AuthPermissionDB(id=str(uuid.uuid4()), tenant_id="default", group_id=grp.id, name="academic:year:write", scope="GLOBAL", resource_type="AcademicYear")
    perm2 = AuthPermissionDB(id=str(uuid.uuid4()), tenant_id="default", group_id=grp.id, name="academic:year:read", scope="GLOBAL", resource_type="AcademicYear")
    clean_db.add_all([perm1, perm2])
    clean_db.flush()

    # 2. Build Roles with Inheritance
    # Parent Role (Admin) has ALLOW permission 'academic:year:write' and 'academic:year:read'
    admin_role = AuthRoleDB(id=str(uuid.uuid4()), tenant_id="default", name="admin")
    clean_db.add(admin_role)
    clean_db.flush()

    # Child Role (Staff) inherits from Admin
    staff_role = AuthRoleDB(id=str(uuid.uuid4()), tenant_id="default", name="staff", parent_role_id=admin_role.id)
    clean_db.add(staff_role)
    clean_db.flush()

    # 3. Associate permissions with roles
    # Admin has ALLOW read/write
    rp1 = AuthRolePermissionDB(role_id=admin_role.id, permission_id=perm1.id, effect="ALLOW")
    rp2 = AuthRolePermissionDB(role_id=admin_role.id, permission_id=perm2.id, effect="ALLOW")
    clean_db.add_all([rp1, rp2])

    # Child (Staff) explicitly DENIES write permission
    rp3 = AuthRolePermissionDB(role_id=staff_role.id, permission_id=perm1.id, effect="DENY")
    clean_db.add(rp3)
    clean_db.flush()

    # 4. Map user identity to Child Role (Staff)
    uid = str(uuid.uuid4())
    ur = AuthUserRoleDB(identity_id=uid, role_id=staff_role.id)
    clean_db.add(ur)
    clean_db.commit()

    # 5. Resolve permissions
    effective = PermissionResolver.resolve_effective_permissions(clean_db, uid, "default")
    
    # Must contain read permission (inherited from admin role)
    assert "academic:year:read" in effective
    # Must NOT contain write permission (explicitly denied in staff role)
    assert "academic:year:write" not in effective

def test_session_sliding_expiration_and_revocation(clean_db: Session):
    uid = str(uuid.uuid4())
    
    # 1. Register a mock session in DB
    ref_tok = "ref_token_test_123"
    h = hashlib.sha256()
    h.update(ref_tok.encode("utf-8"))
    ref_hash = h.hexdigest()

    now = datetime.utcnow()
    # Stale session that has expired due to idle timeout
    expired_session = UserSessionDB(
        id=str(uuid.uuid4()),
        tenant_id="default",
        identity_id=uid,
        access_token_jti=str(uuid.uuid4()),
        refresh_token_jti=str(uuid.uuid4()),
        refresh_token_hash=ref_hash,
        csrf_token="csrf_test",
        is_active=True,
        refresh_created_at=now - timedelta(hours=2),
        idle_timeout_at=now - timedelta(minutes=5), # Expired 5 mins ago
        absolute_timeout_at=now + timedelta(hours=24),
        last_ip="127.0.0.1",
        last_activity_at=now - timedelta(hours=2),
        last_refresh_at=now - timedelta(hours=2)
    )
    clean_db.add(expired_session)
    clean_db.commit()

    # 2. Try to refresh token - should fail because session is expired
    refresh_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": ref_tok})
    assert refresh_resp.status_code == 401
    assert "expired" in refresh_resp.json()["detail"].lower()

    # Check that status was marked INACTIVE in DB
    clean_db.refresh(expired_session)
    assert expired_session.is_active is False
    assert expired_session.logout_reason == "IDLE_TIMEOUT"

def test_mfa_verification_and_backup_codes(clean_db: Session):
    # Retrieve authentication token for a test account
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@myschool.local", "password": "Admin@123"}
    )
    auth_header = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

    # Enable MFA
    resp1 = client.post("/api/v1/auth/mfa/enable", headers=auth_header)
    assert resp1.status_code == 200
    assert "totp_secret" in resp1.json()

    # Verify MFA Code
    resp2 = client.post("/api/v1/auth/mfa/verify", json={"code": "123456"}, headers=auth_header)
    assert resp2.status_code == 200
    assert resp2.json()["status"] == "SUCCESS"

    # Generate Backup Codes
    resp3 = client.post("/api/v1/auth/mfa/backup-codes", headers=auth_header)
    assert resp3.status_code == 200
    assert len(resp3.json()["backup_codes"]) == 5

def test_device_trust_registration(clean_db: Session):
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@myschool.local", "password": "Admin@123"}
    )
    auth_header = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

    # Trust device
    resp1 = client.post(
        "/api/v1/auth/devices/trust",
        json={"device_fingerprint": "fingerprint_123_abc", "device_name": "CTO Mac Studio"},
        headers=auth_header
    )
    assert resp1.status_code == 200

    # Query trusted devices
    resp2 = client.get("/api/v1/auth/devices", headers=auth_header)
    assert resp2.status_code == 200
    assert len(resp2.json()) == 1
    assert resp2.json()[0]["device_model"] == "CTO Mac Studio"

def test_audit_chain_tamper_detection(clean_db: Session):
    from src.domain.auth.application.audit_service import AuditService
    from src.domain.auth.infrastructure.models import PlatformAuditLogDB

    # Clear previous audit logs
    clean_db.execute(text("DELETE FROM platform_audit_logs"))
    clean_db.commit()

    # Generate a series of audit logs
    log1 = AuditService.log_action(clean_db, "default", "usr_01", "USER", "User", "usr_01", "LOGIN")
    log2 = AuditService.log_action(clean_db, "default", "usr_01", "USER", "Role", "role_admin", "ASSIGN")

    # Verify chain integrity
    assert AuditService.verify_audit_chain(clean_db, "default") is True

    # Intentionally corrupt a hash value (Simulate Tampering)
    log1.action = "MALICIOUS_TAMPER"
    clean_db.commit()

    # Verify chain integrity fails
    assert AuditService.verify_audit_chain(clean_db, "default") is False

def test_staff_invitation_management(clean_db: Session):
    # Login as admin to invite
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@myschool.local", "password": "Admin@123"}
    )
    auth_header = {"Authorization": f"Bearer {login_resp.json()['access_token']}"}

    # Invite a teacher
    resp1 = client.post(
        "/api/v1/auth/invitations",
        json={"email": "teacher.new@myschool.edu", "role_name": "Teacher"},
        headers=auth_header
    )
    assert resp1.status_code == 200
    assert "invitation_token" in resp1.json()

