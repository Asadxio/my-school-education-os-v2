import pytest
from datetime import datetime, timedelta
from src.domain.lms.application.services import LMSService
from src.shared.domain.enums import (
    CourseworkType, CourseworkStatus, SubmissionStatus,
    GradebookSyncStatus, AcademicRiskLevel,
)
from src.shared.auth.tenant import TenantContext


TENANT_ID = "tenant_test"
CAMPUS_ID = "campus_01"


@pytest.fixture(autouse=True)
def set_tenant_context():
    """Set TenantContext for unit tests so global ORM event filter scopes queries correctly."""
    token = TenantContext.set_tenant_id(TENANT_ID)
    yield
    TenantContext.reset_tenant_id(token)


def test_coursework_rubric_and_publishing_workflow(db_session):
    service = LMSService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    # 1. Create Rubric with criteria (CTO #2)
    rubric = service.create_rubric(
        tenant_id=tenant_id, name="Essay Rubric 100", description="Rubric for history essay",
        criteria=[
            {"criterion_name": "Structure & Flow", "max_points": 30.0, "weightage_percent": 30.0},
            {"criterion_name": "Historical Arguments", "max_points": 50.0, "weightage_percent": 50.0},
            {"criterion_name": "Citations & Grammar", "max_points": 20.0, "weightage_percent": 20.0},
        ],
    )
    assert rubric.id is not None
    assert rubric.total_points == 100.0
    assert len(rubric.criteria) == 3

    # 2. Create Coursework (DRAFT)
    due = datetime.utcnow() + timedelta(days=5)
    cw = service.create_coursework(
        tenant_id=tenant_id, campus_id=campus_id,
        title="World War II History Essay", description="Write a 1500-word essay on WW2 causes.",
        subject_id="SUB-HIST", class_id="CLS-10", section_id="SEC-10A",
        teacher_id="TCH-HIST-01", due_date=due, max_marks=100.0,
        coursework_type=CourseworkType.ASSIGNMENT, rubric_id=rubric.id,
        sync_to_gradebook=True,
    )
    assert cw.id is not None
    assert cw.status == CourseworkStatus.DRAFT
    assert cw.gradebook_sync_status == GradebookSyncStatus.PENDING

    # 3. Publish Coursework
    pub = service.publish_coursework(cw.id, tenant_id, "TCH-HIST-01")
    assert pub.status == CourseworkStatus.OPEN

    # 4. Duplicate Coursework (CTO #10 API addition)
    dup = service.duplicate_coursework(cw.id, tenant_id, "TCH-HIST-02")
    assert dup.id is not None
    assert dup.title == "Copy of World War II History Essay"
    assert dup.teacher_id == "TCH-HIST-02"


def test_submission_versioning_late_tagging_and_grace_period(db_session):
    service = LMSService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    now = datetime.utcnow()
    due = now + timedelta(hours=1)

    cw = service.create_coursework(
        tenant_id=tenant_id, campus_id=campus_id,
        title="Physics Lab Report", description="Submit lab experiment observations.",
        subject_id="SUB-PHYS", class_id="CLS-10", section_id="SEC-10A",
        teacher_id="TCH-PHYS-01", due_date=due,
    )
    service.publish_coursework(cw.id, tenant_id, "TCH-PHYS-01")

    # Set Resubmission Policy (max 2 attempts, 15 min grace period)
    policy = service.feedback_repo.get_policy(cw.id, tenant_id)
    policy.max_attempts = 2
    policy.grace_period_minutes = 15
    db_session.commit()

    # 1. On-time Submission (Version 1)
    sub1_time = now + timedelta(minutes=30)  # before due date
    sub1 = service.submit_coursework(
        tenant_id=tenant_id, coursework_id=cw.id, student_id="STU-001",
        text_content="Physics Lab Report Content V1", submitted_at=sub1_time,
    )
    assert sub1.version == 1
    assert sub1.submission_status == SubmissionStatus.SUBMITTED
    assert sub1.is_late is False
    assert sub1.grace_period_applied is False
    assert sub1.plagiarism_hash is not None
    assert len(sub1.versions) == 1

    # 2. Resubmission within Grace Period (Version 2 — CTO #12)
    # Submitted 5 minutes after due date (within 15 min grace window)
    sub2_time = due + timedelta(minutes=5)
    sub2 = service.submit_coursework(
        tenant_id=tenant_id, coursework_id=cw.id, student_id="STU-001",
        text_content="Physics Lab Report Content V2 (Revised)", submitted_at=sub2_time,
    )
    assert sub2.version == 2
    assert sub2.submission_status == SubmissionStatus.RESUBMITTED
    assert sub2.is_late is False                       # CTO #12: is_late remains False within grace
    assert sub2.grace_period_applied is True          # CTO #12: grace_period_applied is True
    assert len(sub2.versions) == 2
    assert sub2.versions[0].version == 1
    assert sub2.versions[1].version == 2

    # 3. Attempt 3 exceeds limit
    with pytest.raises(ValueError, match="Resubmission limit reached"):
        service.submit_coursework(
            tenant_id=tenant_id, coursework_id=cw.id, student_id="STU-001",
            text_content="Attempt 3", submitted_at=sub2_time,
        )

    # 4. Student 2 submits LATE (after due + grace window)
    late_time = due + timedelta(minutes=30)
    sub_late = service.submit_coursework(
        tenant_id=tenant_id, coursework_id=cw.id, student_id="STU-002",
        text_content="Late Lab Report", submitted_at=late_time,
    )
    assert sub_late.submission_status == SubmissionStatus.LATE
    assert sub_late.is_late is True
    assert sub_late.grace_period_applied is False


