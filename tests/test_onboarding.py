import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session
from src.main import app
from src.shared.auth.tenant import TenantContext
from src.shared.events.outbox import SessionLocal
from src.domain.onboarding.infrastructure.models import OnboardingRequestDB, PlatformBrandingDB, PlatformSettingDB
from src.domain.academics.infrastructure.models import AcademicYearDB, AcademicSessionDB, AcademicClassDB, AcademicSectionDB, SubjectDB
from src.domain.finance.infrastructure.models import FeeCategoryDB
from src.domain.communication.infrastructure.models import NotificationTemplateModel

client = TestClient(app)

def drain_outbox(db: Session):
    from src.shared.events.outbox import OutboxMessage
    from src.shared.events.registry import get_consumers_for_event
    from datetime import datetime, UTC
    
    # Import consumer modules to trigger @register_consumer decorator registration
    import importlib
    _consumer_modules = [
        "src.domain.academics.infrastructure.consumers",
        "src.domain.finance.infrastructure.consumers",
        "src.domain.communication.infrastructure.consumers",
        "src.domain.students.infrastructure.consumers",
        "src.domain.hr.infrastructure.consumers",
    ]
    for mod in _consumer_modules:
        try:
            importlib.import_module(mod)
        except Exception:
            pass
    
    messages = db.query(OutboxMessage).execution_options(include_deleted=True).filter_by(processed=False).all()
    for msg in messages:
        # Resolve consumers dynamically from registry
        consumer_classes = get_consumers_for_event(msg.event_type, version="v1")
        stored_meta = msg.payload.get("metadata", {})
        for consumer_cls in consumer_classes:
            consumer = consumer_cls(db)
            raw_event = {
                "event_type": msg.event_type,
                "topic": msg.topic,
                "metadata": {
                    "tenant_id": stored_meta.get("tenant_id") or "default",
                    "event_id": stored_meta.get("event_id") or msg.id,
                    "idempotency_key": stored_meta.get("idempotency_key") or msg.id,
                    "correlation_id": stored_meta.get("correlation_id") or "test-corr",
                    "aggregate_id": stored_meta.get("aggregate_id") or msg.id,
                    "schema_location": stored_meta.get("schema_location") or "",
                    "version": stored_meta.get("version") or "v1",
                    "occurred_at": stored_meta.get("occurred_at") or datetime.now(UTC).replace(tzinfo=None).isoformat(),
                },
                "payload": msg.payload.get("payload") or msg.payload,
                "headers": {}
            }
            try:
                consumer.process_event(raw_event)
            except Exception as ex:
                raise ex
            
        msg.processed = True
        msg.processed_at = datetime.now(UTC).replace(tzinfo=None)
    db.commit()

@pytest.fixture
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

