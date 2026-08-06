import pytest
import uuid
from datetime import datetime, UTC, timedelta
from fastapi.testclient import TestClient
from src.main import app
from src.shared.events.outbox import SessionLocal
from src.domain.hr.infrastructure.models import EmployeeModel
from src.shared.unit_of_work import UnitOfWork
from src.domain.academics.infrastructure.models import (
    AcademicYearDB, SectionSubjectDB
)
from src.domain.academics.application.services import (
    AcademicYearService, CampusService, AcademicClassService, AcademicSectionService, SubjectService
)
from src.domain.academics.application.schemas import (
    AcademicYearCreate, CampusCreate, AcademicClassCreate, AcademicSectionCreate, SubjectCreate
)
from src.shared.auth.tenant import TenantContext, UserContext

client = TestClient(app)
TEST_TENANT = "test_tenant"
TEST_USER = "test_admin_user"


@pytest.fixture(autouse=True)
def setup_contexts():
    TenantContext.set_tenant_id(TEST_TENANT)
    UserContext.set_user_id(TEST_USER)
    yield
    TenantContext.set_tenant_id(None)
    UserContext.set_user_id(None)


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def base_data(db_session):
    uow = UnitOfWork(SessionLocal)
    suffix = uuid.uuid4().hex[:6]

    # 1. Campus
    campus = CampusService(uow).create(CampusCreate(name=f"Campus-{suffix}"))

    # 2. Class
    cls = AcademicClassService(uow).create(AcademicClassCreate(name=f"Class-{suffix}", campus_id=campus.id))

    # 3. Section
    section = AcademicSectionService(uow).create(AcademicSectionCreate(
        name=f"Sec-{suffix}", academic_class_id=cls.id, capacity=30
    ))

    # 4. Academic Year
    year = AcademicYearService(uow).create(AcademicYearCreate(
        name=f"Year-{suffix}", start_date="2026-01-01", end_date="2026-12-31"
    ))
    with uow:
        year_db = uow.session.query(AcademicYearDB).filter_by(id=year.id).first()
        year_db.status = "ACTIVE"
        uow.commit()

    # 5. Subject
    subj = SubjectService(uow).create(SubjectCreate(
        name=f"Math-{suffix}", code=f"MTH-{suffix}", type="CORE", credit_hours=4.0
    ))

    # 6. SectionSubject Mapping
    ss_id = str(uuid.uuid4())
    now = datetime.now(UTC).replace(tzinfo=None)
    with uow:
        ss = SectionSubjectDB(
            id=ss_id, tenant_id=TEST_TENANT, section_id=section.id, subject_id=subj.id,
            created_at=now, updated_at=now, version=1
        )
        uow.session.add(ss)
        uow.commit()

    # 7. Teachers
    teacher_a_id = str(uuid.uuid4())
    teacher_a = EmployeeModel(
        id=teacher_a_id, tenant_id=TEST_TENANT, first_name="John", last_name="Doe",
        email=f"john.doe.{teacher_a_id[:6]}@school.edu", department="Mathematics",
        designation="TEACHER", status="ACTIVE"
    )
    db_session.add(teacher_a)

    teacher_b_id = str(uuid.uuid4())
    teacher_b = EmployeeModel(
        id=teacher_b_id, tenant_id=TEST_TENANT, first_name="Jane", last_name="Smith",
        email=f"jane.smith.{teacher_b_id[:6]}@school.edu", department="Mathematics",
        designation="TEACHER", status="ACTIVE"
    )
    db_session.add(teacher_b)

    db_session.commit()

    return {
        "year_id": year.id,
        "campus_id": campus.id,
        "class_id": cls.id,
        "section_id": section.id,
        "subject_id": subj.id,
        "section_subject_id": ss_id,
        "teacher_a_id": teacher_a_id,
        "teacher_b_id": teacher_b_id
    }


