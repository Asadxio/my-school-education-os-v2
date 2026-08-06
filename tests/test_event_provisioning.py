import pytest
from unittest.mock import AsyncMock, patch
from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient
from datetime import datetime, UTC
import uuid

from src.main import app
from src.shared.auth.tenant import TenantContext
from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.domain.onboarding.application.wizard_service import OnboardingWizardService
from src.domain.onboarding.infrastructure.models import (
    OnboardingSessionDB, SchoolProfileConfigDB, AcademicYearConfigDB,
    AcademicTermConfigDB, CampusConfigDB, ClassConfigDB, SectionConfigDB,
    SubjectConfigDB, PrincipalConfigDB, StudentConfigDB, ParentConfigDB,
    FeeCategoryConfigDB, FeePlanConfigDB, FeePlanItemConfigDB
)
from src.domain.academics.infrastructure.models import (
    AcademicYearDB, AcademicSessionDB, CampusDB, AcademicClassDB, AcademicSectionDB, SubjectDB
)
from src.domain.students.infrastructure.models import (
    StudentDB, GuardianDB, GuardianStudentDB
)
from src.domain.finance.infrastructure.models import (
    FeeCategoryDB, FeePlanDB, FeePlanItemDB
)
from tests.test_onboarding import drain_outbox

client = TestClient(app)

@pytest.fixture
def clean_db():
    session = SessionLocal()
    # Clean tables
    session.execute(text("DELETE FROM onboarding_sessions"))
    session.execute(text("DELETE FROM wizard_school_profiles"))
    session.execute(text("DELETE FROM wizard_academic_years"))
    session.execute(text("DELETE FROM wizard_academic_terms"))
    session.execute(text("DELETE FROM wizard_campuses"))
    session.execute(text("DELETE FROM wizard_classes"))
    session.execute(text("DELETE FROM wizard_sections"))
    session.execute(text("DELETE FROM wizard_subjects"))
    session.execute(text("DELETE FROM wizard_principals"))
    session.execute(text("DELETE FROM wizard_students"))
    session.execute(text("DELETE FROM wizard_parents"))
    session.execute(text("DELETE FROM wizard_fee_categories"))
    session.execute(text("DELETE FROM wizard_fee_plans"))
    session.execute(text("DELETE FROM wizard_fee_plan_items"))
    
    session.execute(text("DELETE FROM academics_classes"))
    session.execute(text("DELETE FROM academics_sections"))
    session.execute(text("DELETE FROM academics_subjects"))
    session.execute(text("DELETE FROM academics_sessions"))
    session.execute(text("DELETE FROM academics_campuses"))
    session.execute(text("DELETE FROM academics_years"))
    session.execute(text("DELETE FROM students_enrollment"))
    session.execute(text("DELETE FROM guardians"))
    session.execute(text("DELETE FROM guardian_students"))
    session.execute(text("DELETE FROM guardian_contacts"))
    session.execute(text("DELETE FROM finance_fee_categories"))
    session.execute(text("DELETE FROM finance_fee_plans"))
    session.execute(text("DELETE FROM finance_fee_plan_items"))
    session.execute(text("DELETE FROM outbox_messages"))
    session.execute(text("DELETE FROM platform_inbox"))
    session.commit()
    try:
        yield session
    finally:
        session.close()

