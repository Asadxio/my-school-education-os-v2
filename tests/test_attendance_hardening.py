import pytest
import os
import uuid
import time
import threading
from datetime import datetime, timedelta, date
from fastapi.testclient import TestClient
from jose import jwt

from src.main import app
from src.shared.auth.dependencies import require_auth
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.domain.students.infrastructure.models import StudentDB
from src.domain.attendance.infrastructure.models import (
    AttendanceModel, AttendanceCorrectionModel, AttendanceDeviceQueueModel
)
from src.shared.domain.enums import AttendanceStatus, PersonType, ApprovalStatus
from src.domain.attendance.application.services import ValidationError

JWT_SECRET = os.getenv("JWT_SECRET") or "test-jwt-secret-not-for-production"

def generate_qr_token(tenant_id: str, student_id: str, nonce: str, expires_in: int = 60) -> str:
    payload = {
        "tenant_id": tenant_id,
        "student_id": student_id,
        "nonce": nonce,
        "issued_at": time.time(),
        "expires_at": time.time() + expires_in,
        "device_type": "MOBILE"
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

# Test helper to mock authentication payload
def mock_auth_token(tenant_id: str, user_id: str, roles: list):
    async def _mock():
        TenantContext.set_tenant_id(tenant_id)
        UserContext.set_user_id(user_id)
        return {
            "sub": user_id,
            "tenant_id": tenant_id,
            "realm_access": {
                "roles": roles
            }
        }
    return _mock


@pytest.fixture(autouse=True)
def clean_test_state():
    """Guarantee our dependency overrides are always removed after each test,
    and committed test DB records are deleted, preventing cross-test pollution.
    
    IMPORTANT: Do NOT call app.dependency_overrides.clear() — conftest.py sets
    a module-level require_auth override at import time that must not be wiped.
    Only pop the require_auth key we may have set, then restore conftest's mock.
    """
    from src.shared.auth.dependencies import require_auth as _req_auth
    from tests.conftest import mock_require_auth as _conftest_mock
    # Ensure clean state before each test
    TenantContext.set_tenant_id("default")
    yield
    # 1. Remove OUR require_auth override and restore the conftest global mock
    app.dependency_overrides.pop(_req_auth, None)
    app.dependency_overrides[_req_auth] = _conftest_mock
    # 2. Reset tenant context
    TenantContext.set_tenant_id("default")
    # 3. Delete any test records written to the shared SQLite DB
    db = SessionLocal()
    try:
        from src.shared.events.outbox import OutboxMessage as OutboxMsg
        # Delete outbox events created by attendance hardening tests
        db.execute(
            OutboxMsg.__table__.delete().where(
                OutboxMsg.event_type.in_([
                    "AttendanceCorrected", "AttendanceDeviceOffline",
                    "AttendanceLate", "AttendanceAbsent", "AttendanceMarked"
                ])
            )
        )
        # Delete attendance device queue entries from test runs
        db.execute(
            AttendanceDeviceQueueModel.__table__.delete().where(
                AttendanceDeviceQueueModel.device_id.like("device_%")
            )
        )
        # Delete attendance correction requests from test tenants
        db.execute(
            AttendanceCorrectionModel.__table__.delete().where(
                AttendanceCorrectionModel.tenant_id.like("tenant_test_%")
            )
        )
        # Delete attendance records from test tenants (including soft-deleted)
        db.execute(
            AttendanceModel.__table__.delete().where(
                AttendanceModel.tenant_id.like("tenant_test_%")
            )
        )
        # Delete student records created by our tests (covers tenant_test_* and tenant_A/B)
        db.execute(
            StudentDB.__table__.delete().where(
                StudentDB.tenant_id.in_([
                    "tenant_test_corr", "tenant_test_appr", "tenant_test_dup",
                    "tenant_test_offline", "tenant_test_qr", "tenant_test_expired",
                    "tenant_A", "tenant_B", "tenant_test_concurrent"
                ])
            )
        )
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()

def test_correction_workflow():
    db = SessionLocal()
    try:
        tenant_id = "tenant_test_corr"
        TenantContext.set_tenant_id(tenant_id)
        
        # 1. Create a student
        student = StudentDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            first_name="Corr",
            last_name="Student",
            rfid_card_id="rfid_corr_123"
        )
        db.add(student)
        db.commit()

        # 2. Mark attendance for today
        from src.domain.attendance.presentation.api import get_service
        service = get_service(db)
        
        record = service.mark_attendance(
            person_id=student.id,
            person_type=PersonType.STUDENT,
            date_val=date.today(),
            status=AttendanceStatus.ABSENT,
        )
        
        # 3. Submit correction within 48h (today is within 48h)
        corr = service.request_attendance_correction(
            attendance_record_id=record.id,
            new_status=AttendanceStatus.PRESENT,
            reason="Mistakenly marked absent",
            requested_by="teacher_john"
        )
        assert corr.status == ApprovalStatus.PENDING
        assert corr.old_status == AttendanceStatus.ABSENT
        assert corr.new_status == AttendanceStatus.PRESENT
        assert corr.requested_by == "teacher_john"

        # 4. Attempt direct edit (should raise ValidationError)
        with pytest.raises(ValidationError):
            service.update_attendance(
                record_id=record.id,
                status=AttendanceStatus.LATE
            )
            
        # 5. Attempt correction outside 48 hours
        old_record = AttendanceModel(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            person_id=student.id,
            person_type=PersonType.STUDENT,
            date=date.today() - timedelta(days=5),
            status=AttendanceStatus.ABSENT
        )
        db.add(old_record)
        db.commit()
        
        with pytest.raises(ValidationError) as exc:
            service.request_attendance_correction(
                attendance_record_id=old_record.id,
                new_status=AttendanceStatus.PRESENT,
                reason="Too late to correct",
                requested_by="teacher_john"
            )
        assert "within 48 hours" in str(exc.value)

    finally:
        db.close()