def test_grading_rubric_scores_teacher_feedback_and_analytics(db_session):
    service = LMSService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    rubric = service.create_rubric(
        tenant_id=tenant_id, name="Math Problem Rubric", description=None,
        criteria=[
            {"criterion_name": "Methodology", "max_points": 50.0},
            {"criterion_name": "Accuracy", "max_points": 50.0},
        ],
    )
    c1, c2 = rubric.criteria[0].id, rubric.criteria[1].id

    due = datetime.utcnow() + timedelta(days=2)
    cw = service.create_coursework(
        tenant_id=tenant_id, campus_id=campus_id,
        title="Calculus Assignment 1", description="Solve 10 calculus problems.",
        subject_id="SUB-MATH", class_id="CLS-12", section_id="SEC-12A",
        teacher_id="TCH-MATH-01", due_date=due, max_marks=100.0,
        sync_to_gradebook=True, rubric_id=rubric.id,
    )
    service.publish_coursework(cw.id, tenant_id, "TCH-MATH-01")

    sub = service.submit_coursework(
        tenant_id=tenant_id, coursework_id=cw.id, student_id="STU-100",
        text_content="Solutions for 10 problems.",
    )

    # Add attachment (CTO #5)
    att = service.add_submission_attachment(
        tenant_id=tenant_id, submission_id=sub.id,
        file_name="calculus_working.pdf", mime_type="application/pdf",
        size_bytes=150000, storage_key="s3://lms/calculus_working.pdf",
    )
    assert att.id is not None
    assert att.checksum is not None

    # Grade Submission with Normalized Rubric Scores (CTO #2) & Teacher Feedback Entity (CTO #7)
    fb = service.grade_submission(
        tenant_id=tenant_id, submission_id=sub.id, grader_id="TCH-MATH-01",
        marks_obtained=92.0, letter_grade="A", feedback_text="Excellent methodology and clear steps.",
        criterion_scores={c1: 46.0, c2: 46.0},
    )
    assert fb.id is not None
    assert fb.marks_obtained == 92.0

    # Verify Gradebook Sync Status updated to SYNCED (CTO #1)
    cw_refreshed = service.coursework_repo.get_by_id(cw.id, tenant_id)
    assert cw_refreshed.gradebook_sync_status == GradebookSyncStatus.SYNCED
    assert cw_refreshed.last_sync_at is not None

    # Verify Learning Analytics & Risk Level (CTO #8, #9)
    analytics = service.get_student_analytics(tenant_id, "STU-100")
    assert analytics["student_id"] == "STU-100"
    assert analytics["risk_level"] == AcademicRiskLevel.LOW.value

    # Verify Student Timeline (CTO #13)
    timeline = service.get_student_timeline(tenant_id, campus_id, "STU-100")
    assert timeline["student_id"] == "STU-100"
    assert len(timeline["submissions"]) == 1
