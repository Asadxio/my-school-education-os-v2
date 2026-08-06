"""
tests/test_calendar_engine.py
Milestone 6 — Calendar Engine automated test suite
"""
import pytest
from datetime import datetime, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.shared.events.outbox import Base
from src.domain.academics.infrastructure.models import (
    AcademicYearDB, AcademicCalendarDB, WorkingDayDB, HolidayDB,
    CalendarEventDB, CalendarEventExceptionDB,
)
from src.domain.academics.application.schemas import (
    AcademicCalendarCreate, AcademicCalendarUpdate, AcademicCalendarPublish,
    WorkingDayCreate, WorkingDayUpdate,
    HolidayCreate, HolidayUpdate,
    CalendarEventCreate, CalendarEventUpdate,
    CalendarEventPublish, CalendarEventCancel,
    CalendarEventExceptionCreate,
)
from src.domain.academics.application.services import (
    AcademicCalendarService, WorkingDayService, HolidayService, CalendarEventService,
)
from src.shared.unit_of_work import UnitOfWork
from src.shared.auth.tenant import TenantContext, UserContext


# ── Test Fixtures ─────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def engine():
    e = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(e)
    return e


@pytest.fixture(scope="function")
def session(engine):
    connection = engine.connect()
    transaction = connection.begin()
    Session = sessionmaker(bind=connection)
    s = Session()
    yield s
    s.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(autouse=True)
def set_tenant():
    t_token = TenantContext.set_tenant_id("tenant-cal-001")
    u_token = UserContext.set_user_id("user-001")
    yield
    TenantContext.reset_tenant_id(t_token)
    UserContext.reset_user_id(u_token)


@pytest.fixture
def academic_year(session):
    from datetime import UTC
    now = datetime.now(UTC).replace(tzinfo=None)
    yr = AcademicYearDB(
        id="year-2026", tenant_id="tenant-cal-001", name="2026-27",
        start_date=datetime(2026, 4, 1), end_date=datetime(2027, 3, 31),
        is_active=True, status="ACTIVE",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1,
    )
    session.add(yr)
    session.flush()
    return yr


@pytest.fixture
def uow(session):
    class _UOW(UnitOfWork):
        def __init__(self):
            self.session = session
        def __enter__(self):
            return self
        def __exit__(self, *a):
            pass
        def commit(self):
            session.flush()
        def rollback(self):
            pass
    return _UOW()


def make_dt(y, m, d, h=0, mi=0):
    return datetime(y, m, d, h, mi)


# ── TC-M6-01: Create Academic Calendar ───────────────────────────────────────

def test_create_calendar(session, uow, academic_year):
    svc = AcademicCalendarService(uow)
    dto = AcademicCalendarCreate(
        academic_year_id="year-2026",
        name="Main Calendar 2026-27",
        start_date=make_dt(2026, 4, 1),
        end_date=make_dt(2027, 3, 31),
        default_working_days='["MON","TUE","WED","THU","FRI"]',
        default_start_time="08:00",
        default_end_time="14:00",
    )
    result = svc.create(dto)
    assert result.status == "DRAFT"
    assert result.name == "Main Calendar 2026-27"
    assert result.academic_year_id == "year-2026"
    assert result.default_working_days == '["MON","TUE","WED","THU","FRI"]'


# ── TC-M6-02: Calendar Date Validation ───────────────────────────────────────

def test_create_calendar_invalid_dates(session, uow, academic_year):
    svc = AcademicCalendarService(uow)
    with pytest.raises(ValueError, match="start_date must be before end_date"):
        svc.create(AcademicCalendarCreate(
            academic_year_id="year-2026",
            name="Bad Dates Calendar",
            start_date=make_dt(2027, 3, 31),
            end_date=make_dt(2026, 4, 1),
        ))


# ── TC-M6-03: One PUBLISHED Calendar Per Year ────────────────────────────────

def test_only_one_published_calendar_per_year(session, uow, academic_year):
    svc = AcademicCalendarService(uow)

    cal_a = svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="Calendar Alpha",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))
    cal_b = svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="Calendar Beta",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))
    # Publish first calendar
    svc.publish(AcademicCalendarPublish(calendar_id=cal_a.id))

    # Attempt to publish the second — must fail
    with pytest.raises(ValueError, match="already PUBLISHED"):
        svc.publish(AcademicCalendarPublish(calendar_id=cal_b.id))


# ── TC-M6-04: Cannot Update Published Calendar ───────────────────────────────

def test_cannot_update_published_calendar(session, uow, academic_year):
    svc = AcademicCalendarService(uow)
    cal = svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="Publish Test Cal",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))
    svc.publish(AcademicCalendarPublish(calendar_id=cal.id))
    with pytest.raises(ValueError, match="PUBLISHED"):
        svc.update(cal.id, AcademicCalendarUpdate(name="New Name"))


