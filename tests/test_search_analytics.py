"""
tests/test_search_analytics.py
Milestone 8 — Universal Search & Analytics Engine automated test suite
"""
import pytest
import os
from datetime import datetime, UTC
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.shared.events.outbox import Base
from src.domain.academics.infrastructure.models import (
    AcademicYearDB, SubjectDB, AcademicClassDB, AcademicSectionDB,
    AcademicCalendarDB, WorkingDayDB, HolidayDB, CalendarEventDB,
    GradingScaleDB, PromotionPolicyDB, AttendancePolicyDB,
    TeacherWorkloadDB, AcademicEnrollmentDB,
    ClassTeacherAssignmentDB, SubjectTeacherAssignmentDB
)
from src.domain.academics.application.services import (
    AcademicSearchService, AcademicAnalyticsService
)
from src.shared.unit_of_work import UnitOfWork
from src.shared.auth.tenant import TenantContext, UserContext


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
    os.environ["ACADEMIC_SEARCH"] = "1"
    os.environ["ACADEMIC_ANALYTICS"] = "1"
    t_token = TenantContext.set_tenant_id("tenant-search-001")
    u_token = UserContext.set_user_id("user-search-admin")
    yield
    TenantContext.reset_tenant_id(t_token)
    UserContext.reset_user_id(u_token)
    if "ACADEMIC_SEARCH" in os.environ: del os.environ["ACADEMIC_SEARCH"]
    if "ACADEMIC_ANALYTICS" in os.environ: del os.environ["ACADEMIC_ANALYTICS"]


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


