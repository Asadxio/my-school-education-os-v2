"""
Milestone 5 -- Teacher Assignment Engine
Automated test suite.

Tests:
1. test_only_one_active_class_teacher_per_section
2. test_class_teacher_reassignment_preserves_history
3. test_subject_teacher_requires_valid_section_subject
4. test_period_clash_detection
5. test_workload_cap_enforcement
6. test_teacher_unavailability_blocks_assignment
7. test_relieve_and_reassign_subject_teacher
8. test_assignment_history_is_immutable
"""
import pytest
import uuid
from datetime import datetime, UTC

from src.shared.unit_of_work import UnitOfWork
from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.shared.auth.tenant import TenantContext, UserContext
from src.domain.hr.infrastructure.models import EmployeeModel

from src.domain.academics.infrastructure.models import (
    AcademicYearDB, AcademicClassDB, AcademicSectionDB, CampusDB,
    SubjectDB, SectionSubjectDB,
    ClassTeacherAssignmentDB, SubjectTeacherAssignmentDB,
    TeacherWorkloadDB, TeacherAvailabilityDB, TeacherAssignmentHistoryDB,
)
from src.domain.academics.application.services import (
    ClassTeacherAssignmentService, SubjectTeacherAssignmentService,
    TeacherWorkloadService, TeacherAvailabilityService,
    AcademicYearService, CampusService, AcademicClassService, AcademicSectionService,
)
from src.domain.academics.application.schemas import (
    ClassTeacherAssignmentCreate, ClassTeacherAssignmentRelieve,
    SubjectTeacherAssignmentCreate, SubjectTeacherAssignmentRelieve,
    TeacherWorkloadCreate, TeacherAvailabilityCreate,
    AcademicYearCreate, CampusCreate, AcademicClassCreate, AcademicSectionCreate,
)

TENANT = "test_tenant_m5"
USER   = "test_user_m5"


@pytest.fixture(autouse=True)
def setup_contexts():
    TenantContext.set_tenant_id(TENANT)
    UserContext.set_user_id(USER)
    yield
    TenantContext.set_tenant_id(None)
    UserContext.set_user_id(None)


@pytest.fixture
def uow():
    return UnitOfWork(SessionLocal)


def _make_teacher(uow, suffix="") -> str:
    """Insert a minimal HR employee record and return its ID."""
    tid = str(uuid.uuid4())
    emp = EmployeeModel(
        id=tid,
        tenant_id=TENANT,
        first_name="Prof",
        last_name=f"Teacher{suffix}",
        email=f"teacher{suffix}-{tid[:6]}@school.edu",
        department="ACADEMIC",
        designation="TEACHER",
        status="ACTIVE",
    )
    with uow:
        uow.session.add(emp)
        uow.commit()
    return tid


def _make_academic_context(uow, year_name: str):
    """Create campus, class, section, and active academic year. Return (year, grade, sec)."""
    campus = CampusService(uow).create(CampusCreate(name=f"Campus-{year_name}-{uuid.uuid4().hex[:4]}"))
    grade  = AcademicClassService(uow).create(AcademicClassCreate(name=f"Grade-{year_name}-{uuid.uuid4().hex[:4]}", campus_id=campus.id))
    sec    = AcademicSectionService(uow).create(AcademicSectionCreate(
        name=f"Sec-{year_name}-{uuid.uuid4().hex[:4]}", academic_class_id=grade.id, capacity=30
    ))
    year   = AcademicYearService(uow).create(AcademicYearCreate(
        name=year_name, start_date="2026-01-01", end_date="2026-12-31"
    ))
    with uow:
        year_db = uow.session.query(AcademicYearDB).filter_by(id=year.id).first()
        year_db.status = "ACTIVE"
        uow.commit()
    return year, grade, sec


