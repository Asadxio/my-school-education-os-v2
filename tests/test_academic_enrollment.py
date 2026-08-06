import pytest
import uuid
from datetime import datetime, UTC
from src.shared.unit_of_work import UnitOfWork
from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.shared.auth.tenant import TenantContext, UserContext
from src.domain.students.infrastructure.models import StudentDB
from src.domain.academics.infrastructure.models import AcademicYearDB, AcademicEnrollmentDB
from src.domain.academics.application.services import (
    AcademicEnrollmentService, StudentPromotionService,
    StudentTransferService, StudentWithdrawalService,
    CampusService, AcademicClassService, AcademicSectionService, AcademicYearService
)
from src.domain.academics.application.schemas import (
    AcademicEnrollmentCreate, StudentPromotionCreate,
    StudentTransferCreate, StudentWithdrawalCreate,
    CampusCreate, AcademicClassCreate, AcademicSectionCreate, AcademicYearCreate
)

@pytest.fixture(autouse=True)
def setup_contexts():
    TenantContext.set_tenant_id("test_tenant_3")
    UserContext.set_user_id("test_user_3")
    yield
    TenantContext.set_tenant_id(None)
    UserContext.set_user_id(None)

@pytest.fixture
def uow():
    return UnitOfWork(SessionLocal)

@pytest.fixture
def test_student(uow):
    with uow:
        # Create a test student record to satisfy FK checks
        student_id = str(uuid.uuid7())
        student = StudentDB(
            id=student_id,
            tenant_id="test_tenant_3",
            first_name="Harry",
            last_name="Potter",
            admission_number=f"ADM-{uuid.uuid4().hex}",
            status="ACTIVE"
        )
        uow.session.add(student)
        uow.commit()
        return student_id

def test_active_enrollment_exclusivity(uow, test_student):
    # Setup campus, class, section, and year
    campus = CampusService(uow).create(CampusCreate(name="Gryffindor Campus"))
    grade = AcademicClassService(uow).create(AcademicClassCreate(name="Year 1", campus_id=campus.id))
    sec = AcademicSectionService(uow).create(AcademicSectionCreate(name="Section G", academic_class_id=grade.id, capacity=30))
    year = AcademicYearService(uow).create(AcademicYearCreate(name="2026-2027", start_date="2026-01-01", end_date="2026-12-31"))

    # Actively set year status to ACTIVE to bypass validation status
    with uow:
        year_db = uow.session.query(AcademicYearDB).filter_by(id=year.id).first()
        year_db.status = "ACTIVE"
        uow.commit()

    enrollment_svc = AcademicEnrollmentService(uow)

    # 1. Create first enrollment
    dto = AcademicEnrollmentCreate(
        student_id=test_student, academic_year_id=year.id, class_id=grade.id, section_id=sec.id
    )
    enrollment = enrollment_svc.create(dto)
    assert enrollment.id is not None
    assert enrollment.roll_number == "1"  # first allocated roll number

    # 2. Attempting to create duplicate active enrollment in same year throws ValueError
    with pytest.raises(ValueError, match="Student already has an active enrollment for this academic year"):
        enrollment_svc.create(dto)

