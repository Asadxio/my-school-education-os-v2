"""
tests/test_bulk_operations.py
Milestone 9 — Bulk Operations Engine automated test suite
"""
import pytest
import os
from datetime import datetime, UTC
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.shared.events.outbox import Base, OutboxMessage
from src.domain.academics.infrastructure.models import (
    AcademicYearDB, SubjectDB, AcademicClassDB, AcademicSectionDB,
    AcademicCalendarDB, WorkingDayDB, HolidayDB, CalendarEventDB,
    GradingScaleDB, PromotionPolicyDB, AttendancePolicyDB,
    TeacherWorkloadDB, AcademicEnrollmentDB,
    ClassTeacherAssignmentDB, SubjectTeacherAssignmentDB,
    BulkJobDB, BulkJobItemDB, CampusDB
)
from src.domain.academics.application.schemas import (
    BulkPromotionRequest, BulkPromotionRecord,
    BulkEnrollmentRequest, BulkEnrollmentRecord,
    BulkTeacherAssignmentRequest, BulkTeacherAssignmentRecord,
    BulkArchiveRequest, BulkArchiveRecord
)
from src.domain.academics.application.services import (
    BulkJobService, AcademicSearchService, AcademicAnalyticsService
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
    t_token = TenantContext.set_tenant_id("tenant-bulk-001")
    u_token = UserContext.set_user_id("user-bulk-admin")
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
def test_setup(session):
    now = datetime.now(UTC).replace(tzinfo=None)
    # Years
    y1 = AcademicYearDB(
        id="yr-2025", tenant_id="tenant-bulk-001", name="2025-26",
        start_date=datetime(2025, 4, 1), end_date=datetime(2026, 3, 31),
        is_active=False, status="ACTIVE",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    y2 = AcademicYearDB(
        id="yr-2026", tenant_id="tenant-bulk-001", name="2026-27",
        start_date=datetime(2026, 4, 1), end_date=datetime(2027, 3, 31),
        is_active=True, status="ACTIVE",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(y1)
    session.add(y2)

    # Campus
    camp = CampusDB(
        id="camp-bulk", tenant_id="tenant-bulk-001", name="Main Campus",
        address="123 Road", contact_info="111-222",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(camp)

    # Class / Sections
    c5 = AcademicClassDB(
        id="class-g5", tenant_id="tenant-bulk-001", name="Grade 5", campus_id="camp-bulk",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    c6 = AcademicClassDB(
        id="class-g6", tenant_id="tenant-bulk-001", name="Grade 6", campus_id="camp-bulk",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(c5)
    session.add(c6)

    s5a = AcademicSectionDB(
        id="sec-g5a", tenant_id="tenant-bulk-001", name="Section A",
        academic_class_id="class-g5", capacity=30,
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    s6a = AcademicSectionDB(
        id="sec-g6a", tenant_id="tenant-bulk-001", name="Section A",
        academic_class_id="class-g6", capacity=30,
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(s5a)
    session.add(s6a)

    # Student active enrollment in 2025
    e1 = AcademicEnrollmentDB(
        id="enroll-student-1", tenant_id="tenant-bulk-001",
        student_id="student-001", academic_year_id="yr-2025",
        class_id="class-g5", section_id="sec-g5a",
        joined_on=datetime(2025, 4, 2), status="ACTIVE",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(e1)

    session.flush()


# ── TC-M9-01: Bulk Job CRUD & Chunk Processing ───────────────────────────────

def test_bulk_promotion_job_flow(session, uow, test_setup):
    service = BulkJobService(uow)

    # Submit job
    req = BulkPromotionRequest(
        source_year_id="yr-2025",
        target_year_id="yr-2026",
        records=[
            BulkPromotionRecord(student_id="student-001", target_year_id="yr-2026", target_section_id="sec-g6a")
        ]
    )
    job = service.submit_promotion_job(req)
    assert job.status == "QUEUED"
    assert job.total_records == 1

    # Run Chunk Processor
    service.process_job_now(job.job_id, chunk_size=10)

    # Verify job status updated
    final_job = service.get_job(job.job_id)
    assert final_job.status == "SUCCESS"
    assert final_job.processed_records == 1
    assert final_job.failed_records == 0

    # Verify student enrollment promoted in DB
    student_enroll = session.query(AcademicEnrollmentDB).filter_by(
        tenant_id="tenant-bulk-001", student_id="student-001", academic_year_id="yr-2026"
    ).first()
    assert student_enroll is not None
    assert student_enroll.status == "ACTIVE"
    assert student_enroll.section_id == "sec-g6a"


# ── TC-M9-02: Idempotency protection ──────────────────────────────────────────

def test_bulk_job_idempotency(session, uow, test_setup):
    service = BulkJobService(uow)
    req = BulkEnrollmentRequest(records=[
        BulkEnrollmentRecord(student_id="student-002", academic_year_id="yr-2026", class_id="class-g6", section_id="sec-g6a")
    ])

    job_1 = service.submit_enrollment_job(req, idempotency_key="idem-key-01")
    # Submitting again with identical key must return same cached job
    job_2 = service.submit_enrollment_job(req, idempotency_key="idem-key-01")

    assert job_1.job_id == job_2.job_id


# ── TC-M9-03: Concurrency Protection ──────────────────────────────────────────

def test_bulk_job_concurrency_lock(session, uow, test_setup):
    service = BulkJobService(uow)
    req = BulkEnrollmentRequest(records=[
        BulkEnrollmentRecord(student_id="student-003", academic_year_id="yr-2026", class_id="class-g6", section_id="sec-g6a")
    ])

    # Start first job
    job_1 = service.submit_enrollment_job(req)
    
    # Submitting second job targeting same resource/year triggers active check
    with pytest.raises(ValueError, match="Conflict"):
        service.submit_enrollment_job(req)


# ── TC-M9-04: Failure Isolation ──────────────────────────────────────────────

def test_bulk_job_failure_isolation(session, uow, test_setup):
    service = BulkJobService(uow)
    req = BulkEnrollmentRequest(records=[
        # Valid student enrollment
        BulkEnrollmentRecord(student_id="student-ok", academic_year_id="yr-2026", class_id="class-g6", section_id="sec-g6a"),
        # Invalid enrollment (bad section_id)
        BulkEnrollmentRecord(student_id="student-bad", academic_year_id="yr-2026", class_id="class-g6", section_id="sec-invalid")
    ])

    job = service.submit_enrollment_job(req)
    service.process_job_now(job.job_id, chunk_size=5)

    final_job = service.get_job(job.job_id)
    # One invalid record should NOT fail the entire job
    assert final_job.status == "PARTIAL_SUCCESS"
    assert final_job.processed_records == 2
    assert final_job.failed_records == 1


# ── TC-M9-05: Retry Strategy ─────────────────────────────────────────────────

def test_bulk_job_retry_strategy(session, uow, test_setup):
    service = BulkJobService(uow)
    req = BulkEnrollmentRequest(records=[
        BulkEnrollmentRecord(student_id="student-retry", academic_year_id="yr-2026", class_id="class-g6", section_id="sec-invalid")
    ])

    job = service.submit_enrollment_job(req)
    service.process_job_now(job.job_id, chunk_size=5)
    
    # Verify failed
    failed_job = service.get_job(job.job_id)
    assert failed_job.status == "FAILED"

    # Fix the section in DB so retry succeeds
    # (Just mock changing status of the job item record or fixing section is fine)
    # We can create the section sec-invalid in SQLite memory to fix the reference:
    now = datetime.now(UTC).replace(tzinfo=None)
    session.add(AcademicSectionDB(
        id="sec-invalid", tenant_id="tenant-bulk-001", name="Section Invalid Fixed",
        academic_class_id="class-g6", capacity=30,
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    ))
    session.flush()

    # Retry the job
    retried_job = service.retry_job(job.job_id)
    assert retried_job.status == "QUEUED"

    # Re-run processor
    service.process_job_now(job.job_id, chunk_size=5)
    
    final_job = service.get_job(job.job_id)
    assert final_job.status == "SUCCESS"


# ── TC-M9-06: Outbox completed event published ───────────────────────────────

def test_bulk_job_outbox_event(session, uow, test_setup):
    service = BulkJobService(uow)
    req = BulkEnrollmentRequest(records=[
        BulkEnrollmentRecord(student_id="student-event", academic_year_id="yr-2026", class_id="class-g6", section_id="sec-g6a")
    ])

    job = service.submit_enrollment_job(req)
    service.process_job_now(job.job_id, chunk_size=5)

    # Check outbox
    msg = session.query(OutboxMessage).filter_by(event_type="BulkEnrollmentCompleted").first()
    assert msg is not None
    assert msg.payload["payload"]["job_id"] == job.job_id
    assert msg.payload["payload"]["status"] == "SUCCESS"


# ── TC-M9-07: Universal Search Matcher ───────────────────────────────────────

def test_bulk_job_search(session, uow, test_setup):
    job_service = BulkJobService(uow)
    search_service = AcademicSearchService(uow)

    req = BulkEnrollmentRequest(records=[
        BulkEnrollmentRecord(student_id="student-search", academic_year_id="yr-2026", class_id="class-g6", section_id="sec-g6a")
    ])
    job = job_service.submit_enrollment_job(req)

    # Search for the job by operation name
    res = search_service.search(q="ENROLLMENT", entity_type="bulk_job")
    assert res.total >= 1
    assert res.items[0].id == job.job_id


# ── TC-M9-08: Analytics integration ──────────────────────────────────────────

def test_bulk_job_analytics(session, uow, test_setup):
    job_service = BulkJobService(uow)
    analytics_service = AcademicAnalyticsService(uow)

    req = BulkEnrollmentRequest(records=[
        BulkEnrollmentRecord(student_id="student-analytics", academic_year_id="yr-2026", class_id="class-g6", section_id="sec-g6a")
    ])
    job = job_service.submit_enrollment_job(req)
    job_service.process_job_now(job.job_id, chunk_size=5)

    dash = analytics_service.get_dashboard()
    assert dash.bulk_jobs.completed_jobs >= 1
    assert dash.bulk_jobs.running_jobs == 0