def _make_section_subject(uow, section_id: str, academic_year_id: str) -> str:
    """Create a subject + SectionSubject mapping and return the SectionSubjectDB id."""
    subj_id = str(uuid.uuid4())   # uuid4 = fully random, avoids timestamp-prefix collision
    ss_id   = str(uuid.uuid4())
    now     = datetime.now(UTC).replace(tzinfo=None)
    with uow:
        subj = SubjectDB(
            id=subj_id, tenant_id=TENANT,
            name=f"Math-{subj_id}",        # full uuid4 guarantees uniqueness
            code=f"MTH-{subj_id[:8]}",     # 8-char random hex suffix
            created_at=now, updated_at=now,
            created_by=USER, updated_by=USER, version=1,
        )
        ss = SectionSubjectDB(
            id=ss_id, tenant_id=TENANT,
            section_id=section_id,
            subject_id=subj_id,
            created_at=now, updated_at=now,
            created_by=USER, updated_by=USER, version=1,
        )
        uow.session.add(subj)
        uow.session.add(ss)
        uow.commit()
    return ss_id




# ─────────────────────────────────────────────────────────────────────────────
# TEST 1 — Only one ACTIVE class teacher per section
# ─────────────────────────────────────────────────────────────────────────────
def test_only_one_active_class_teacher_per_section(uow):
    year, grade, sec = _make_academic_context(uow, f"CT-Year-{uuid.uuid4().hex[:4]}")
    t1 = _make_teacher(uow, "A")
    t2 = _make_teacher(uow, "B")

    svc = ClassTeacherAssignmentService(uow)

    # Assign first teacher — must succeed
    a1 = svc.assign(ClassTeacherAssignmentCreate(
        teacher_id=t1, section_id=sec.id, academic_year_id=year.id, class_id=grade.id
    ))
    assert a1.id is not None
    assert a1.status == "ACTIVE"

    # Assigning a second teacher to the same section without relieving the first must fail
    with pytest.raises(ValueError, match="Section already has an active Class Teacher"):
        svc.assign(ClassTeacherAssignmentCreate(
            teacher_id=t2, section_id=sec.id, academic_year_id=year.id, class_id=grade.id
        ))


# ─────────────────────────────────────────────────────────────────────────────
# TEST 2 — Relieve and reassign preserves history
# ─────────────────────────────────────────────────────────────────────────────
def test_class_teacher_reassignment_preserves_history(uow):
    year, grade, sec = _make_academic_context(uow, f"Reassign-{uuid.uuid4().hex[:4]}")
    t1 = _make_teacher(uow, "C")
    t2 = _make_teacher(uow, "D")

    svc = ClassTeacherAssignmentService(uow)

    # Assign t1
    a1 = svc.assign(ClassTeacherAssignmentCreate(
        teacher_id=t1, section_id=sec.id, academic_year_id=year.id, class_id=grade.id
    ))

    # Relieve t1
    relieved = svc.relieve(ClassTeacherAssignmentRelieve(assignment_id=a1.id, reason="Transferred"))
    assert relieved.status == "RELIEVED"
    assert relieved.relieved_on is not None

    # Now assign t2
    a2 = svc.assign(ClassTeacherAssignmentCreate(
        teacher_id=t2, section_id=sec.id, academic_year_id=year.id, class_id=grade.id
    ))
    assert a2.status == "ACTIVE"

    # Verify history records exist for both ASSIGNED and RELIEVED actions
    with uow:
        history = uow.session.query(TeacherAssignmentHistoryDB).filter_by(
            tenant_id=TENANT, assignment_id=a1.id
        ).all()
        actions = {h.action for h in history}
        assert "ASSIGNED" in actions
        assert "RELIEVED" in actions

    # Verify outbox events published
    with uow:
        assigned_events = uow.session.query(OutboxMessage).filter_by(
            event_type="ClassTeacherAssigned"
        ).all()
        assert len(assigned_events) >= 2  # t1 and t2

        relieved_events = uow.session.query(OutboxMessage).filter_by(
            event_type="ClassTeacherRelieved"
        ).all()
        assert len(relieved_events) >= 1


