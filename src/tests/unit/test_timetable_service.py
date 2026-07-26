import pytest
from datetime import date, time, datetime, timedelta
from src.domain.timetable.application.services import TimetableService
from src.domain.attendance.application.services import AttendanceService
from src.shared.domain.enums import (
    DayOfWeek,
    TimetableStatus,
    CalendarDayType,
)
from src.shared.auth.tenant import TenantContext


TENANT_ID = "tenant_test"
CAMPUS_ID = "campus_01"


@pytest.fixture(autouse=True)
def set_tenant_context():
    """Set TenantContext for every unit test so the global ORM filtering criteria
    (outbox._add_filtering_criteria) scopes queries to the correct tenant."""
    token = TenantContext.set_tenant_id(TENANT_ID)
    yield
    TenantContext.reset_tenant_id(token)


def test_create_bell_schedule_and_classroom(db_session):
    service = TimetableService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    # Create Bell Schedule
    schedule = service.create_bell_schedule(
        tenant_id=tenant_id,
        campus_id=campus_id,
        name="Morning Shift",
        slots=[
            {"period_number": 1, "name": "Period 1", "start_time": time(8, 0), "end_time": time(8, 45)},
            {"period_number": 2, "name": "Period 2", "start_time": time(8, 45), "end_time": time(9, 30)},
        ],
    )
    assert schedule.id is not None
    assert schedule.name == "Morning Shift"
    assert len(schedule.time_slots) == 2

    # Create Classroom
    room = service.create_classroom(
        tenant_id=tenant_id,
        campus_id=campus_id,
        name="Room 101",
        code="R-101",
        capacity=35,
    )
    assert room.id is not None
    assert room.code == "R-101"


def test_conflict_detection_and_immutable_publishing(db_session):
    service = TimetableService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    # Setup Bell Schedule & Room
    bs = service.create_bell_schedule(
        tenant_id, campus_id, "Standard Shift",
        slots=[{"period_number": 1, "name": "Period 1", "start_time": time(8, 0), "end_time": time(8, 45)}]
    )
    ts_id = bs.time_slots[0].id
    room = service.create_classroom(tenant_id, campus_id, "Room A", "R-A")

    # 1. Create Section 1 Draft
    h1 = service.create_timetable_header(
        tenant_id, campus_id, "AY-2026", "TERM-1", "CLS-8", "SEC-8A", bs.id, "Grade 8A Timetable", date(2026, 9, 1)
    )
    s1 = service.add_slot(tenant_id, h1.id, DayOfWeek.MONDAY, ts_id, "SUB-MATH", "TCH-001", room.id)
    assert s1.id is not None

    # Validate H1 -> Should be valid
    v1 = service.validate_timetable(h1.id, tenant_id)
    assert v1["is_valid"] is True

    # Publish H1
    published_h1 = service.approve_and_publish_timetable(h1.id, tenant_id, "Principal")
    assert published_h1.status == TimetableStatus.PUBLISHED

    # Attempting to edit a published timetable must fail
    with pytest.raises(ValueError, match="Cannot modify slots of a PUBLISHED immutable timetable version"):
        service.add_slot(tenant_id, h1.id, DayOfWeek.TUESDAY, ts_id, "SUB-ENG", "TCH-001", room.id)

    # 2. Create Section 2 Draft with TEACHER CONFLICT
    h2 = service.create_timetable_header(
        tenant_id, campus_id, "AY-2026", "TERM-1", "CLS-8", "SEC-8B", bs.id, "Grade 8B Timetable", date(2026, 9, 1)
    )
    # Assign TCH-001 at the same Monday Period 1
    room2 = service.create_classroom(tenant_id, campus_id, "Room B", "R-B")
    service.add_slot(tenant_id, h2.id, DayOfWeek.MONDAY, ts_id, "SUB-PHYS", "TCH-001", room2.id)

    # Validate H2 -> Must report Teacher Conflict
    v2 = service.validate_timetable(h2.id, tenant_id)
    assert v2["is_valid"] is False
    assert v2["conflicts"][0]["type"] == "TEACHER_CONFLICT"

    # Publishing H2 with conflict must fail
    with pytest.raises(ValueError, match="Cannot publish timetable due to 1 conflicts"):
        service.approve_and_publish_timetable(h2.id, tenant_id, "Principal")


def test_substitute_teacher_allocation_and_daily_schedule(db_session):
    from src.domain.attendance.infrastructure.repositories import (
        AttendanceRepository,
        AttendanceCorrectionRepository,
        AcademicCalendarRepository,
        LeaveRequestRepository,
    )
    service = TimetableService(db_session)
    att_repo = AttendanceRepository(db_session)
    corr_repo = AttendanceCorrectionRepository(db_session)
    cal_repo = AcademicCalendarRepository(db_session)
    leave_repo = LeaveRequestRepository(db_session)
    att_service = AttendanceService(att_repo, corr_repo, cal_repo, leave_repo)

    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    bs = service.create_bell_schedule(
        tenant_id, campus_id, "Standard Shift",
        slots=[{"period_number": 1, "name": "Period 1", "start_time": time(8, 0), "end_time": time(8, 45)}]
    )
    ts_id = bs.time_slots[0].id
    room = service.create_classroom(tenant_id, campus_id, "Room C", "R-C")

    # Create & Publish Timetable for 8A
    h = service.create_timetable_header(
        tenant_id, campus_id, "AY-2026", "TERM-1", "CLS-8", "SEC-8A", bs.id, "Grade 8A", date(2026, 1, 1)
    )
    # Monday = 2026-09-07
    target_monday = date(2026, 9, 7)
    slot = service.add_slot(tenant_id, h.id, DayOfWeek.MONDAY, ts_id, "SUB-ENG", "TCH-PRIMARY", room.id)
    service.approve_and_publish_timetable(h.id, tenant_id, "Principal")

    # Query daily schedule before substitution
    ds1 = service.get_daily_schedule("SEC-8A", target_monday, tenant_id)
    assert ds1["has_timetable"] is True
    assert ds1["slots"][0]["effective_teacher_id"] == "TCH-PRIMARY"
    assert ds1["slots"][0]["is_substituted"] is False

    # Assign Substitute Teacher
    sub = service.assign_substitute_teacher(
        tenant_id=tenant_id,
        timetable_slot_id=slot.id,
        target_date=target_monday,
        substitute_teacher_id="TCH-SUBSTITUTE",
        reason="Primary teacher on leave",
        approved_by="Vice Principal",
    )
    assert sub.id is not None

    # Query daily schedule after substitution -> Should report effective teacher as TCH-SUBSTITUTE
    ds2 = service.get_daily_schedule("SEC-8A", target_monday, tenant_id)
    assert ds2["slots"][0]["effective_teacher_id"] == "TCH-SUBSTITUTE"
    assert ds2["slots"][0]["is_substituted"] is True

    # Test Academic Calendar Holiday Integration: Configure target_monday as HOLIDAY
    att_service.configure_calendar_day(target_monday, CalendarDayType.HOLIDAY, "Labor Day")
    ds3 = service.get_daily_schedule("SEC-8A", target_monday, tenant_id)
    assert ds3["is_working_day"] is False
    assert ds3["day_type"] == "HOLIDAY"
    assert len(ds3["slots"]) == 0