# ── TC-M6-05: Working Day CRUD ───────────────────────────────────────────────

def test_working_day_create_and_list(session, uow, academic_year):
    cal_svc = AcademicCalendarService(uow)
    wd_svc = WorkingDayService(uow)

    cal = cal_svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="WD Test Calendar",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))

    wd = wd_svc.create(WorkingDayCreate(
        calendar_id=cal.id,
        date=make_dt(2026, 4, 7),
        day_of_week="TUE",
        day_type="REGULAR",
    ))
    assert wd.day_type == "REGULAR"
    assert wd.calendar_id == cal.id

    days = wd_svc.list_by_calendar(cal.id)
    assert len(days) == 1


# ── TC-M6-06: Working Day Outside Calendar Range Rejected ────────────────────

def test_working_day_out_of_range(session, uow, academic_year):
    cal_svc = AcademicCalendarService(uow)
    wd_svc = WorkingDayService(uow)

    cal = cal_svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="Range Test Calendar",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))
    with pytest.raises(ValueError, match="fall within the calendar date range"):
        wd_svc.create(WorkingDayCreate(
            calendar_id=cal.id,
            date=make_dt(2025, 1, 1),  # before calendar start
            day_of_week="THU",
            day_type="REGULAR",
        ))


# ── TC-M6-07: Holiday Create / Delete ────────────────────────────────────────

def test_holiday_create_and_delete(session, uow, academic_year):
    cal_svc = AcademicCalendarService(uow)
    hol_svc = HolidayService(uow)

    cal = cal_svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="Holiday Test Calendar",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))
    hol = hol_svc.create(HolidayCreate(
        calendar_id=cal.id, name="Eid Holidays",
        start_date=make_dt(2026, 4, 20), end_date=make_dt(2026, 4, 23),
        holiday_type="RELIGIOUS",
    ))
    assert hol.name == "Eid Holidays"
    assert hol.holiday_type == "RELIGIOUS"

    hols = hol_svc.list_by_calendar(cal.id)
    assert len(hols) == 1

    # Delete — soft delete
    hol_svc.delete(hol.id)
    hols_after = hol_svc.list_by_calendar(cal.id)
    assert len(hols_after) == 0


# ── TC-M6-08: Holiday Date Validation ────────────────────────────────────────

def test_holiday_start_after_end_rejected(session, uow, academic_year):
    cal_svc = AcademicCalendarService(uow)
    hol_svc = HolidayService(uow)
    cal = cal_svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="Hol Date Test",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))
    with pytest.raises(ValueError, match="start_date must be"):
        hol_svc.create(HolidayCreate(
            calendar_id=cal.id, name="Bad Holiday",
            start_date=make_dt(2026, 5, 10), end_date=make_dt(2026, 5, 5),
            holiday_type="SCHOOL",
        ))


# ── TC-M6-09: Calendar Event Lifecycle (DRAFT → PUBLISHED → CANCELLED) ───────

def test_calendar_event_lifecycle(session, uow, academic_year):
    cal_svc = AcademicCalendarService(uow)
    evt_svc = CalendarEventService(uow)

    cal = cal_svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="Event Test Calendar",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))

    # Create — DRAFT
    evt = evt_svc.create(CalendarEventCreate(
        calendar_id=cal.id, title="Annual Sports Day",
        event_type="SPORTS",
        start_datetime=make_dt(2026, 11, 15, 8),
        end_datetime=make_dt(2026, 11, 15, 16),
        location="School Grounds",
    ))
    assert evt.status == "DRAFT"

    # Publish
    published = evt_svc.publish(CalendarEventPublish(event_id=evt.id))
    assert published.status == "PUBLISHED"

    # Cancel
    cancelled = evt_svc.cancel(CalendarEventCancel(event_id=evt.id, reason="Rain"))
    assert cancelled.status == "CANCELLED"

    # Cannot cancel twice
    with pytest.raises(ValueError, match="already CANCELLED"):
        evt_svc.cancel(CalendarEventCancel(event_id=evt.id))


# ── TC-M6-10: Event Date Validation ──────────────────────────────────────────

def test_event_start_after_end_rejected(session, uow, academic_year):
    cal_svc = AcademicCalendarService(uow)
    evt_svc = CalendarEventService(uow)
    cal = cal_svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="Event Date Validation",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))
    with pytest.raises(ValueError, match="start_datetime must be before end_datetime"):
        evt_svc.create(CalendarEventCreate(
            calendar_id=cal.id, title="Bad Event",
            event_type="EXAM",
            start_datetime=make_dt(2026, 6, 15, 12),
            end_datetime=make_dt(2026, 6, 15, 10),  # end before start
        ))


# ── TC-M6-11: Cannot Publish DRAFT twice ─────────────────────────────────────