# ─────────────────────────────────────────────────────────────────────────────
# TEST 3 — Subject teacher requires valid SectionSubject mapping
# ─────────────────────────────────────────────────────────────────────────────
def test_subject_teacher_requires_valid_section_subject(uow):
    year, grade, sec = _make_academic_context(uow, f"SS-Validate-{uuid.uuid4().hex[:4]}")
    teacher = _make_teacher(uow, "E")

    svc = SubjectTeacherAssignmentService(uow)

    with pytest.raises(ValueError, match="SectionSubject mapping not found"):
        svc.assign(SubjectTeacherAssignmentCreate(
            teacher_id=teacher,
            section_subject_id="non-existent-ss-id",
            academic_year_id=year.id,
        ))


# ─────────────────────────────────────────────────────────────────────────────
# TEST 4 — Period clash detection
# ─────────────────────────────────────────────────────────────────────────────
def test_period_clash_detection(uow):
    year, grade, sec = _make_academic_context(uow, f"Clash-{uuid.uuid4().hex[:4]}")
    teacher = _make_teacher(uow, "F")

    ss1 = _make_section_subject(uow, sec.id, year.id)

    # Create a second section for the same year to assign the second subject
    sec2 = AcademicSectionService(uow).create(AcademicSectionCreate(
        name=f"Sec2-{uuid.uuid4().hex[:4]}", academic_class_id=grade.id, capacity=30
    ))
    ss2 = _make_section_subject(uow, sec2.id, year.id)

    svc = SubjectTeacherAssignmentService(uow)

    # Assign teacher to ss1 at day=0, period=1
    a1 = svc.assign(SubjectTeacherAssignmentCreate(
        teacher_id=teacher, section_subject_id=ss1, academic_year_id=year.id,
        day_of_week=0, period_number=1
    ))
    assert a1.status == "ACTIVE"

    # Assigning the same teacher to ss2 at same day=0, period=1 must fail with PERIOD_CLASH
    with pytest.raises(ValueError, match="already assigned to another subject at day=0, period=1"):
        svc.assign(SubjectTeacherAssignmentCreate(
            teacher_id=teacher, section_subject_id=ss2, academic_year_id=year.id,
            day_of_week=0, period_number=1
        ))


# ─────────────────────────────────────────────────────────────────────────────
# TEST 5 — Workload cap enforcement
# ─────────────────────────────────────────────────────────────────────────────
def test_workload_cap_enforcement(uow):
    year, grade, sec = _make_academic_context(uow, f"Workload-{uuid.uuid4().hex[:4]}")
    teacher = _make_teacher(uow, "G")

    # Initialize workload with max = 1 period per week
    wl_svc = TeacherWorkloadService(uow)
    wl_svc.initialize(TeacherWorkloadCreate(
        teacher_id=teacher, academic_year_id=year.id, max_weekly_periods=1
    ))

    # Manually set total_periods_per_week = 1 (simulating teacher already at cap)
    with uow:
        wl = uow.session.query(TeacherWorkloadDB).filter_by(
            tenant_id=TENANT, teacher_id=teacher, academic_year_id=year.id
        ).first()
        wl.total_periods_per_week = 1
        uow.commit()

    ss = _make_section_subject(uow, sec.id, year.id)
    svc = SubjectTeacherAssignmentService(uow)

    with pytest.raises(ValueError, match="would exceed max"):
        svc.assign(SubjectTeacherAssignmentCreate(
            teacher_id=teacher, section_subject_id=ss, academic_year_id=year.id,
            day_of_week=1, period_number=2
        ))