def test_class_teacher_assignment_flow(base_data):
    # 1. Assign Class Teacher A
    dto = {
        "teacher_id": base_data["teacher_a_id"],
        "section_id": base_data["section_id"],
        "academic_year_id": base_data["year_id"],
        "class_id": base_data["class_id"],
        "priority": 1,
        "notes": "Original Class Teacher",
        "effective_from": datetime.now(UTC).isoformat(),
        "effective_to": (datetime.now(UTC) + timedelta(days=100)).isoformat()
    }
    res = client.post("/api/v1/academics/class-teachers", json=dto)
    assert res.status_code == 201, res.text
    assignment = res.json()
    assert assignment["teacher_id"] == base_data["teacher_a_id"]
    assert assignment["priority"] == 1
    assert assignment["version"] == 1

    # 2. Try overlapping assignment for Class Teacher B
    dto_overlap = {
        "teacher_id": base_data["teacher_b_id"],
        "section_id": base_data["section_id"],
        "academic_year_id": base_data["year_id"],
        "class_id": base_data["class_id"],
        "priority": 1,
        "effective_from": (datetime.now(UTC) + timedelta(days=10)).isoformat(),
        "effective_to": (datetime.now(UTC) + timedelta(days=50)).isoformat()
    }
    res_overlap = client.post("/api/v1/academics/class-teachers", json=dto_overlap)
    assert res_overlap.status_code == 400
    assert "overlapping" in res_overlap.text

    # 3. Retrieve assignment
    res_get = client.get(f"/api/v1/academics/class-teachers/{assignment['id']}")
    assert res_get.status_code == 200
    assert res_get.json()["notes"] == "Original Class Teacher"

    # 4. Relieve with concurrency error (wrong version)
    dto_relieve_err = {
        "assignment_id": assignment["id"],
        "version": 999,
        "reason": "Wrong version test"
    }
    res_relieve_err = client.post("/api/v1/academics/class-teachers/relieve", json=dto_relieve_err)
    assert res_relieve_err.status_code == 409
    assert "conflict" in res_relieve_err.text.lower()

    # 5. Relieve successfully
    dto_relieve = {
        "assignment_id": assignment["id"],
        "version": 1,
        "reason": "Change of duties"
    }
    res_relieve = client.post("/api/v1/academics/class-teachers/relieve", json=dto_relieve)
    assert res_relieve.status_code == 200
    assert res_relieve.json()["status"] == "RELIEVED"


def test_subject_teacher_substitution_flow(base_data):
    # 1. Assign Original Subject Teacher A for slot Monday Period 1 (day_of_week=1, period_number=1)
    dto = {
        "teacher_id": base_data["teacher_a_id"],
        "section_subject_id": base_data["section_subject_id"],
        "academic_year_id": base_data["year_id"],
        "day_of_week": 1,
        "period_number": 1,
        "priority": 1,
        "notes": "Original Subject Teacher",
        "effective_from": datetime.now(UTC).isoformat(),
        "effective_to": (datetime.now(UTC) + timedelta(days=100)).isoformat()
    }
    res = client.post("/api/v1/academics/subject-teachers", json=dto)
    assert res.status_code == 201, res.text
    orig_assignment = res.json()

    # 2. Try overlapping assignment for same slot
    dto_overlap = {
        "teacher_id": base_data["teacher_b_id"],
        "section_subject_id": base_data["section_subject_id"],
        "academic_year_id": base_data["year_id"],
        "day_of_week": 1,
        "period_number": 1,
        "priority": 1,
        "effective_from": datetime.now(UTC).isoformat(),
        "effective_to": (datetime.now(UTC) + timedelta(days=100)).isoformat()
    }
    res_overlap = client.post("/api/v1/academics/subject-teachers", json=dto_overlap)
    assert res_overlap.status_code == 400

    # 3. Create Substitute Assignment with higher priority (2) referencing original
    dto_sub = {
        "teacher_id": base_data["teacher_b_id"],
        "section_subject_id": base_data["section_subject_id"],
        "academic_year_id": base_data["year_id"],
        "day_of_week": 1,
        "period_number": 1,
        "priority": 2,
        "is_substitute": True,
        "substitute_for_id": orig_assignment["id"],
        "effective_from": datetime.now(UTC).isoformat(),
        "effective_to": (datetime.now(UTC) + timedelta(days=10)).isoformat()
    }
    res_sub = client.post("/api/v1/academics/subject-teachers", json=dto_sub)
    assert res_sub.status_code == 201, res_sub.text
    sub_assignment = res_sub.json()
    assert sub_assignment["is_substitute"] is True
    assert sub_assignment["priority"] == 2

    # 4. Verify Original Assignment status is updated to SUBSTITUTED
    res_orig_get = client.get(f"/api/v1/academics/subject-teachers/{orig_assignment['id']}")
    assert res_orig_get.json()["status"] == "SUBSTITUTED"

    # 5. Restore substituted teacher
    res_restore = client.post(f"/api/v1/academics/subject-teachers/{sub_assignment['id']}/restore?version=1")
    assert res_restore.status_code == 200

    # Verify Substitute status is RELIEVED and Original is ACTIVE again
    res_sub_get = client.get(f"/api/v1/academics/subject-teachers/{sub_assignment['id']}")
    assert res_sub_get.json()["status"] == "RELIEVED"

    res_orig_get_re = client.get(f"/api/v1/academics/subject-teachers/{orig_assignment['id']}")
    assert res_orig_get_re.json()["status"] == "ACTIVE"