def test_approval_workflow():
    db = SessionLocal()
    try:
        tenant_id = "tenant_test_appr"
        TenantContext.set_tenant_id(tenant_id)
        
        student = StudentDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            first_name="Appr",
            last_name="Student",
            rfid_card_id="rfid_appr_123"
        )
        db.add(student)
        db.commit()

        from src.domain.attendance.presentation.api import get_service
        service = get_service(db)
        
        record = service.mark_attendance(
            person_id=student.id,
            person_type=PersonType.STUDENT,
            date_val=date.today(),
            status=AttendanceStatus.ABSENT,
        )
        
        corr = service.request_attendance_correction(
            attendance_record_id=record.id,
            new_status=AttendanceStatus.PRESENT,
            reason="Mistakenly marked absent",
            requested_by="teacher_john"
        )
        
        # Approve correction
        corr_approved = service.approve_attendance_correction(
            correction_id=corr.id,
            approved_by="principal_steve"
        )
        
        assert corr_approved.status == ApprovalStatus.APPROVED
        assert corr_approved.approved_by == "principal_steve"
        assert corr_approved.approved_at is not None
        
        # Verify original record is soft-deleted (must bypass global soft-delete filter)
        old_record_in_db = db.query(AttendanceModel).execution_options(include_deleted=True).filter(
            AttendanceModel.id == record.id,
            AttendanceModel.tenant_id == tenant_id
        ).first()
        assert old_record_in_db.is_deleted is True
        
        # Verify corrected record exists
        corrected_record = db.query(AttendanceModel).filter(
            AttendanceModel.person_id == student.id,
            AttendanceModel.date == date.today(),
            AttendanceModel.tenant_id == tenant_id,
            AttendanceModel.is_deleted == False
        ).first()
        assert corrected_record is not None
        assert corrected_record.status == AttendanceStatus.PRESENT
        assert "Corrected from ABSENT to PRESENT" in corrected_record.remarks
        
        # Verify AttendanceCorrected outbox event is registered
        outbox = db.query(OutboxMessage).filter(
            OutboxMessage.event_type == "AttendanceCorrected"
        ).first()
        assert outbox is not None
        assert outbox.payload["payload"]["correction_id"] == corr.id
        assert outbox.payload["payload"]["new_status"] == "PRESENT"

    finally:
        db.close()