def test_roll_number_allocation_and_uniqueness(uow):
    # Setup campus, class, section, year
    campus = CampusService(uow).create(CampusCreate(name="Slytherin Campus"))
    grade = AcademicClassService(uow).create(AcademicClassCreate(name="Year 2", campus_id=campus.id))
    sec = AcademicSectionService(uow).create(AcademicSectionCreate(name="Section S", academic_class_id=grade.id, capacity=30))
    year = AcademicYearService(uow).create(AcademicYearCreate(name="2027-2028", start_date="2027-01-01", end_date="2027-12-31"))

    with uow:
        year_db = uow.session.query(AcademicYearDB).filter_by(id=year.id).first()
        year_db.status = "ACTIVE"
        
        # Create two students
        s1_id = str(uuid.uuid7())
        s1 = StudentDB(id=s1_id, tenant_id="test_tenant_3", first_name="Draco", last_name="Malfoy", admission_number=f"ADM-{uuid.uuid4().hex}", status="ACTIVE")
        uow.session.add(s1)

        s2_id = str(uuid.uuid7())
        s2 = StudentDB(id=s2_id, tenant_id="test_tenant_3", first_name="Blaise", last_name="Zabini", admission_number=f"ADM-{uuid.uuid4().hex}", status="ACTIVE")
        uow.session.add(s2)
        uow.commit()

    enrollment_svc = AcademicEnrollmentService(uow)

    # Allocate student 1
    e1 = enrollment_svc.create(AcademicEnrollmentCreate(
        student_id=s1_id, academic_year_id=year.id, class_id=grade.id, section_id=sec.id
    ))
    assert e1.roll_number == "1"

    # Allocate student 2
    e2 = enrollment_svc.create(AcademicEnrollmentCreate(
        student_id=s2_id, academic_year_id=year.id, class_id=grade.id, section_id=sec.id
    ))
    assert e2.roll_number == "2"  # sequential check

    # Verify duplicate manual roll number assignment throws ValueError
    s3_id = str(uuid.uuid7())
    with uow:
        s3 = StudentDB(id=s3_id, tenant_id="test_tenant_3", first_name="Pansy", last_name="Parkinson", admission_number=f"ADM-{uuid.uuid4().hex}", status="ACTIVE")
        uow.session.add(s3)
        uow.commit()

    with pytest.raises(ValueError, match="is already assigned in this section"):
        enrollment_svc.create(AcademicEnrollmentCreate(
            student_id=s3_id, academic_year_id=year.id, class_id=grade.id, section_id=sec.id, roll_number="1"
        ))

def test_archived_academic_year_enrollment_fails(uow, test_student):
    campus = CampusService(uow).create(CampusCreate(name="Campus A"))
    grade = AcademicClassService(uow).create(AcademicClassCreate(name="Year 3", campus_id=campus.id))
    sec = AcademicSectionService(uow).create(AcademicSectionCreate(name="Section A", academic_class_id=grade.id, capacity=30))
    year = AcademicYearService(uow).create(AcademicYearCreate(name="2024-2025", start_date="2024-01-01", end_date="2024-12-31"))

    # Set status to ARCHIVED
    with uow:
        year_db = uow.session.query(AcademicYearDB).filter_by(id=year.id).first()
        year_db.status = "ARCHIVED"
        uow.commit()

    enrollment_svc = AcademicEnrollmentService(uow)
    with pytest.raises(ValueError, match="Cannot enroll student into an academic year with status 'ARCHIVED'"):
        enrollment_svc.create(AcademicEnrollmentCreate(
            student_id=test_student, academic_year_id=year.id, class_id=grade.id, section_id=sec.id
        ))

def test_student_transfer_lifecycle(uow, test_student):
    campus1 = CampusService(uow).create(CampusCreate(name="Campus One"))
    campus2 = CampusService(uow).create(CampusCreate(name="Campus Two"))
    grade = AcademicClassService(uow).create(AcademicClassCreate(name="Year 4", campus_id=campus1.id))
    sec = AcademicSectionService(uow).create(AcademicSectionCreate(name="Section 4A", academic_class_id=grade.id, capacity=30))
    year = AcademicYearService(uow).create(AcademicYearCreate(name="Transfer-2026-2027", start_date="2026-01-01", end_date="2026-12-31"))

    with uow:
        year_db = uow.session.query(AcademicYearDB).filter_by(id=year.id).first()
        year_db.status = "ACTIVE"
        uow.commit()

    enroll_svc = AcademicEnrollmentService(uow)
    enrollment = enroll_svc.create(AcademicEnrollmentCreate(
        student_id=test_student, academic_year_id=year.id, class_id=grade.id, section_id=sec.id
    ))
    assert enrollment.status == "ACTIVE"

    # Transfer student external
    transfer_svc = StudentTransferService(uow)
    transfer = transfer_svc.transfer(StudentTransferCreate(
        student_id=test_student,
        transfer_type="EXTERNAL_OUT",
        from_campus_id=campus1.id,
        tc_number="TC100021",
        reason="Moving to another city"
    ))
    assert transfer.id is not None
    assert transfer.tc_issued_on is not None

    # Verify active enrollment status is updated to TRANSFERRED
    updated_enrollment = enroll_svc.get(enrollment.id)
    assert updated_enrollment.status == "TRANSFERRED"
    assert updated_enrollment.left_on is not None

    # Check outbox events published
    with uow:
        events = uow.session.query(OutboxMessage).filter_by(event_type="StudentTransferred").all()
        assert len(events) > 0
        assert events[-1].payload["payload"]["tc_number"] == "TC100021"

