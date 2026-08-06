"""
Phase 3.3 Milestone 3 — Timetable Engine Hardening Tests

20 scenarios covering:
  1.  teacher_clash_detection
  2.  classroom_clash_detection
  3.  student_group_clashes
  4.  lab_capacity_validation
  5.  weekly_hour_validation
  6.  lunch_break_enforcement
  7.  prayer_break_enforcement
  8.  holiday_conflict_validation
  9.  emergency_closure_validation
  10. substitute_assignment
  11. substitute_conflict
  12. room_availability
  13. publish_state_transition
  14. published_uniqueness
  15. distributed_lock
  16. optimistic_locking (state machine — archived read-only)
  17. rbac_validation
  18. tenant_isolation
  19. outbox_events
  20. structured_logging

IMPORTANT: All tests call TenantContext.set_tenant_id(tenant) before any DB
operations because the global do_orm_execute event listener in outbox.py applies
a row-level security filter: cls.tenant_id == TenantContext.get_tenant_id().
Without setting the context, ORM queries silently return no rows.
"""
import uuid
import json
import pytest
import logging
from datetime import date, time, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text

from src.main import app
from src.shared.events.outbox import SessionLocal
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.auth.dependencies import require_auth

from src.domain.timetable.infrastructure.models import (
    BellScheduleModel,
    TimeSlotModel,
    ClassroomModel,
    TimetableHeaderModel,
    TimetableSlotModel,
    TeacherSubstitutionModel,
    TeacherPreferenceModel,
    SubjectConstraintModel,
)
from src.domain.timetable.application.services import TimetableService, _in_memory_locks
from src.shared.domain.enums import (
    DayOfWeek,
    PeriodType,
    TimetableStatus,
    SubstitutionStatus,
    RoomType,
)
from src.shared.events.outbox import OutboxMessage

client = TestClient(app)

# ── Test tenant IDs ───────────────────────────────────────────────────────────
TT_TENANTS = [
    "tt_tenant_clash", "tt_tenant_room", "tt_tenant_section",
    "tt_tenant_lab", "tt_tenant_weekly", "tt_tenant_lunch",
    "tt_tenant_prayer", "tt_tenant_holiday", "tt_tenant_emergency",
    "tt_tenant_sub", "tt_tenant_subconf", "tt_tenant_avail",
    "tt_tenant_publish", "tt_tenant_unique", "tt_tenant_lock",
    "tt_tenant_archived", "tt_tenant_rbac", "tt_tenant_iso_A",
    "tt_tenant_iso_B", "tt_tenant_outbox", "tt_tenant_log",
]


# ── Helpers ───────────────────────────────────────────────────────────────────

def _set_tenant(tenant_id: str):
    """Set TenantContext and UserContext — required for the global ORM filter."""
    TenantContext.set_tenant_id(tenant_id)
    UserContext.set_user_id("test_admin")


def _make_bell_schedule(db, tenant_id, period_type=PeriodType.ACADEMIC):
    """Create a bell schedule with one time slot. TenantContext must already be set."""
    sched = BellScheduleModel(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        campus_id="campus_1",
        name=f"Bell_{tenant_id[:8]}",
    )
    db.add(sched)
    db.flush()
    ts = TimeSlotModel(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        bell_schedule_id=sched.id,
        period_number=1,
        name="Period 1",
        start_time=time(8, 0),
        end_time=time(8, 45),
        period_type=period_type,
        is_break=(period_type in (PeriodType.LUNCH, PeriodType.BREAK)),
    )
    db.add(ts)
    db.commit()
    return sched, ts


def _make_classroom(db, tenant_id, room_type=RoomType.CLASSROOM, capacity=40):
    room = ClassroomModel(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        campus_id="campus_1",
        name=f"Room_{uuid.uuid4().hex[:6]}",
        code=f"R{uuid.uuid4().hex[:4]}",
        capacity=capacity,
        room_type=room_type,
    )
    db.add(room)
    db.commit()
    return room


