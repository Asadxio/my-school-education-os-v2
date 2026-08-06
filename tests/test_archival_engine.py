"""
tests/test_archival_engine.py
Milestone 10 — Archival & Purging Engine automated test suite (Hardened version)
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
    BulkJobDB, BulkJobItemDB, CampusDB, ArchivedRecordDB,
    RetentionPolicyDB, PurgeRequestDB
)
from src.domain.academics.application.schemas import (
    ArchiveRequest, RestoreRequest, PurgeRequest, LegalHoldRequest,
    RetentionPolicyCreate
)
from src.domain.academics.application.services import (
    ArchivalService, AcademicSearchService, AcademicAnalyticsService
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
    t_token = TenantContext.set_tenant_id("tenant-archive-001")
    u_token = UserContext.set_user_id("user-archive-admin")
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
        id="yr-2025", tenant_id="tenant-archive-001", name="2025-26",
        start_date=datetime(2025, 4, 1), end_date=datetime(2026, 3, 31),
        is_active=False, status="ACTIVE",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(y1)

    # Campus
    camp = CampusDB(
        id="camp-arch", tenant_id="tenant-archive-001", name="Main Campus",
        address="123 Road", contact_info="111-222",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(camp)

    # Class / Sections
    c5 = AcademicClassDB(
        id="class-g5", tenant_id="tenant-archive-001", name="Grade 5", campus_id="camp-arch",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(c5)

    s5a = AcademicSectionDB(
        id="sec-g5a", tenant_id="tenant-archive-001", name="Section A",
        academic_class_id="class-g5", capacity=30,
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(s5a)

    # Student active enrollment in 2025
    e1 = AcademicEnrollmentDB(
        id="enroll-student-1", tenant_id="tenant-archive-001",
        student_id="student-001", academic_year_id="yr-2025",
        class_id="class-g5", section_id="sec-g5a",
        joined_on=datetime(2025, 4, 2), status="ACTIVE",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(e1)

    # Subject
    sub = SubjectDB(
        id="sub-science", tenant_id="tenant-archive-001", name="Science 101",
        code="SCI-101", description="Introductory science",
        created_at=now, updated_at=now, created_by="sys", updated_by="sys", version=1
    )
    session.add(sub)

    session.flush()


# ── TC-M10-01: Compliance Archive & Restore ──────────────────────────────────

def test_archive_and_restore_flow(session, uow, test_setup):
    service = ArchivalService(uow)

    # Archive subject
    req = ArchiveRequest(entity_type="subject", entity_id="sub-science", reason="Archiving Science")
    archived = service.archive_record(req)

    assert archived.entity_id == "sub-science"
    assert archived.entity_type == "subject"
    assert archived.archive_version == 1
    assert archived.checksum is not None

    # Verify soft deleted in database
    sub = session.query(SubjectDB).execution_options(include_deleted=True).filter_by(id="sub-science").first()
    assert sub.is_deleted is True

    # Preview Restore (Item 7)
    rest_req = RestoreRequest(entity_type="subject", entity_id="sub-science")
    preview = service.preview_restore(rest_req)
    assert len(preview.conflicts) == 0
    assert len(preview.missing_parents) == 0

    # Restore the subject
    service.restore_record(rest_req)

    # Verify no longer deleted
    sub_restored = session.query(SubjectDB).filter_by(id="sub-science").first()
    assert sub_restored is not None
    assert sub_restored.is_deleted is False


# ── TC-M10-02: Restore Validation Parent Missing Conflict ──────────────────────

def test_restore_validation_parent_missing(session, uow, test_setup):
    service = ArchivalService(uow)

    # Archive Class Grade 5
    req = ArchiveRequest(entity_type="class", entity_id="class-g5", reason="Archiving Class")
    service.archive_record(req)

    # Soft delete/archive the Campus camp-arch as well
    camp = session.query(CampusDB).filter_by(id="camp-arch").first()
    camp.is_deleted = True
    session.flush()

    # Preview Restore: class-g5 should fail validation because parent Campus camp-arch is missing/deleted!
    rest_req = RestoreRequest(entity_type="class", entity_id="class-g5")
    preview = service.preview_restore(rest_req)
    
    assert len(preview.missing_parents) >= 1
    assert "Campus" in preview.missing_parents[0]

    # Attempting restore raises ValueError (never partially restore!)
    with pytest.raises(ValueError, match="Restore validation failed"):
        service.restore_record(rest_req)


# ── TC-M10-03: Two-step Purging with Legal Hold Block ─────────────────────────

def test_two_step_purging_with_legal_hold(session, uow, test_setup):
    service = ArchivalService(uow)

    # Archive subject
    req = ArchiveRequest(entity_type="subject", entity_id="sub-science", reason="Archiving Science")
    service.archive_record(req)

    # Apply Legal Hold with reason & note details (Item 6)
    hold_req = LegalHoldRequest(
        entity_type="subject", entity_id="sub-science",
        reason="Litigation", notes="Hold notes detail"
    )
    service.apply_legal_hold(hold_req)

    # Try purging: Step 1 (Request Purge) blocks due to legal hold
    purge_req = PurgeRequest(
        entity_type="subject", entity_id="sub-science",
        confirmation_token="PURGE-sub-science", reason="End of lifecycle"
    )
    with pytest.raises(ValueError, match="Cannot request purge: Legal hold is active"):
        service.request_purge(purge_req)

    # Remove hold
    service.remove_legal_hold(hold_req)

    # Two-step purge workflow
    # Step 1: Request Purge
    pr_resp = service.request_purge(purge_req)
    assert pr_resp.status == "PENDING"

    # Step 2: Approve Purge
    app_resp = service.approve_purge(pr_resp.id)
    assert app_resp.status == "APPROVED"

    # Execute physical delete asynchronously/worker
    service.execute_purge_job(pr_resp.id)

    # Verify physically deleted from database
    sub_phys = session.query(SubjectDB).execution_options(include_deleted=True).filter_by(id="sub-science").first()
    assert sub_phys is None


# ── TC-M10-04: Retention Policies with Granular Periods ────────────────────────

def test_granular_retention_expiry(session, uow, test_setup):
    service = ArchivalService(uow)

    # Set retention: Attendance policy -> 30 days (Item 5)
    dto = RetentionPolicyCreate(resource_type="attendance", retention_unit="DAYS", retention_value=30)
    policy = service.configure_retention(dto)

    assert policy.retention_unit == "DAYS"
    assert policy.retention_value == 30


# ── TC-M10-05: Universal Search Integration ───────────────────────────────────

def test_archive_search_integration(session, uow, test_setup):
    arch_service = ArchivalService(uow)
    search_service = AcademicSearchService(uow)

    # Archive subject
    req = ArchiveRequest(entity_type="subject", entity_id="sub-science", reason="Archiving Science")
    arch_service.archive_record(req)

    # normal search: 0
    res_normal = search_service.search(q="Science")
    assert res_normal.total == 0

    # only_archived=True (Item 10)
    res_only = search_service.search(q="Science", only_archived=True)
    assert res_only.total >= 1


# ── TC-M10-06: Hardened Analytics metrics ──────────────────────────────────────

def test_archive_hardened_analytics(session, uow, test_setup):
    arch_service = ArchivalService(uow)
    analytics_service = AcademicAnalyticsService(uow)

    # Archive subject
    req = ArchiveRequest(entity_type="subject", entity_id="sub-science", reason="Archiving Science")
    arch_service.archive_record(req)

    dash = analytics_service.get_dashboard()
    assert dash.archival.archived_records == 1
    assert dash.archival.purge_success_rate == 100.0
    assert dash.archival.retention_backlog == 0