def test_public_school_registration_idempotency(db_session: Session):
    # 1. Normal signup registration request
    payload = {
        "school_name": "Test Academy",
        "school_email": "admin@testacademy.edu",
        "school_phone": "+1234567890",
        "location": "New York, USA",
        "language": "en",
        "timezone": "America/New_York",
        "currency": "USD",
        "school_type": "K-12",
        "principal_name": "John Doe",
        "principal_email": "john@testacademy.edu",
        "principal_phone": "+1987654321",
        "principal_password": "SecurePassword123!"
    }
    
    resp = client.post("/api/v1/onboarding/register", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert "onboarding_request_id" in data
    assert data["status"] == "PENDING"
    req_id = data["onboarding_request_id"]
    
    # 2. Call again with the same payload (Idempotent check)
    resp2 = client.post("/api/v1/onboarding/register", json=payload)
    assert resp2.status_code == 201
    data2 = resp2.json()
    assert data2["onboarding_request_id"] == req_id
    assert data2["message"] == "Resuming existing onboarding request."

def test_email_verification(db_session: Session):
    # Clean up and register
    db_session.execute(text("DELETE FROM onboarding_requests"))
    db_session.commit()
    
    payload = {
        "school_name": "Test Academy 2",
        "school_email": "admin2@testacademy.edu",
        "school_phone": "+1234567890",
        "location": "New York, USA",
        "school_type": "K-12",
        "principal_name": "John Doe",
        "principal_email": "john2@testacademy.edu",
        "principal_phone": "+1987654321",
        "principal_password": "SecurePassword123!"
    }
    resp = client.post("/api/v1/onboarding/register", json=payload)
    req = db_session.query(OnboardingRequestDB).filter_by(school_email="admin2@testacademy.edu").first()
    token = req.email_verification_token
    
    # Verify with invalid token
    resp_invalid = client.post("/api/v1/onboarding/verify-email", json={"school_email": "admin2@testacademy.edu", "token": "wrong"})
    assert resp_invalid.status_code == 400
    
    # Verify with valid token
    resp_valid = client.post("/api/v1/onboarding/verify-email", json={"school_email": "admin2@testacademy.edu", "token": token})
    assert resp_valid.status_code == 200
    assert resp_valid.json()["status"] == "EMAIL_VERIFIED"

def test_phone_verification_limits(db_session: Session):
    db_session.execute(text("DELETE FROM onboarding_requests"))
    db_session.commit()
    
    payload = {
        "school_name": "Test Academy 3",
        "school_email": "admin3@testacademy.edu",
        "school_phone": "+1234567890",
        "location": "New York, USA",
        "school_type": "K-12",
        "principal_name": "John Doe",
        "principal_email": "john3@testacademy.edu",
        "principal_phone": "+1987654321",
        "principal_password": "SecurePassword123!"
    }
    client.post("/api/v1/onboarding/register", json=payload)
    
    # Verify wrong OTP attempts
    for _ in range(3):
        resp = client.post("/api/v1/onboarding/verify-phone", json={"school_email": "admin3@testacademy.edu", "otp": "000000"})
        assert resp.status_code == 400
        
    # 4th attempt should be locked
    resp_locked = client.post("/api/v1/onboarding/verify-phone", json={"school_email": "admin3@testacademy.edu", "otp": "000000"})
    assert resp_locked.status_code == 400
    assert "locked" in resp_locked.json()["detail"]

def test_wizard_save_and_resume(db_session: Session):
    db_session.execute(text("DELETE FROM onboarding_requests"))
    db_session.commit()
    
    payload = {
        "school_name": "Test Academy 4",
        "school_email": "admin4@testacademy.edu",
        "school_phone": "+1234567890",
        "location": "New York, USA",
        "school_type": "K-12",
        "principal_name": "John Doe",
        "principal_email": "john4@testacademy.edu",
        "principal_phone": "+1987654321",
        "principal_password": "SecurePassword123!"
    }
    resp = client.post("/api/v1/onboarding/register", json=payload).json()
    req_id = resp["onboarding_request_id"]
    
    # Save step 4 draft
    save_resp = client.post("/api/v1/onboarding/wizard/save", json={
        "onboarding_request_id": req_id,
        "wizard_step": 4,
        "draft_data": {"logo_url": "http://example.com/logo.png", "primary_color": "#FF0000"}
    })
    assert save_resp.status_code == 200
    
    # Resume draft
    resume_resp = client.get(f"/api/v1/onboarding/wizard/resume/{req_id}")
    assert resume_resp.status_code == 200
    data = resume_resp.json()
    assert data["wizard_step"] == 4
    assert data["draft_data"]["logo_url"] == "http://example.com/logo.png"
    assert data["draft_data"]["primary_color"] == "#FF0000"

@patch("src.domain.onboarding.presentation.keycloak_client.KeycloakAdminClient.create_user", new_callable=AsyncMock)
@patch("src.domain.onboarding.presentation.keycloak_client.KeycloakAdminClient.assign_role", new_callable=AsyncMock)
@patch("src.domain.onboarding.presentation.keycloak_client.KeycloakAdminClient.delete_user", new_callable=AsyncMock)
def test_transactional_provisioning_and_rollback(mock_delete, mock_assign, mock_create, db_session: Session):
    db_session.execute(text("DELETE FROM onboarding_requests"))
    db_session.execute(text("DELETE FROM platform_branding"))
    db_session.execute(text("DELETE FROM platform_settings"))
    db_session.execute(text("DELETE FROM academics_classes"))
    db_session.execute(text("DELETE FROM academics_sections"))
    db_session.execute(text("DELETE FROM academics_subjects"))
    db_session.execute(text("DELETE FROM academics_sessions"))
    db_session.execute(text("DELETE FROM academics_campuses"))
    db_session.execute(text("DELETE FROM academics_years"))
    db_session.commit()
    
    # Set up registration request
    payload = {
        "school_name": "Test School",
        "school_email": "admin@testschool.edu",
        "school_phone": "+1234567890",
        "location": "Boston, USA",
        "school_type": "K-12",
        "principal_name": "Jane Doe",
        "principal_email": "jane@testschool.edu",
        "principal_phone": "+1987654321",
        "principal_password": "SecurePassword123!"
    }
    reg_data = client.post("/api/v1/onboarding/register", json=payload).json()
    req_id = reg_data["onboarding_request_id"]
    
    # ── Test Case 1: Successful Provisioning ──
    mock_create.return_value = "keycloak-uuid-12345"
    
    provision_resp = client.post("/api/v1/onboarding/provision", json={"onboarding_request_id": req_id})
    assert provision_resp.status_code == 200
    res = provision_resp.json()
    assert res["status"] == "COMPLETED"
    tenant_id = res["tenant_id"]
    
    # Process outbox events synchronously to seed default records
    drain_outbox(db_session)
    
    # Verify entities seeded in DB
    print(f"[DEBUG TEST] Setting tenant context to {tenant_id}")
    TenantContext.set_tenant_id(tenant_id)
    print(f"[DEBUG TEST] Current TenantContext: {TenantContext.get_tenant_id()}")
    ay = db_session.query(AcademicYearDB).filter_by(tenant_id=tenant_id).first()
    assert ay is not None
    assert ay.name.startswith("Academic Year")
    
    cls = db_session.query(AcademicClassDB).filter_by(tenant_id=tenant_id).first()
    assert cls is not None
    assert cls.name == "Grade 1"
    
    branding = db_session.query(PlatformBrandingDB).filter_by(tenant_id=tenant_id).first()
    assert branding is not None
    assert branding.primary_color == "#4F46E5"
    
    # Restore default test tenant context
    TenantContext.set_tenant_id("test_tenant")
    
    # ── Test Case 2: Provisioning Failure & Keycloak Rollback Compensation ──
    # Reset databases and set up another registration request
    db_session.execute(text("DELETE FROM onboarding_requests"))
    db_session.commit()
    
    reg_data = client.post("/api/v1/onboarding/register", json=payload).json()
    req_id2 = reg_data["onboarding_request_id"]
    
    # Force db insertion error by patching PlatformSettingDB to raise Exception
    with patch("src.domain.onboarding.presentation.api.PlatformSettingDB", side_effect=Exception("DB connection dropped")):
        provision_resp2 = client.post("/api/v1/onboarding/provision", json={"onboarding_request_id": req_id2})
        assert provision_resp2.status_code == 500
        
        # Verify Keycloak delete_user (compensation) was called
        mock_delete.assert_called_once()
        
        # Verify status transitioned to FAILED in DB
        req_failed = db_session.query(OnboardingRequestDB).filter_by(id=req_id2).first()
        assert req_failed.status == "FAILED"
        assert "DB connection dropped" in req_failed.error_message