def test_workload_and_availability_flow(base_data):
    # 1. Initialize workload
    dto_workload = {
        "teacher_id": base_data["teacher_a_id"],
        "academic_year_id": base_data["year_id"],
        "max_weekly_periods": 20,
        "workload_category": "TEACHING_PERIODS"
    }
    res = client.post("/api/v1/academics/teachers/workload", json=dto_workload)
    assert res.status_code == 201, res.text
    workload = res.json()
    assert workload["max_weekly_periods"] == 20
    assert workload["remaining_periods"] == 20

    # 2. Update workload capacity
    res_update = client.put(
        f"/api/v1/academics/teachers/workload/{base_data['teacher_a_id']}/{base_data['year_id']}"
        f"?max_weekly_periods=25&version=1"
    )
    assert res_update.status_code == 200
    assert res_update.json()["max_weekly_periods"] == 25
    assert res_update.json()["remaining_periods"] == 25

    # 3. Set availability slot to LEAVE
    dto_avail = {
        "teacher_id": base_data["teacher_a_id"],
        "academic_year_id": base_data["year_id"],
        "day_of_week": 2,
        "period_number": 3,
        "availability_status": "LEAVE",
        "reason": "Sabbatical",
        "recurrence_type": "ONE_TIME",
        "availability_type": "SLOT"
    }
    res_avail = client.post("/api/v1/academics/teachers/availability", json=dto_avail)
    assert res_avail.status_code == 200
    assert res_avail.json()["availability_status"] == "LEAVE"

    # 4. Attempting to assign subject teacher during LEAVE should fail
    dto_assign_fail = {
        "teacher_id": base_data["teacher_a_id"],
        "section_subject_id": base_data["section_subject_id"],
        "academic_year_id": base_data["year_id"],
        "day_of_week": 2,
        "period_number": 3,
        "priority": 1
    }
    res_fail = client.post("/api/v1/academics/subject-teachers", json=dto_assign_fail)
    assert res_fail.status_code == 400
    assert "LEAVE" in res_fail.text


def test_timeline_search_and_analytics(base_data):
    # Assign a Class Teacher to populate timeline data
    dto_class = {
        "teacher_id": base_data["teacher_a_id"],
        "section_id": base_data["section_id"],
        "academic_year_id": base_data["year_id"],
        "class_id": base_data["class_id"],
        "priority": 1
    }
    client.post("/api/v1/academics/class-teachers", json=dto_class)

    # 1. Timeline endpoint
    res_timeline = client.get(f"/api/v1/academics/teachers/{base_data['teacher_a_id']}/timeline")
    assert res_timeline.status_code == 200
    timeline = res_timeline.json()
    assert timeline["teacher_id"] == base_data["teacher_a_id"]
    assert len(timeline["class_assignments"]) == 1

    # 2. Search endpoint
    res_search = client.get(
        f"/api/v1/academics/teachers/assignments/search?teacher_id={base_data['teacher_a_id']}"
    )
    assert res_search.status_code == 200
    results = res_search.json()
    assert len(results["class_assignments"]) == 1

    # 3. Analytics Dashboard
    res_dashboard = client.get(
        f"/api/v1/academics/teachers/analytics/dashboard?academic_year_id={base_data['year_id']}"
    )
    assert res_dashboard.status_code == 200
    dash = res_dashboard.json()
    assert dash["academic_year_id"] == base_data["year_id"]
    assert dash["active_class_teachers_count"] == 1


def test_history_immutability(base_data, db_session):
    from src.domain.academics.infrastructure.models import TeacherAssignmentHistoryDB
    
    # 1. Create a history record
    hist = TeacherAssignmentHistoryDB(
        id=str(uuid.uuid7()),
        tenant_id=TEST_TENANT,
        assignment_type="CLASS_TEACHER",
        assignment_id=str(uuid.uuid7()),
        teacher_id=base_data["teacher_a_id"],
        action="ASSIGNED",
        previous_status=None,
        new_status="ACTIVE",
        changed_at=datetime.now(UTC).replace(tzinfo=None),
        created_at=datetime.now(UTC).replace(tzinfo=None),
        updated_at=datetime.now(UTC).replace(tzinfo=None),
        created_by="system",
        updated_by="system",
        version=1
    )
    db_session.add(hist)
    db_session.commit()

    # 2. Attempt to update history record -> Should raise ValueError
    hist.new_status = "RELIEVED"
    with pytest.raises(ValueError, match="immutable and cannot be updated"):
        db_session.commit()
    db_session.rollback()

    # 3. Attempt to delete history record -> Should raise ValueError
    db_session.delete(hist)
    with pytest.raises(ValueError, match="immutable and cannot be deleted"):
        db_session.commit()
    db_session.rollback()