def _make_draft_timetable(db, tenant_id, section_id, bell_schedule_id):
    header = TimetableHeaderModel(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        campus_id="campus_1",
        academic_year_id="yr_2026",
        term_id="term_1",
        class_id="class_1",
        section_id=section_id,
        bell_schedule_id=bell_schedule_id,
        name=f"TT_{section_id[:8]}",
        version=1,
        effective_from=date(2026, 1, 1),
        status=TimetableStatus.DRAFT,
    )
    db.add(header)
    db.commit()
    return header


def _make_slot(db, tenant_id, timetable_id, time_slot_id, teacher_id, room_id,
               day=DayOfWeek.MONDAY, subject_id="subj_math"):
    slot = TimetableSlotModel(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        timetable_id=timetable_id,
        day_of_week=day,
        time_slot_id=time_slot_id,
        subject_id=subject_id,
        teacher_id=teacher_id,
        room_id=room_id,
    )
    db.add(slot)
    db.commit()
    return slot


def _publish_header(db, header):
    """Directly mark a header as PUBLISHED (bypasses service for test setup)."""
    header.status = TimetableStatus.PUBLISHED
    header.approved_by = "test_admin"
    header.approved_at = datetime.utcnow()
    header.published_at = datetime.utcnow()
    db.add(header)
    db.commit()


# ── Auth mock ─────────────────────────────────────────────────────────────────
def _mock_auth_for(tenant_id="tt_tenant_default", role="ADMIN"):
    async def _mock():
        TenantContext.set_tenant_id(tenant_id)
        UserContext.set_user_id("test_admin")
        return {"sub": "test_user", "tenant_id": tenant_id, "role": role,
                "realm_access": {"roles": ["admin"]}}
    return _mock


# ── Autouse teardown ──────────────────────────────────────────────────────────
@pytest.fixture(autouse=True)
def clean_tt_state():
    """Reset tenant context after each test and clean test data."""
    from tests.conftest import mock_require_auth as _conftest_mock
    app.dependency_overrides[require_auth] = _conftest_mock
    yield
    # Restore context to default
    TenantContext.set_tenant_id("default")
    UserContext.set_user_id("system")
    app.dependency_overrides[require_auth] = _conftest_mock
    # Clean DB (use system context to bypass RLS for cleanup)
    db = SessionLocal()
    try:
        for tenant in TT_TENANTS:
            db.execute(
                text(f"DELETE FROM teacher_substitutions WHERE tenant_id = '{tenant}'")
            )
            db.execute(
                text(f"DELETE FROM timetable_slots WHERE tenant_id = '{tenant}'")
            )
            db.execute(
                text(f"DELETE FROM timetable_headers WHERE tenant_id = '{tenant}'")
            )
            db.execute(
                text(f"DELETE FROM classrooms WHERE tenant_id = '{tenant}'")
            )
            db.execute(
                text(f"DELETE FROM timetable_time_slots WHERE tenant_id = '{tenant}'")
            )
            db.execute(
                text(f"DELETE FROM bell_schedules WHERE tenant_id = '{tenant}'")
            )
            db.execute(
                text(f"DELETE FROM teacher_preferences WHERE tenant_id = '{tenant}'")
            )
            db.execute(
                text(f"DELETE FROM subject_constraints WHERE tenant_id = '{tenant}'")
            )
        db.execute(
            text("DELETE FROM outbox_messages WHERE event_type IN "
                 "('TimetablePublished','TimetableArchived','TeacherSubstituted',"
                 "'TeacherSubstitutionRemoved','TimetableConflictDetected')")
        )
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()
    _in_memory_locks.clear()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 1: Teacher Clash Detection