def test_duplicate_rfid_scans():
    db = SessionLocal()
    try:
        tenant_id = "tenant_test_dup"
        TenantContext.set_tenant_id(tenant_id)
        
        student = StudentDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            first_name="Dup",
            last_name="Student",
            rfid_card_id="rfid_dup_123"
        )
        db.add(student)
        db.commit()

        from src.domain.attendance.presentation.api import get_service
        service = get_service(db)
        
        # Build log inputs with a duplicate sequence
        logs = [
            {
                "tenant_id": tenant_id,
                "scan_sequence": 1,
                "rfid_card_id": "rfid_dup_123",
                "scan_time": datetime.utcnow().isoformat()
            },
            {
                "tenant_id": tenant_id,
                "scan_sequence": 1, # DUPLICATE sequence
                "rfid_card_id": "rfid_dup_123",
                "scan_time": datetime.utcnow().isoformat()
            }
        ]
        
        result = service.sync_offline_device_logs(
            device_id="device_alpha",
            logs=logs
        )
        
        # Enqueued should be 1, skipped duplicate should be 1
        assert result["enqueued"] == 1
        assert result["skipped_duplicates"] == 1
        assert result["processed"] == 1
        assert result["failed"] == 0

    finally:
        db.close()


def test_offline_sync_queue():
    db = SessionLocal()
    try:
        tenant_id = "tenant_test_offline"
        TenantContext.set_tenant_id(tenant_id)
        
        student = StudentDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            first_name="Offline",
            last_name="Student",
            rfid_card_id="rfid_offline_123"
        )
        db.add(student)
        db.commit()

        from src.domain.attendance.presentation.api import get_service
        service = get_service(db)
        
        # Log is 10 minutes (600s) older than server sync time (triggering AttendanceDeviceOffline outbox event)
        old_time = datetime.utcnow() - timedelta(minutes=10)
        logs = [
            {
                "tenant_id": tenant_id,
                "scan_sequence": 5,
                "rfid_card_id": "rfid_offline_123",
                "scan_time": old_time.isoformat()
            }
        ]
        
        result = service.sync_offline_device_logs(
            device_id="device_offline_beta",
            logs=logs
        )
        
        assert result["processed"] == 1
        
        # Verify queue state is synced
        q_item = db.query(AttendanceDeviceQueueModel).filter(
            AttendanceDeviceQueueModel.device_id == "device_offline_beta",
            AttendanceDeviceQueueModel.scan_sequence == 5
        ).first()
        assert q_item.sync_status == "SYNCED"
        assert q_item.server_timestamp is not None
        
        # Verify AttendanceDeviceOffline outbox message emitted
        outbox = db.query(OutboxMessage).filter(
            OutboxMessage.event_type == "AttendanceDeviceOffline"
        ).first()
        assert outbox is not None
        assert outbox.payload["payload"]["device_id"] == "device_offline_beta"

    finally:
        db.close()


def test_qr_replay_attack():
    db = SessionLocal()
    try:
        tenant_id = "tenant_test_qr"
        TenantContext.set_tenant_id(tenant_id)
        
        student = StudentDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            first_name="QR",
            last_name="Student",
            rfid_card_id="rfid_qr_123"
        )
        db.add(student)
        db.commit()
        
        # Generate token
        nonce = str(uuid.uuid4())
        token = generate_qr_token(tenant_id, student.id, nonce)
        
        # Mock auth
        app.dependency_overrides[require_auth] = mock_auth_token(tenant_id, "student_user", ["student"])
        client = TestClient(app)
        
        # First scan (success)
        res1 = client.post("/api/v1/attendance/qr/scan", json={"token": token})
        assert res1.status_code == 200
        
        # Second scan (replay attempt - should fail with 400 Nonce already scanned)
        res2 = client.post("/api/v1/attendance/qr/scan", json={"token": token})
        assert res2.status_code == 400
        assert "already scanned" in res2.json()["detail"]

    finally:
        app.dependency_overrides.pop(require_auth, None)
        db.close()