def test_student_withdrawal_lifecycle(uow, test_student):
    campus = CampusService(uow).create(CampusCreate(name="Campus X"))
    grade = AcademicClassService(uow).create(AcademicClassCreate(name="Year 5", campus_id=campus.id))
    sec = AcademicSectionService(uow).create(AcademicSectionCreate(name="Section 5A", academic_class_id=grade.id, capacity=30))
    year = AcademicYearService(uow).create(AcademicYearCreate(name="Withdrawal-2026-2027", start_date="2026-01-01", end_date="2026-12-31"))

    with uow:
        year_db = uow.session.query(AcademicYearDB).filter_by(id=year.id).first()
        year_db.status = "ACTIVE"
        uow.commit()

    enroll_svc = AcademicEnrollmentService(uow)
    enrollment = enroll_svc.create(AcademicEnrollmentCreate(
        student_id=test_student, academic_year_id=year.id, class_id=grade.id, section_id=sec.id
    ))

    # Withdraw student
    withdraw_svc = StudentWithdrawalService(uow)
    withdrawal = withdraw_svc.withdraw(StudentWithdrawalCreate(
        student_id=test_student,
        withdrawal_type="DROPOUT",
        reason="Financial difficulties"
    ))
    assert withdrawal.id is not None

    # Verify enrollment changed to withdrawn
    updated_enrollment = enroll_svc.get(enrollment.id)
    assert updated_enrollment.status == "WITHDRAWN"

    with uow:
        events = uow.session.query(OutboxMessage).filter_by(event_type="StudentWithdrawn").all()
        assert len(events) > 0
        assert events[-1].payload["payload"]["withdrawal_type"] == "DROPOUT"

def test_student_promotion_lifecycle(uow, test_student):
    campus = CampusService(uow).create(CampusCreate(name="Campus Prom"))
    grade1 = AcademicClassService(uow).create(AcademicClassCreate(name="Grade 1", campus_id=campus.id))
    grade2 = AcademicClassService(uow).create(AcademicClassCreate(name="Grade 2", campus_id=campus.id))
    sec1 = AcademicSectionService(uow).create(AcademicSectionCreate(name="Sec 1A", academic_class_id=grade1.id, capacity=30))
    sec2 = AcademicSectionService(uow).create(AcademicSectionCreate(name="Sec 2A", academic_class_id=grade2.id, capacity=30))
    
    y1 = AcademicYearService(uow).create(AcademicYearCreate(name="Year 1-2026", start_date="2026-01-01", end_date="2026-12-31"))
    y2 = AcademicYearService(uow).create(AcademicYearCreate(name="Year 2-2027", start_date="2027-01-01", end_date="2027-12-31"))

    with uow:
        y1_db = uow.session.query(AcademicYearDB).filter_by(id=y1.id).first()
        y1_db.status = "ACTIVE"
        y2_db = uow.session.query(AcademicYearDB).filter_by(id=y2.id).first()
        y2_db.status = "ACTIVE"
        uow.commit()

    enroll_svc = AcademicEnrollmentService(uow)
    e1 = enroll_svc.create(AcademicEnrollmentCreate(
        student_id=test_student, academic_year_id=y1.id, class_id=grade1.id, section_id=sec1.id
    ))

    # Promote student
    promo_svc = StudentPromotionService(uow)
    promo = promo_svc.promote(StudentPromotionCreate(
        student_id=test_student,
        from_year_id=y1.id,
        to_year_id=y2.id,
        from_class_id=grade1.id,
        to_class_id=grade2.id,
        from_section_id=sec1.id,
        to_section_id=sec2.id
    ))
    assert promo.id is not None

    # Source enrollment should be COMPLETED
    old_enrollment = enroll_svc.get(e1.id)
    assert old_enrollment.status == "COMPLETED"

    # New enrollment should be ACTIVE in target year
    with uow:
        target_enrollment = uow.session.query(AcademicEnrollmentDB).filter_by(
            student_id=test_student, academic_year_id=y2.id, status="ACTIVE"
        ).first()
        assert target_enrollment is not None
        assert target_enrollment.promotion_reference == promo.id