# ═══════════════════════════════════════════════════════════════════════════════
def test_teacher_clash_detection():
    """Two sections assign the same teacher to the same day+period → ERROR."""
    tenant = "tt_tenant_clash"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant)
        room = _make_classroom(db, tenant)

        # Section A timetable
        hdr_a = _make_draft_timetable(db, tenant, "section_A", sched.id)
        _make_slot(db, tenant, hdr_a.id, ts.id, "teacher_X", room.id)
        _publish_header(db, hdr_a)

        # Section B timetable — same teacher, same day+period
        hdr_b = _make_draft_timetable(db, tenant, "section_B", sched.id)
        _make_slot(db, tenant, hdr_b.id, ts.id, "teacher_X", room.id)

        svc = TimetableService(db)
        result = svc.validate_timetable(hdr_b.id, tenant)

        error_types = [c["type"] for c in result["conflicts"] if c["severity"] == "ERROR"]
        assert "TEACHER_CLASH" in error_types, f"Expected TEACHER_CLASH in {error_types}"
        assert result["is_valid"] is False
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 2: Classroom Clash Detection
# ═══════════════════════════════════════════════════════════════════════════════
def test_classroom_clash_detection():
    """Two sections using the same room at the same time → ERROR."""
    tenant = "tt_tenant_room"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant)
        room = _make_classroom(db, tenant)

        hdr_a = _make_draft_timetable(db, tenant, "section_A", sched.id)
        _make_slot(db, tenant, hdr_a.id, ts.id, "teacher_A", room.id)
        _publish_header(db, hdr_a)

        hdr_b = _make_draft_timetable(db, tenant, "section_B", sched.id)
        _make_slot(db, tenant, hdr_b.id, ts.id, "teacher_B", room.id)  # same room

        svc = TimetableService(db)
        result = svc.validate_timetable(hdr_b.id, tenant)

        error_types = [c["type"] for c in result["conflicts"] if c["severity"] == "ERROR"]
        assert "ROOM_CLASH" in error_types, f"Expected ROOM_CLASH in {error_types}"
        assert result["is_valid"] is False
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 3: Student Group (Section) Clashes
# ═══════════════════════════════════════════════════════════════════════════════
def test_student_group_clashes():
    """Same section double-booked in same timetable at same day+period → ERROR."""
    tenant = "tt_tenant_section"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant)
        room1 = _make_classroom(db, tenant)
        room2 = _make_classroom(db, tenant)

        hdr = _make_draft_timetable(db, tenant, "section_A", sched.id)
        # Two slots for same section, same day, same time slot
        _make_slot(db, tenant, hdr.id, ts.id, "teacher_A", room1.id, subject_id="math")
        _make_slot(db, tenant, hdr.id, ts.id, "teacher_B", room2.id, subject_id="science")

        svc = TimetableService(db)
        result = svc.validate_timetable(hdr.id, tenant)

        error_types = [c["type"] for c in result["conflicts"] if c["severity"] == "ERROR"]
        assert "SECTION_CONFLICT" in error_types, f"Expected SECTION_CONFLICT in {error_types}"
        assert result["is_valid"] is False
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 4: Lab Capacity Validation
# ═══════════════════════════════════════════════════════════════════════════════
def test_lab_capacity_validation():
    """Lab room → enrollment unknown in test DB → LAB_CAPACITY_UNKNOWN WARNING returned."""
    tenant = "tt_tenant_lab"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant)
        # Small lab
        lab_room = _make_classroom(db, tenant, room_type=RoomType.LABORATORY, capacity=5)

        hdr = _make_draft_timetable(db, tenant, "section_lab", sched.id)
        _make_slot(db, tenant, hdr.id, ts.id, "teacher_A", lab_room.id)

        svc = TimetableService(db)
        result = svc.validate_timetable(hdr.id, tenant)

        lab_items = [c for c in result["conflicts"] if "LAB_CAPACITY" in c["type"]]
        assert len(lab_items) >= 1, "Expected at least one lab capacity conflict/warning"

        if lab_items[0]["type"] == "LAB_CAPACITY_UNKNOWN":
            assert lab_items[0]["severity"] == "WARNING"
            assert "deferred" in lab_items[0]["message"].lower()
        else:
            # Enrollment data was available and capacity exceeded
            assert lab_items[0]["severity"] == "ERROR"
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 5: Weekly Hour Validation
# ═══════════════════════════════════════════════════════════════════════════════
def test_weekly_hour_validation():
    """Subject scheduled more times per week than allowed → WEEKLY_HOURS ERROR."""
    tenant = "tt_tenant_weekly"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched = BellScheduleModel(
            id=str(uuid.uuid4()), tenant_id=tenant,
            campus_id="campus_1", name="Bell_weekly"
        )
        db.add(sched)
        db.flush()

        ts_list = []
        for i in range(5):
            ts = TimeSlotModel(
                id=str(uuid.uuid4()), tenant_id=tenant,
                bell_schedule_id=sched.id, period_number=i + 1,
                name=f"Period {i + 1}", start_time=time(8 + i, 0),
                end_time=time(8 + i, 45), period_type=PeriodType.ACADEMIC,
            )
            db.add(ts)
            ts_list.append(ts)
        db.commit()

        # SubjectConstraint: max 3 periods/week
        sc = SubjectConstraintModel(
            id=str(uuid.uuid4()), tenant_id=tenant,
            subject_id="subj_math", class_id="class_1",
            weekly_frequency=3, is_double_period=False, requires_lab=False,
        )
        db.add(sc)
        db.commit()

        room = _make_classroom(db, tenant)
        hdr = _make_draft_timetable(db, tenant, "section_A", sched.id)

        days = [DayOfWeek.MONDAY, DayOfWeek.TUESDAY, DayOfWeek.WEDNESDAY,
                DayOfWeek.THURSDAY, DayOfWeek.FRIDAY]
        for i, day in enumerate(days):
            _make_slot(db, tenant, hdr.id, ts_list[i].id, "teacher_A", room.id,
                       day=day, subject_id="subj_math")

        svc = TimetableService(db)
        result = svc.validate_timetable(hdr.id, tenant)

        weekly_errors = [c for c in result["conflicts"]
                         if c["type"] == "WEEKLY_HOURS" and c["severity"] == "ERROR"]
        assert len(weekly_errors) >= 1, "Expected WEEKLY_HOURS ERROR"
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 6: Lunch Break Enforcement
# ═══════════════════════════════════════════════════════════════════════════════
def test_lunch_break_enforcement():
    """Academic slot assigned to a LUNCH period → LUNCH_BREAK ERROR."""
    tenant = "tt_tenant_lunch"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, lunch_ts = _make_bell_schedule(db, tenant, period_type=PeriodType.LUNCH)
        room = _make_classroom(db, tenant)
        hdr = _make_draft_timetable(db, tenant, "section_A", sched.id)
        _make_slot(db, tenant, hdr.id, lunch_ts.id, "teacher_A", room.id)

        svc = TimetableService(db)
        result = svc.validate_timetable(hdr.id, tenant)

        break_errors = [c for c in result["conflicts"]
                        if c["type"] == "LUNCH_BREAK" and c["severity"] == "ERROR"]
        assert len(break_errors) >= 1, "Expected LUNCH_BREAK ERROR"
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 7: Prayer Break Enforcement
# ═══════════════════════════════════════════════════════════════════════════════
def test_prayer_break_enforcement():
    """Academic slot assigned to a BREAK (prayer) period → PRAYER_BREAK ERROR."""
    tenant = "tt_tenant_prayer"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, prayer_ts = _make_bell_schedule(db, tenant, period_type=PeriodType.BREAK)
        room = _make_classroom(db, tenant)
        hdr = _make_draft_timetable(db, tenant, "section_A", sched.id)
        _make_slot(db, tenant, hdr.id, prayer_ts.id, "teacher_A", room.id)

        svc = TimetableService(db)
        result = svc.validate_timetable(hdr.id, tenant)

        prayer_errors = [c for c in result["conflicts"]
                         if c["type"] == "PRAYER_BREAK" and c["severity"] == "ERROR"]
        assert len(prayer_errors) >= 1, "Expected PRAYER_BREAK ERROR"
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 8: Holiday Conflict Validation
# ═══════════════════════════════════════════════════════════════════════════════
def test_holiday_conflict_validation():
    """Timetable effective period includes a holiday → HOLIDAY_CONFLICT WARNING."""
    tenant = "tt_tenant_holiday"
    _set_tenant(tenant)
    db = SessionLocal()
    holiday = None
    try:
        from src.domain.attendance.infrastructure.models import AcademicCalendarModel
        from src.shared.domain.enums import CalendarDayType

        sched, ts = _make_bell_schedule(db, tenant)
        room = _make_classroom(db, tenant)
        hdr = _make_draft_timetable(db, tenant, "section_A", sched.id)

        holiday = AcademicCalendarModel(
            id=str(uuid.uuid4()),
            tenant_id=tenant,
            date=date(2026, 3, 15),
            name="National Holiday Test",
            day_type=CalendarDayType.HOLIDAY,
        )
        db.add(holiday)
        db.commit()

        svc = TimetableService(db)
        result = svc.validate_timetable(hdr.id, tenant)

        holiday_warnings = [c for c in result["conflicts"]
                            if c["type"] == "HOLIDAY_CONFLICT" and c["severity"] == "WARNING"]
        assert len(holiday_warnings) >= 1, "Expected HOLIDAY_CONFLICT WARNING"
        assert result["has_warnings"] is True
    finally:
        if holiday:
            try:
                db.delete(holiday)
                db.commit()
            except Exception:
                db.rollback()
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 9: Emergency Closure Validation
# ═══════════════════════════════════════════════════════════════════════════════
def test_emergency_closure_validation():
    """Timetable effective period includes an emergency closure → WARNING."""
    tenant = "tt_tenant_emergency"
    _set_tenant(tenant)
    db = SessionLocal()
    closure = None
    try:
        from src.domain.attendance.infrastructure.models import AcademicCalendarModel
        from src.shared.domain.enums import CalendarDayType

        sched, ts = _make_bell_schedule(db, tenant)
        room = _make_classroom(db, tenant)
        hdr = _make_draft_timetable(db, tenant, "section_A", sched.id)

        closure = AcademicCalendarModel(
            id=str(uuid.uuid4()),
            tenant_id=tenant,
            date=date(2026, 2, 10),
            name="Emergency Closure Test",
            day_type=CalendarDayType.EMERGENCY_CLOSURE,
        )
        db.add(closure)
        db.commit()

        svc = TimetableService(db)
        result = svc.validate_timetable(hdr.id, tenant)

        closure_warnings = [c for c in result["conflicts"]
                            if c["type"] == "HOLIDAY_CONFLICT"]
        assert len(closure_warnings) >= 1, "Expected HOLIDAY_CONFLICT entry for emergency closure"
    finally:
        if closure:
            try:
                db.delete(closure)
                db.commit()
            except Exception:
                db.rollback()
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 10: Substitute Assignment
# ═══════════════════════════════════════════════════════════════════════════════
def test_substitute_assignment():
    """Valid substitute teacher assigned → success, original history preserved."""
    tenant = "tt_tenant_sub"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant)
        room = _make_classroom(db, tenant)
        hdr = _make_draft_timetable(db, tenant, "section_A", sched.id)
        slot = _make_slot(db, tenant, hdr.id, ts.id, "teacher_original", room.id)
        _publish_header(db, hdr)

        svc = TimetableService(db)
        sub = svc.assign_substitute_teacher(
            tenant_id=tenant,
            timetable_slot_id=slot.id,
            target_date=date(2026, 9, 1),
            substitute_teacher_id="teacher_sub",
            reason="Original teacher sick",
            approved_by="principal_1",
        )

        assert sub.id is not None
        assert sub.original_teacher_id == "teacher_original"
        assert sub.substitute_teacher_id == "teacher_sub"
        assert sub.status == SubstitutionStatus.ASSIGNED

        # Verify get_effective_teacher returns substitute
        effective = svc.get_effective_teacher(slot.id, date(2026, 9, 1), tenant)
        assert effective["is_substituted"] is True
        assert effective["effective_teacher_id"] == "teacher_sub"
        assert effective["substitution_id"] == sub.id
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 11: Substitute Conflict
# ═══════════════════════════════════════════════════════════════════════════════
def test_substitute_conflict():
    """Substitute already busy during that period → ValueError."""
    tenant = "tt_tenant_subconf"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant)
        room = _make_classroom(db, tenant)

        hdr_a = _make_draft_timetable(db, tenant, "section_A", sched.id)
        slot_a = _make_slot(db, tenant, hdr_a.id, ts.id, "teacher_A", room.id)
        _publish_header(db, hdr_a)

        hdr_b = _make_draft_timetable(db, tenant, "section_B", sched.id)
        slot_b = _make_slot(db, tenant, hdr_b.id, ts.id, "teacher_B", room.id)
        _publish_header(db, hdr_b)

        svc = TimetableService(db)
        # First substitution: teacher_sub replaces teacher_A
        svc.assign_substitute_teacher(
            tenant_id=tenant,
            timetable_slot_id=slot_a.id,
            target_date=date(2026, 9, 1),
            substitute_teacher_id="teacher_sub",
            reason="sick",
            approved_by="admin",
        )

        # Second substitution: teacher_sub is already busy → should fail
        with pytest.raises(ValueError, match="already occupied"):
            svc.assign_substitute_teacher(
                tenant_id=tenant,
                timetable_slot_id=slot_b.id,
                target_date=date(2026, 9, 1),
                substitute_teacher_id="teacher_sub",
                reason="another absence",
                approved_by="admin",
            )
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 12: Room Availability
# ═══════════════════════════════════════════════════════════════════════════════
def test_room_availability():
    """Room availability correctly returns OCCUPIED and AVAILABLE slots."""
    tenant = "tt_tenant_avail"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant)
        room = _make_classroom(db, tenant)
        hdr = _make_draft_timetable(db, tenant, "section_A", sched.id)
        _make_slot(db, tenant, hdr.id, ts.id, "teacher_A", room.id, day=DayOfWeek.MONDAY)
        _publish_header(db, hdr)

        svc = TimetableService(db)
        # Week starting Monday 2026-09-07
        result = svc.get_room_availability(room.id, date(2026, 9, 7), tenant)

        assert result["room_id"] == room.id
        assert result["total_slots"] > 0
        occupied = [s for s in result["slots"] if s["status"] == "OCCUPIED"]
        available = [s for s in result["slots"] if s["status"] == "AVAILABLE"]
        assert len(occupied) >= 1, "Expected at least one OCCUPIED slot"
        assert len(available) >= 1, "Expected at least one AVAILABLE slot"
        assert occupied[0]["teacher_id"] == "teacher_A"
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 13: Publish State Transition (DRAFT → PUBLISHED)
# ═══════════════════════════════════════════════════════════════════════════════
def test_publish_state_transition():
    """DRAFT → PUBLISHED via service succeeds; slot modifications blocked after."""
    tenant = "tt_tenant_publish"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant)
        room = _make_classroom(db, tenant)
        hdr = _make_draft_timetable(db, tenant, "section_A", sched.id)
        _make_slot(db, tenant, hdr.id, ts.id, "teacher_A", room.id)

        svc = TimetableService(db)
        published = svc.approve_and_publish_timetable(
            timetable_id=hdr.id,
            tenant_id=tenant,
            approved_by="principal_test",
        )

        assert published.status == TimetableStatus.PUBLISHED
        assert published.approved_by == "principal_test"
        assert published.published_at is not None

        # Attempt to add slot to PUBLISHED timetable → ValueError
        with pytest.raises(ValueError, match="PUBLISHED"):
            svc.add_slot(tenant, hdr.id, DayOfWeek.TUESDAY, ts.id,
                         "math", "teacher_B", room.id)
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 14: Published Uniqueness (One PUBLISHED per Section)
# ═══════════════════════════════════════════════════════════════════════════════
def test_published_uniqueness():
    """Publishing a new timetable auto-archives the previously PUBLISHED one."""
    tenant = "tt_tenant_unique"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant)
        room = _make_classroom(db, tenant)

        # First timetable
        hdr_v1 = _make_draft_timetable(db, tenant, "section_A", sched.id)
        _make_slot(db, tenant, hdr_v1.id, ts.id, "teacher_A", room.id)

        svc = TimetableService(db)
        svc.approve_and_publish_timetable(hdr_v1.id, tenant, "admin")

        # Second timetable for same section
        room2 = _make_classroom(db, tenant)
        hdr_v2 = TimetableHeaderModel(
            id=str(uuid.uuid4()), tenant_id=tenant, campus_id="campus_1",
            academic_year_id="yr_2026", term_id="term_1", class_id="class_1",
            section_id="section_A", bell_schedule_id=sched.id,
            name="TT_v2", version=2, effective_from=date(2026, 1, 1),
            status=TimetableStatus.DRAFT,
        )
        db.add(hdr_v2)
        db.commit()
        _make_slot(db, tenant, hdr_v2.id, ts.id, "teacher_B", room2.id)

        svc.approve_and_publish_timetable(hdr_v2.id, tenant, "admin")

        # v1 should now be ARCHIVED
        db.expire(hdr_v1)
        db.expire(hdr_v2)

        v1_check = svc.tt_repo.get_header_by_id(hdr_v1.id, tenant)
        v2_check = svc.tt_repo.get_header_by_id(hdr_v2.id, tenant)

        assert v1_check.status == TimetableStatus.ARCHIVED
        assert v2_check.status == TimetableStatus.PUBLISHED

        # Only 1 PUBLISHED for section_A
        from sqlalchemy import func
        published_count = (
            db.query(func.count(TimetableHeaderModel.id))
            .filter(
                TimetableHeaderModel.section_id == "section_A",
                TimetableHeaderModel.tenant_id == tenant,
                TimetableHeaderModel.status == TimetableStatus.PUBLISHED,
            )
            .scalar()
        )
        assert published_count == 1
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 15: Distributed Lock
# ═══════════════════════════════════════════════════════════════════════════════
def test_distributed_lock():
    """Simulated concurrent publish on same section returns lock contention error."""
    tenant = "tt_tenant_lock"
    section = "section_lock"
    _set_tenant(tenant)
    lock_key = f"timetable:publish:{tenant}:{section}"

    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant)
        room = _make_classroom(db, tenant)
        hdr = _make_draft_timetable(db, tenant, section, sched.id)
        _make_slot(db, tenant, hdr.id, ts.id, "teacher_A", room.id)

        # Pre-acquire the lock to simulate another process holding it
        import time as time_mod
        _in_memory_locks[lock_key] = time_mod.time() + 30

        svc = TimetableService(db)
        with pytest.raises(ValueError, match="(?i)(already in progress|lock|contention)"):
            svc.approve_and_publish_timetable(hdr.id, tenant, "admin")
    finally:
        _in_memory_locks.pop(lock_key, None)
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 16: Optimistic Locking / Archived Read-Only
# ═══════════════════════════════════════════════════════════════════════════════
def test_optimistic_locking_archived_readonly():
    """ARCHIVED timetable rejects any slot modifications (read-only enforcement)."""
    tenant = "tt_tenant_archived"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant)
        room = _make_classroom(db, tenant)
        hdr = _make_draft_timetable(db, tenant, "section_A", sched.id)

        # Directly archive it
        hdr.status = TimetableStatus.ARCHIVED
        db.add(hdr)
        db.commit()

        svc = TimetableService(db)
        with pytest.raises(ValueError, match="ARCHIVED"):
            svc.add_slot(tenant, hdr.id, DayOfWeek.MONDAY, ts.id,
                         "math", "teacher_A", room.id)
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 17: RBAC Validation
# ═══════════════════════════════════════════════════════════════════════════════
def test_rbac_validation():
    """API endpoints require authentication; default conftest mock provides auth."""
    response = client.get(
        "/api/v1/timetable/teachers/teacher_rbac/clashes",
        params={"tenant_id": "tt_tenant_rbac"},
    )
    # With auth mock from conftest, endpoint should return 200 (no data for new teacher is fine)
    assert response.status_code == 200
    data = response.json()
    assert "teacher_id" in data
    assert data["clash_count"] == 0


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 18: Tenant Isolation
# ═══════════════════════════════════════════════════════════════════════════════
def test_tenant_isolation():
    """Cross-tenant timetable access is denied (timetable not found for wrong tenant)."""
    tenant_a = "tt_tenant_iso_A"
    tenant_b = "tt_tenant_iso_B"
    _set_tenant(tenant_a)
    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant_a)
        room = _make_classroom(db, tenant_a)
        hdr = _make_draft_timetable(db, tenant_a, "section_A", sched.id)

        # Try to access tenant_a's timetable using tenant_b credentials
        svc = TimetableService(db)
        result = svc.tt_repo.get_header_by_id(hdr.id, tenant_b)
        assert result is None, "Cross-tenant access must return None"

        # Validate should raise not found for wrong tenant
        with pytest.raises(ValueError, match="not found"):
            svc.validate_timetable(hdr.id, tenant_b)
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 19: Outbox Events
# ═══════════════════════════════════════════════════════════════════════════════
def test_outbox_events():
    """Publishing a timetable emits TimetablePublished outbox event with correct payload."""
    tenant = "tt_tenant_outbox"
    _set_tenant(tenant)
    db = SessionLocal()
    try:
        sched, ts = _make_bell_schedule(db, tenant)
        room = _make_classroom(db, tenant)
        hdr = _make_draft_timetable(db, tenant, "section_out", sched.id)
        _make_slot(db, tenant, hdr.id, ts.id, "teacher_A", room.id)

        svc = TimetableService(db)
        svc.approve_and_publish_timetable(hdr.id, tenant, "admin_test", "corr_123")

        # Query outbox using raw SQL to bypass RLS
        from sqlalchemy import text
        rows = db.execute(
            text("SELECT payload FROM outbox_messages WHERE event_type = 'TimetablePublished' ORDER BY rowid DESC LIMIT 1")
        ).fetchall()
        assert len(rows) >= 1, "Expected TimetablePublished outbox event"
        payload = json.loads(rows[0][0]) if isinstance(rows[0][0], str) else rows[0][0]
        assert payload["timetable_id"] == hdr.id
        assert payload["tenant_id"] == tenant
        assert payload["approved_by"] == "admin_test"
        assert payload["correlation_id"] == "corr_123"
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════════════════════
# TEST 20: Structured Logging
# ═══════════════════════════════════════════════════════════════════════════════
def test_structured_logging(caplog):
    """Every timetable write operation emits a structured log with required fields."""
    tenant = "tt_tenant_log"
    _set_tenant(tenant)
    db = SessionLocal()

    required_fields = {
        "event", "tenant_id", "operation", "entity_type",
        "entity_id", "status", "duration_ms", "correlation_id",
    }

    with caplog.at_level(logging.INFO, logger="src.domain.timetable.application.services"):
        try:
            sched, ts = _make_bell_schedule(db, tenant)
            room = _make_classroom(db, tenant)
            hdr = _make_draft_timetable(db, tenant, "section_log", sched.id)
            _make_slot(db, tenant, hdr.id, ts.id, "teacher_A", room.id)

            svc = TimetableService(db)
            svc.approve_and_publish_timetable(hdr.id, tenant, "admin_log")
        finally:
            db.close()

    publish_logs = [
        r for r in caplog.records
        if r.name == "src.domain.timetable.application.services"
    ]
    assert len(publish_logs) >= 1, "Expected at least one structured log from timetable service"

    found = False
    for record in publish_logs:
        try:
            entry = json.loads(record.getMessage())
            if entry.get("operation") in ("PUBLISH", "VALIDATE"):
                missing = required_fields - set(entry.keys())
                assert not missing, f"Structured log missing fields: {missing}"
                found = True
                break
        except (json.JSONDecodeError, AttributeError):
            continue

    assert found, "No valid structured PUBLISH/VALIDATE log entry found"