@patch("src.domain.onboarding.presentation.keycloak_client.KeycloakAdminClient.create_user", new_callable=AsyncMock)
@patch("src.domain.onboarding.presentation.keycloak_client.KeycloakAdminClient.assign_role", new_callable=AsyncMock)
@patch("src.domain.onboarding.presentation.keycloak_client.KeycloakAdminClient.delete_user", new_callable=AsyncMock)
def test_wizard_finish_event_driven_provisioning(mock_delete, mock_assign, mock_create, clean_db: Session):
    session_id = "test-session-123"
    user_id = "admin-user"
    mock_create.return_value = "kc-user-uuid"

    # 1. Create a mock completed onboarding session
    session = OnboardingSessionDB(
        id=session_id,
        status="IN_PROGRESS",
        school_name="Decoupled Academy",
        school_email="admin@decoupled.com",
        owner_user_id=user_id
    )
    clean_db.add(session)
    clean_db.flush()

    # Seed configs
    profile = SchoolProfileConfigDB(
        session_id=session_id,
        school_name="Decoupled Academy",
        display_name="Decoupled Academy",
        school_type="K-12",
        board="CBSE",
        medium="English",
        email="info@decoupled.com",
        phone="1234567890",
        address="123 Academic Way",
        timezone="UTC",
        country="USA",
        state="MA",
        city="Boston"
    )
    clean_db.add(profile)

    yc = AcademicYearConfigDB(id="y1", session_id=session_id, name="Year 2026", start_date=datetime(2026, 1, 1), end_date=datetime(2026, 12, 31))
    clean_db.add(yc)
    clean_db.flush()

    term = AcademicTermConfigDB(academic_year_config_id="y1", name="Term 1", start_date=datetime(2026, 1, 1), end_date=datetime(2026, 6, 30))
    clean_db.add(term)

    campus = CampusConfigDB(id="c1", session_id=session_id, name="North Campus", address="123 Street", contact_info="123456")
    clean_db.add(campus)
    clean_db.flush()

    cls_cfg = ClassConfigDB(id="class1", session_id=session_id, name="Class 1", campus_config_id="c1")
    clean_db.add(cls_cfg)
    clean_db.flush()

    sect_cfg = SectionConfigDB(class_config_id="class1", name="A", capacity=25)
    clean_db.add(sect_cfg)

    sub_cfg = SubjectConfigDB(session_id=session_id, name="Science", code="SCI101", description="General Science")
    clean_db.add(sub_cfg)

    principal = PrincipalConfigDB(session_id=session_id, name="Jane Smith", email="jane@smith.com", phone="123", password="Pass")
    clean_db.add(principal)

    student_cfg = StudentConfigDB(id="stud1", session_id=session_id, first_name="Bobby", last_name="Brown", gender="male", admission_number="A001", roll_number="1", class_name="Class 1", section_name="A")
    clean_db.add(student_cfg)

    parent_cfg = ParentConfigDB(
        session_id=session_id,
        student_config_id="stud1",
        first_name="Marc",
        last_name="Brown",
        relationship_type="father",
        phone="456",
        email="marc@brown.com",
        is_primary=True
    )
    clean_db.add(parent_cfg)

    fee_cat = FeeCategoryConfigDB(id="cat1", session_id=session_id, name="Academic Fee", description="Annual tuition")
    clean_db.add(fee_cat)
    clean_db.flush()

    fee_plan = FeePlanConfigDB(id="plan1", session_id=session_id, name="Standard Plan", description="Yearly payments")
    clean_db.add(fee_plan)
    clean_db.flush()

    fee_item = FeePlanItemConfigDB(fee_plan_config_id="plan1", fee_category_config_id="cat1", amount=1500.0, due_date=datetime(2026, 9, 1))
    clean_db.add(fee_item)
    clean_db.commit()

    # 2. Call finish_onboarding
    tenant_id = OnboardingWizardService.finish_onboarding(clean_db, session_id, user_id)
    assert tenant_id is not None

    # Verify session status is COMPLETED
    assert session.status == "COMPLETED"

    # Verify event stored in outbox
    msg = clean_db.query(OutboxMessage).filter_by(event_type="TenantProvisioned").first()
    assert msg is not None
    assert msg.processed is False

    # Extract target IDs pre-generated
    ac_payload = msg.payload["payload"]["academics_data"]
    target_year_id = ac_payload["years"][0]["target_id"]
    target_class_id = ac_payload["classes"][0]["target_id"]
    target_sect_id = ac_payload["classes"][0]["sections"][0]["target_id"]

    # At this point, Academics/Students/Finance tables must still be EMPTY (decoupled execution!)
    TenantContext.set_tenant_id(tenant_id)
    assert clean_db.query(AcademicYearDB).filter_by(tenant_id=tenant_id).first() is None
    assert clean_db.query(StudentDB).filter_by(tenant_id=tenant_id).first() is None
    assert clean_db.query(FeePlanDB).filter_by(tenant_id=tenant_id).first() is None

    # 3. Process events using drain_outbox
    drain_outbox(clean_db)

    # 4. Verify entities seeded with correct target IDs in DB
    ay = clean_db.query(AcademicYearDB).filter_by(tenant_id=tenant_id).first()
    assert ay is not None
    assert ay.id == target_year_id
    assert ay.name == "Year 2026"

    cls = clean_db.query(AcademicClassDB).filter_by(tenant_id=tenant_id).first()
    assert cls is not None
    assert cls.id == target_class_id
    assert cls.name == "Class 1"

    sec = clean_db.query(AcademicSectionDB).filter_by(tenant_id=tenant_id).first()
    assert sec is not None
    assert sec.id == target_sect_id
    assert sec.name == "A"
    assert sec.capacity == 25

    sub = clean_db.query(SubjectDB).filter_by(tenant_id=tenant_id).first()
    assert sub is not None
    assert sub.name == "Science"

    # Students verified
    student = clean_db.query(StudentDB).filter_by(tenant_id=tenant_id).first()
    assert student is not None
    assert student.first_name == "Bobby"
    assert student.section_id == target_sect_id

    # Guardians verified
    guardian = clean_db.query(GuardianDB).filter_by(tenant_id=tenant_id).first()
    assert guardian is not None
    assert guardian.first_name == "Marc"

    # Finance verified
    fp = clean_db.query(FeePlanDB).filter_by(tenant_id=tenant_id).first()
    assert fp is not None
    assert fp.name == "Standard Plan"
    assert fp.total_amount == 1500.0

    fi = clean_db.query(FeePlanItemDB).filter_by(tenant_id=tenant_id).first()
    assert fi is not None
    assert fi.amount == 1500.0

    # 5. Idempotency test: drain outbox again
    msg.processed = False
    clean_db.commit()
    drain_outbox(clean_db)

    # Count entities again — must NOT double seed
    assert clean_db.query(AcademicYearDB).filter_by(tenant_id=tenant_id).count() == 1
    assert clean_db.query(StudentDB).filter_by(tenant_id=tenant_id).count() == 1
    assert clean_db.query(FeePlanDB).filter_by(tenant_id=tenant_id).count() == 1

    TenantContext.set_tenant_id("test_tenant")