def test_cannot_publish_already_published_event(session, uow, academic_year):
    cal_svc = AcademicCalendarService(uow)
    evt_svc = CalendarEventService(uow)
    cal = cal_svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="Double Pub Test",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))
    evt = evt_svc.create(CalendarEventCreate(
        calendar_id=cal.id, title="Parent Meeting",
        event_type="PARENT_MEETING",
        start_datetime=make_dt(2026, 8, 1, 9),
        end_datetime=make_dt(2026, 8, 1, 12),
    ))
    evt_svc.publish(CalendarEventPublish(event_id=evt.id))
    with pytest.raises(ValueError, match="DRAFT events can be published"):
        evt_svc.publish(CalendarEventPublish(event_id=evt.id))


# ── TC-M6-12: CalendarEventException — Recurring Event Override ──────────────

def test_event_exception_on_recurring_event(session, uow, academic_year):
    cal_svc = AcademicCalendarService(uow)
    evt_svc = CalendarEventService(uow)
    cal = cal_svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="Recurring Events Calendar",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))
    evt = evt_svc.create(CalendarEventCreate(
        calendar_id=cal.id, title="Weekly Assembly",
        event_type="ADMIN",
        start_datetime=make_dt(2026, 4, 6, 8),
        end_datetime=make_dt(2026, 4, 6, 9),
        recurrence_type="WEEKLY",
        recurrence_end_date=make_dt(2027, 3, 28),
    ))

    # Add an exception — cancel the April 20 occurrence
    exc = evt_svc.add_exception(CalendarEventExceptionCreate(
        event_id=evt.id,
        occurrence_date=make_dt(2026, 4, 20),
        exception_type="CANCELLED",
        reason="School Holiday",
    ))
    assert exc.exception_type == "CANCELLED"

    # Duplicate exception rejected
    with pytest.raises(ValueError, match="Exception already exists"):
        evt_svc.add_exception(CalendarEventExceptionCreate(
            event_id=evt.id,
            occurrence_date=make_dt(2026, 4, 20),
            exception_type="CANCELLED",
        ))


# ── TC-M6-13: Exception on ONE_TIME Event Rejected ───────────────────────────

def test_exception_on_one_time_event_rejected(session, uow, academic_year):
    cal_svc = AcademicCalendarService(uow)
    evt_svc = CalendarEventService(uow)
    cal = cal_svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="One-Time Event Calendar",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))
    evt = evt_svc.create(CalendarEventCreate(
        calendar_id=cal.id, title="Annual Day",
        event_type="CULTURAL",
        start_datetime=make_dt(2026, 12, 15, 8),
        end_datetime=make_dt(2026, 12, 15, 17),
        recurrence_type="ONE_TIME",
    ))
    with pytest.raises(ValueError, match="recurring events"):
        evt_svc.add_exception(CalendarEventExceptionCreate(
            event_id=evt.id,
            occurrence_date=make_dt(2026, 12, 15),
            exception_type="CANCELLED",
        ))


# ── TC-M6-14: Tenant Isolation ───────────────────────────────────────────────

def test_calendar_tenant_isolation(session, uow, academic_year):
    svc = AcademicCalendarService(uow)
    # Calendar created under tenant-cal-001
    cal = svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="Tenant A Calendar",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))

    TenantContext.set_tenant_id("tenant-cal-999")
    with pytest.raises(ValueError, match="not found"):
        svc.get(cal.id)

    TenantContext.set_tenant_id("tenant-cal-001")


# ── TC-M6-15: Outbox Events Emitted ─────────────────────────────────────────

def test_calendar_outbox_events(session, uow, academic_year):
    from src.shared.events.outbox import OutboxMessage
    cal_svc = AcademicCalendarService(uow)
    evt_svc = CalendarEventService(uow)

    before = session.query(OutboxMessage).count()

    cal = cal_svc.create(AcademicCalendarCreate(
        academic_year_id="year-2026", name="Outbox Test Calendar",
        start_date=make_dt(2026, 4, 1), end_date=make_dt(2027, 3, 31),
    ))
    cal_svc.publish(AcademicCalendarPublish(calendar_id=cal.id))

    evt = evt_svc.create(CalendarEventCreate(
        calendar_id=cal.id, title="Outbox Test Event",
        event_type="EXAM",
        start_datetime=make_dt(2026, 6, 1, 9),
        end_datetime=make_dt(2026, 6, 1, 11),
    ))
    evt_svc.publish(CalendarEventPublish(event_id=evt.id))
    evt_svc.cancel(CalendarEventCancel(event_id=evt.id, reason="postponed"))

    after = session.query(OutboxMessage).count()
    # Expected: CalendarCreated + CalendarPublished + EventCreated + EventPublished + EventCancelled = 5
    assert after - before >= 5