# ─────────────────────────────────────────────────────────────────────────────
# TEST 6 — Teacher unavailability blocks assignment
# ─────────────────────────────────────────────────────────────────────────────
def test_teacher_unavailability_blocks_assignment(uow):
    year, grade, sec = _make_academic_context(uow, f"Unavail-{uuid.uuid4().hex[:4]}")
    teacher = _make_teacher(uow, "H")

    # Mark the teacher as LEAVE at day=2, period=3
    av_svc = TeacherAvailabilityService(uow)
    av_svc.set_availability(TeacherAvailabilityCreate(
        teacher_id=teacher, academic_year_id=year.id,
        day_of_week=2, period_number=3,
        availability_status="LEAVE",
        reason="Medical leave"
    ))

    ss = _make_section_subject(uow, sec.id, year.id)
    svc = SubjectTeacherAssignmentService(uow)

    with pytest.raises(ValueError, match="LEAVE"):
        svc.assign(SubjectTeacherAssignmentCreate(
            teacher_id=teacher, section_subject_id=ss, academic_year_id=year.id,
            day_of_week=2, period_number=3
        ))


# ─────────────────────────────────────────────────────────────────────────────
# TEST 7 — Relieve subject teacher and workload decrements
# ─────────────────────────────────────────────────────────────────────────────
def test_relieve_and_reassign_subject_teacher(uow):
    year, grade, sec = _make_academic_context(uow, f"Relieve-ST-{uuid.uuid4().hex[:4]}")
    t1 = _make_teacher(uow, "I")
    t2 = _make_teacher(uow, "J")

    wl_svc = TeacherWorkloadService(uow)
    wl_svc.initialize(TeacherWorkloadCreate(teacher_id=t1, academic_year_id=year.id, max_weekly_periods=30))
    wl_svc.initialize(TeacherWorkloadCreate(teacher_id=t2, academic_year_id=year.id, max_weekly_periods=30))

    ss = _make_section_subject(uow, sec.id, year.id)
    svc = SubjectTeacherAssignmentService(uow)

    # Assign t1 with a fixed period
    a1 = svc.assign(SubjectTeacherAssignmentCreate(
        teacher_id=t1, section_subject_id=ss, academic_year_id=year.id,
        day_of_week=0, period_number=4
    ))
    assert a1.status == "ACTIVE"

    # Verify workload incremented
    wl = wl_svc.get(t1, year.id)
    assert wl.total_periods_per_week == 1

    # Relieve t1
    svc.relieve(SubjectTeacherAssignmentRelieve(assignment_id=a1.id, reason="Resigned"))

    # Verify workload decremented
    wl = wl_svc.get(t1, year.id)
    assert wl.total_periods_per_week == 0

    # Assign t2 to the same section-subject — must succeed after t1 is relieved
    a2 = svc.assign(SubjectTeacherAssignmentCreate(
        teacher_id=t2, section_subject_id=ss, academic_year_id=year.id,
        day_of_week=0, period_number=4
    ))
    assert a2.status == "ACTIVE"


# ─────────────────────────────────────────────────────────────────────────────
# TEST 8 — Assignment history is immutable (write-once, never updated)
# ─────────────────────────────────────────────────────────────────────────────
def test_assignment_history_is_immutable(uow):
    year, grade, sec = _make_academic_context(uow, f"History-{uuid.uuid4().hex[:4]}")
    teacher = _make_teacher(uow, "K")

    svc = ClassTeacherAssignmentService(uow)
    a1 = svc.assign(ClassTeacherAssignmentCreate(
        teacher_id=teacher, section_id=sec.id, academic_year_id=year.id, class_id=grade.id
    ))

    svc.relieve(ClassTeacherAssignmentRelieve(assignment_id=a1.id, reason="Test"))

    with uow:
        history = uow.session.query(TeacherAssignmentHistoryDB).filter_by(
            tenant_id=TENANT, assignment_id=a1.id
        ).order_by(TeacherAssignmentHistoryDB.changed_at).all()

        assert len(history) == 2

        # First record: ASSIGNED
        assert history[0].action == "ASSIGNED"
        assert history[0].previous_status is None
        assert history[0].new_status == "ACTIVE"

        # Second record: RELIEVED
        assert history[1].action == "RELIEVED"
        assert history[1].previous_status == "ACTIVE"
        assert history[1].new_status == "RELIEVED"

        # Verify records are not soft-deleted (immutable — no deletion path)
        for h in history:
            assert h.is_deleted is False