@pytest.fixture
def test_data(session):
    now = datetime.now(UTC).replace(tzinfo=None)
    # 1. Year
    yr = AcademicYearDB(
        id="yr-2026", tenant_id="tenant-search-001", name="2026-27",
        start_date=datetime(2026, 4, 1), end_date=datetime(2027, 3, 31),
        is_active=True, status="ACTIVE",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(yr)

    # 1b. Campus (required for Class)
    from src.domain.academics.infrastructure.models import CampusDB
    camp = CampusDB(
        id="camp-01", tenant_id="tenant-search-001", name="Main Campus",
        address="123 Street", contact_info="123-456",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(camp)

    # 2. Subject
    sub = SubjectDB(
        id="sub-maths", tenant_id="tenant-search-001", name="Mathematics 101",
        code="MATH-101", description="Foundational algebra.",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(sub)

    # 3. Class (Grade)
    cls = AcademicClassDB(
        id="class-g5", tenant_id="tenant-search-001", name="Grade 5",
        campus_id="camp-01",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(cls)

    # 4. Section
    sec = AcademicSectionDB(
        id="sec-g5a", tenant_id="tenant-search-001", name="Section A",
        academic_class_id="class-g5", capacity=30,
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(sec)

    # 5. Calendar
    cal = AcademicCalendarDB(
        id="cal-main", tenant_id="tenant-search-001", academic_year_id="yr-2026",
        name="Main Academic Calendar", status="PUBLISHED",
        start_date=datetime(2026, 4, 1), end_date=datetime(2027, 3, 31),
        tags="main,2026",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(cal)

    # 6. Working Day
    wd = WorkingDayDB(
        id="wd-1", tenant_id="tenant-search-001", calendar_id="cal-main",
        date=datetime(2026, 4, 2), day_of_week="THU", day_type="REGULAR",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(wd)

    # 7. Holiday
    hol = HolidayDB(
        id="hol-1", tenant_id="tenant-search-001", calendar_id="cal-main",
        name="Easter Holiday", start_date=datetime(2026, 4, 5), end_date=datetime(2026, 4, 6),
        holiday_type="SCHOOL",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(hol)

    # 8. Policies
    gs = GradingScaleDB(
        id="gs-1", tenant_id="tenant-search-001", academic_year_id="yr-2026",
        name="K-12 Letter Scale", status="PUBLISHED",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(gs)

    pp = PromotionPolicyDB(
        id="pp-1", tenant_id="tenant-search-001", academic_year_id="yr-2026",
        name="General Pass Policy", status="PUBLISHED",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(pp)

    ap = AttendancePolicyDB(
        id="ap-1", tenant_id="tenant-search-001", academic_year_id="yr-2026",
        name="Minimum Attendance Requirement", status="PUBLISHED",
        minimum_attendance_percent=75.0,
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(ap)

    # 9. Workload
    wl = TeacherWorkloadDB(
        id="wl-1", tenant_id="tenant-search-001", teacher_id="emp-001",
        academic_year_id="yr-2026", total_periods_per_week=12, max_weekly_periods=20,
        workload_category="TEACHING_PERIODS",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(wl)

    session.flush()


# ── TC-M8-01: Universal Search General Query ─────────────────────────────────

def test_universal_search_general(session, uow, test_data):
    search_svc = AcademicSearchService(uow)

    # Search for maths (matches SubjectDB)
    res = search_svc.search(q="math")
    assert res.total >= 1
    assert res.items[0].entity_type == "subject"
    assert res.items[0].name == "Mathematics 101"
    assert res.items[0].code == "MATH-101"

    # Search for main calendar (matches tags or name in AcademicCalendarDB)
    res2 = search_svc.search(q="main")
    assert res2.total >= 1
    assert any(i.entity_type == "calendar" for i in res2.items)


# ── TC-M8-02: Universal Search Sanitization & SQLi Block ──────────────────────

def test_universal_search_sanitization(session, uow, test_data):
    search_svc = AcademicSearchService(uow)
    # SQLi pattern like: math' OR '1'='1
    res = search_svc.search(q="math' OR '1'='1")
    # Sanitized query becomes: math OR 11
    # Should not crash, and should match maths or return clean
    assert res.page == 1
    assert isinstance(res.items, list)


# ── TC-M8-03: Universal Search Entity Type Filter ─────────────────────────────

def test_universal_search_filter_by_entity(session, uow, test_data):
    search_svc = AcademicSearchService(uow)

    # Search for "A" with class entity filter (matches "Section A" but filtered out because entity_type="class")
    res = search_svc.search(q="Section", entity_type="class")
    assert res.total == 0

    # Search with "section" entity filter (matches "Section A")
    res2 = search_svc.search(q="Section", entity_type="section")
    assert res2.total == 1
    assert res2.items[0].entity_type == "section"


# ── TC-M8-04: Universal Search Tenant Isolation ──────────────────────────────

def test_universal_search_tenant_isolation(session, uow, test_data):
    search_svc = AcademicSearchService(uow)
    TenantContext.set_tenant_id("tenant-search-999")

    # Search under different tenant should return 0 results
    res = search_svc.search(q="Mathematics")
    assert res.total == 0


# ── TC-M8-05: Universal Search Soft Delete exclusion ──────────────────────────

def test_universal_search_soft_delete(session, uow, test_data):
    search_svc = AcademicSearchService(uow)

    # Soft delete math subject
    sub = session.query(SubjectDB).filter_by(id="sub-maths").first()
    sub.is_deleted = True
    session.flush()

    res = search_svc.search(q="Mathematics")
    assert res.total == 0


# ── TC-M8-06: Analytics Dashboard ────────────────────────────────────────────

def test_analytics_dashboard(session, uow, test_data):
    analytics_svc = AcademicAnalyticsService(uow)
    dash = analytics_svc.get_dashboard()

    # Verify overview metrics
    assert dash.overview.total_subjects == 1
    assert dash.overview.total_classes == 1
    assert dash.overview.total_sections == 1

    # Verify calendar metrics
    assert dash.calendar.total_working_days == 1
    assert dash.calendar.total_holidays == 1

    # Verify policies metrics
    assert dash.policies.total_grading_scales == 1
    assert dash.policies.total_promotion_policies == 1
    assert dash.policies.total_attendance_policies == 1

    # Verify workloads list
    assert len(dash.teacher_workloads) == 1
    assert dash.teacher_workloads[0].teacher_id == "emp-001"
    assert dash.teacher_workloads[0].total_periods_per_week == 12


# ── TC-M8-07: Feature Flags Control ──────────────────────────────────────────

def test_search_analytics_feature_flags(session, uow, test_data):
    search_svc = AcademicSearchService(uow)
    analytics_svc = AcademicAnalyticsService(uow)

    # Disable search flag
    os.environ["ACADEMIC_SEARCH"] = "0"
    with pytest.raises(ValueError, match="ACADEMIC_SEARCH"):
        search_svc.search(q="Maths")

    # Disable analytics flag
    os.environ["ACADEMIC_ANALYTICS"] = "0"
    with pytest.raises(ValueError, match="ACADEMIC_ANALYTICS"):
        analytics_svc.get_dashboard()

    # Clean up env
    del os.environ["ACADEMIC_SEARCH"]
    del os.environ["ACADEMIC_ANALYTICS"]
