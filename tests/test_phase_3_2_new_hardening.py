import uuid
import pytest
from datetime import datetime
from fastapi.testclient import TestClient
from src.main import app
from src.shared.unit_of_work import UnitOfWork
from src.shared.auth.tenant import TenantContext
from src.shared.auth.dependencies import require_auth
from src.domain.academics.infrastructure.models import AcademicYearDB
from src.domain.students.infrastructure.models import StudentDB, StudentSectionHistoryDB, StudentPromotionHistoryDB
from src.shared.domain.enums import StudentStatus

client = TestClient(app)

_TEST_TENANT = "test_tenant"

def make_student_with_section(section_id, **kwargs):
    payload = {
        "first_name": f"Harden-{uuid.uuid4().hex[:6]}",
        "last_name": "Test",
        "section_id": section_id
    }
    payload.update(kwargs)
    res = client.post("/api/v1/students", json=payload)
    assert res.status_code == 201, res.text
    return res.json()

def test_promote_student_with_dynamic_active_year():
    """
    Test student promotion deriving active academic year from academics_years DB.
    """
    TenantContext.set_tenant_id(_TEST_TENANT)
    uow = UnitOfWork()
    
    # 1. Setup active academic year in database
    year_name = f"YEAR-{uuid.uuid4().hex[:4].upper()}"
    with uow:
        # Check if already exists or create new
        ay = AcademicYearDB(
            id=str(uuid.uuid7()),
            tenant_id=_TEST_TENANT,
            name=year_name,
            start_date=datetime(2026, 1, 1),
            end_date=datetime(2026, 12, 31),
            status="ACTIVE",
            is_active=1
        )
        uow.session.add(ay)
        uow.commit()
        
    # 2. Create student
    s = make_student_with_section("sec_from_1")
    sid = s["id"]
    
    # 3. Promote without passing academic_year — should derive active year from DB
    res = client.post(f"/api/v1/students/{sid}/promote", params={"target_section_id": "sec_to_1"})
    assert res.status_code == 200
    
    # 4. Verify promotion history record was written with the active year name
    TenantContext.set_tenant_id(_TEST_TENANT)
    with uow:
        hist = uow.session.query(StudentPromotionHistoryDB).filter_by(
            student_id=sid,
            to_section_id="sec_to_1"
        ).first()
        assert hist is not None
        assert hist.academic_year == year_name
        
        # Verify section history record was also written
        sec_hist = uow.session.query(StudentSectionHistoryDB).filter_by(
            student_id=sid,
            section_id="sec_to_1"
        ).first()
        assert sec_hist is not None

def test_promote_student_with_custom_year_override():
    """
    Test student promotion passing a custom academic_year parameter.
    """
    TenantContext.set_tenant_id(_TEST_TENANT)
    s = make_student_with_section("sec_from_2")
    sid = s["id"]
    
    res = client.post(f"/api/v1/students/{sid}/promote", params={
        "target_section_id": "sec_to_2",
        "academic_year": "CUSTOM-YEAR-2027"
    })
    assert res.status_code == 200
    
    TenantContext.set_tenant_id(_TEST_TENANT)
    uow = UnitOfWork()
    with uow:
        hist = uow.session.query(StudentPromotionHistoryDB).filter_by(
            student_id=sid,
            to_section_id="sec_to_2"
        ).first()
        assert hist is not None
        assert hist.academic_year == "CUSTOM-YEAR-2027"

def test_bulk_promote_students_with_year():
    """
    Test bulk promotion writing history records with derived or custom year.
    """
    TenantContext.set_tenant_id(_TEST_TENANT)
    s1 = make_student_with_section("sec_orig_bulk")
    s2 = make_student_with_section("sec_orig_bulk")
    ids = [s1["id"], s2["id"]]
    
    res = client.post("/api/v1/students/bulk/promote", json={
        "student_ids": ids,
        "target_section_id": "sec_target_bulk",
        "academic_year": "BULK-YEAR-99"
    })
    assert res.status_code == 200
    
    TenantContext.set_tenant_id(_TEST_TENANT)
    uow = UnitOfWork()
    with uow:
        for sid in ids:
            hist = uow.session.query(StudentPromotionHistoryDB).filter_by(
                student_id=sid,
                to_section_id="sec_target_bulk"
            ).first()
            assert hist is not None
            assert hist.academic_year == "BULK-YEAR-99"
            
            sec_hist = uow.session.query(StudentSectionHistoryDB).filter_by(
                student_id=sid,
                section_id="sec_target_bulk"
            ).first()
            assert sec_hist is not None

def test_transfer_class_records_history():
    """
    Test that transfer_class API records section history.
    """
    TenantContext.set_tenant_id(_TEST_TENANT)
    s = make_student_with_section("sec_transfer_orig")
    sid = s["id"]
    
    res = client.post(f"/api/v1/students/{sid}/transfer_class", params={"target_section_id": "sec_transfer_dest"})
    assert res.status_code == 200
    
    TenantContext.set_tenant_id(_TEST_TENANT)
    uow = UnitOfWork()
    with uow:
        hist = uow.session.query(StudentSectionHistoryDB).filter_by(
            student_id=sid,
            section_id="sec_transfer_dest"
        ).first()
        assert hist is not None

def test_analytics_dropout_calculation():
    """
    Verify dropout rate calculation when there is a withdrawn student.
    """
    TenantContext.set_tenant_id(_TEST_TENANT)
    # Create an active student
    s1 = make_student_with_section("sec_active")
    # Create a withdrawn student
    s2 = make_student_with_section("sec_active")
    sid2 = s2["id"]
    
    # Change status of second student to WITHDRAWN
    patch_res = client.patch(f"/api/v1/students/{sid2}", json={"status": "WITHDRAWN"})
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "WITHDRAWN"
    
    res = client.get("/api/v1/students/analytics/ratio")
    assert res.status_code == 200
    data = res.json()
    assert data["total_students"] >= 2
    assert data["dropout_rate"] > 0.0