def test_expired_qr_code():
    db = SessionLocal()
    try:
        tenant_id = "tenant_test_expired"
        TenantContext.set_tenant_id(tenant_id)
        
        student = StudentDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            first_name="Expired",
            last_name="Student",
            rfid_card_id="rfid_expired_123"
        )
        db.add(student)
        db.commit()
        
        # Generate expired token (expired 10s ago)
        nonce = str(uuid.uuid4())
        token = generate_qr_token(tenant_id, student.id, nonce, expires_in=-10)
        
        app.dependency_overrides[require_auth] = mock_auth_token(tenant_id, "student_user", ["student"])
        client = TestClient(app)
        
        res = client.post("/api/v1/attendance/qr/scan", json={"token": token})
        assert res.status_code == 400
        assert "expired" in res.json()["detail"]

    finally:
        app.dependency_overrides.pop(require_auth, None)
        db.close()


def test_tenant_isolation():
    db = SessionLocal()
    try:
        # Create student in Tenant A
        tenant_A = "tenant_A"
        student_A = StudentDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_A,
            first_name="TenantA",
            last_name="Student",
            rfid_card_id="rfid_a_123"
        )
        db.add(student_A)
        db.commit()

        # Try to scan Tenant A's student QR under Tenant B auth context
        tenant_B = "tenant_B"
        nonce = str(uuid.uuid4())
        # Generate QR token signed for Tenant A
        token_A = generate_qr_token(tenant_A, student_A.id, nonce)
        
        # Authenticated as Tenant B
        app.dependency_overrides[require_auth] = mock_auth_token(tenant_B, "student_user", ["student"])
        client = TestClient(app)
        
        res = client.post("/api/v1/attendance/qr/scan", json={"token": token_A})
        assert res.status_code == 403
        assert "Cross-tenant" in res.json()["detail"]

    finally:
        app.dependency_overrides.pop(require_auth, None)
        db.close()


def test_rbac_validation():
    # Attempt to submit a correction as student (unauthorized, only teacher allowed)
    app.dependency_overrides[require_auth] = mock_auth_token("tenant_rbac", "student_user", ["student"])
    client = TestClient(app)
    
    # Corrections endpoint requires teacher role
    res = client.post("/api/v1/attendance/records/rec123/corrections", json={
        "new_status": "PRESENT",
        "reason": "Mistake"
    })
    assert res.status_code == 403
    app.dependency_overrides.pop(require_auth, None)


def test_concurrent_attendance_scans():
    db = SessionLocal()
    try:
        tenant_id = "tenant_test_concurrent"
        TenantContext.set_tenant_id(tenant_id)
        
        student = StudentDB(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            first_name="Concurrent",
            last_name="Student",
            rfid_card_id="rfid_concurrent_123"
        )
        db.add(student)
        db.commit()

        app.dependency_overrides[require_auth] = mock_auth_token(tenant_id, "teacher_user", ["teacher"])
        client = TestClient(app)
        
        results = []
        errors = []

        # Send simultaneous device scan uploads for the same log sequence of the student
        def call_scan(seq):
            try:
                res = client.post("/api/v1/attendance/devices/scan", json={
                    "device_id": "device_con",
                    "logs": [
                        {
                            "scan_sequence": seq,
                            "rfid_card_id": "rfid_concurrent_123",
                            "scan_time": datetime.utcnow().isoformat(),
                            "tenant_id": tenant_id
                        }
                    ]
                })
                results.append(res)
            except Exception as e:
                errors.append(e)

        # Fire 5 concurrent threads executing the same sequence to trigger distributed lock logic
        threads = [threading.Thread(target=call_scan, args=(10,)) for _ in range(5)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        # One request must succeed, other overlapping requests must be rejected with 409 Conflict/error or skipped as duplicate
        successes = [r for r in results if r.status_code == 200]
        conflicts = [r for r in results if r.status_code == 409]
        
        assert len(successes) >= 1
        # The sum of successfully completed logs and locks must cover the requests
        assert len(successes) + len(conflicts) == 5

    finally:
        app.dependency_overrides.pop(require_auth, None)
        db.close()
