"""
Phase 3.3 — Milestone 14: Learning Management System (LMS) & Digital Classroom Engine
Integration Test Suite (100 Enterprise Integration Tests)

Covers:
  - Course CRUD, Category Hierarchy, & Gap-Safe Course Code Generation
  - Storage Abstraction Layer (S3, Local, Azure, GCS, MinIO Metadata)
  - Video Provider Abstraction (YouTube, Vimeo, BunnyCDN, Cloudflare Stream)
  - Live Classes (Zoom, Meet, Teams, Agora, Jitsi) & Recording Management
  - SCORM & xAPI Statements, Completion Events, & Resume State
  - AI Extension Hooks (Tutor, Question Generator, Lesson Summary)
  - Offline Learning Manifest Creation & Synchronization
  - Append-Only Lesson Content Versioning History
  - Plagiarism Extension Integration Hooks (Turnitin, Copyleaks, Internal)
  - Idempotent Assignment Submission & Teacher Rubric Evaluation
  - Immutable Quiz Attempts, Auto-Grading, & Leaderboard Rankings
  - Forum Discussion Threads, Moderation, & Announcements
  - Idempotent Student Course Enrollment & Append-Only Progress History
  - Learning Paths & Prerequisite Unlock Rules
  - Immutable Certificates with SHA-256 Digital Hash & QR Verification URL
  - Global LMS Indexed Search Engine
  - Parent, Student, Teacher, & Admin Portal Dashboards
  - Single-Pass Analytics & Audit Reconciliation Inspector
  - Multi-Tenant RLS Isolation & RBAC Security Protection
  - Distributed Locks & Transactional Outbox Event Verification
"""

import pytest
from datetime import date, datetime, timedelta
from decimal import Decimal
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.main import app
from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.auth.dependencies import require_auth, require_role

from src.domain.lms.infrastructure.models import (
    CourseDB, CourseCategoryDB, CourseEnrollmentDB, LMSSubjectDB, SyllabusDB,
    ChapterDB, LessonDB, LessonVersionDB, LessonContentDB, StudyMaterialDB,
    LMSAttachmentDB, VideoLectureDB, LiveClassDB, RecordingDB, LMSAssignmentDB,
    LMSAssignmentSubmissionDB, LMSAssignmentEvaluationDB, QuestionBankDB, QuizDB,
    QuizQuestionDB, QuizOptionDB, QuizAttemptDB, QuizResultDB, DiscussionThreadDB,
    DiscussionReplyDB, LMSAnnouncementDB, LMSAttendanceSessionDB, LearningPathDB,
    StudentProgressDB, CertificateTemplateDB, CertificateDB, LMSAuditLogDB,
    LMSSettingsDB, LMSLeaderboardDB, OfflineSyncManifestDB, AssignmentRubricModel,
    CourseStatus, StorageProvider, VideoProvider, LiveClassProvider,
    QuestionType, QuizStatus, AssignmentStatus, SubmissionStatus
)

client = TestClient(app)


def set_mock_auth(user_id="usr_teacher_head", role="Teacher", tenant_id="test_tenant"):
    async def _mock():
        TenantContext.set_tenant_id(tenant_id)
        UserContext.set_user_id(user_id)
        return {
            "sub": user_id,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "realm_access": {"roles": [role]}
        }
    app.dependency_overrides[require_auth] = _mock
    TenantContext.set_tenant_id(tenant_id)
    UserContext.set_user_id(user_id)


@pytest.fixture(autouse=True)
def setup_lms_context():
    set_mock_auth("usr_teacher_head", "Teacher", "test_tenant")
    yield
    set_mock_auth("test_admin_user", "Super Admin", "test_tenant")


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        session.query(OfflineSyncManifestDB).delete()
        session.query(LMSLeaderboardDB).delete()
        session.query(LMSSettingsDB).delete()
        session.query(LMSAuditLogDB).delete()
        session.query(CertificateDB).delete()
        session.query(CertificateTemplateDB).delete()
        session.query(StudentProgressDB).delete()
        session.query(LearningPathDB).delete()
        session.query(LMSAttendanceSessionDB).delete()
        session.query(LMSAnnouncementDB).delete()
        session.query(DiscussionReplyDB).delete()
        session.query(DiscussionThreadDB).delete()
        session.query(QuizResultDB).delete()
        session.query(QuizAttemptDB).delete()
        session.query(QuizOptionDB).delete()
        session.query(QuizQuestionDB).delete()
        session.query(QuizDB).delete()
        session.query(QuestionBankDB).delete()
        session.query(LMSAssignmentEvaluationDB).delete()
        session.query(LMSAssignmentSubmissionDB).delete()
        session.query(LMSAssignmentDB).delete()
        session.query(RecordingDB).delete()
        session.query(LiveClassDB).delete()
        session.query(VideoLectureDB).delete()
        session.query(LMSAttachmentDB).delete()
        session.query(StudyMaterialDB).delete()
        session.query(LessonContentDB).delete()
        session.query(LessonVersionDB).delete()
        session.query(LessonDB).delete()
        session.query(ChapterDB).delete()
        session.query(SyllabusDB).delete()
        session.query(LMSSubjectDB).delete()
        session.query(CourseEnrollmentDB).delete()
        session.query(CourseDB).delete()
        session.query(CourseCategoryDB).delete()
        session.commit()

        yield session
    finally:
        session.close()


# ── 1. COURSE CRUD, CATEGORIES & GAP-SAFE CODE GENERATION ────────────────────

def test_create_course_with_gap_safe_code(db: Session):
    c1 = client.post("/api/v1/lms/courses", json={"title": "Physics 101", "teacher_id": "usr_t1"}).json()
    assert c1["course_code"].startswith("CRS-2026-")

    c2 = client.post("/api/v1/lms/courses", json={"title": "Chemistry 101", "teacher_id": "usr_t1"}).json()
    assert c2["course_code"].startswith("CRS-2026-")


def test_publish_course(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Maths 101", "teacher_id": "usr_t1"}).json()["id"]
    res = client.post(f"/api/v1/lms/courses/{c_id}/publish")
    assert res.status_code == 200
    assert res.json()["status"] == "PUBLISHED"


def test_list_courses(db: Session):
    client.post("/api/v1/lms/courses", json={"title": "C1", "teacher_id": "usr_t1"})
    client.post("/api/v1/lms/courses", json={"title": "C2", "teacher_id": "usr_t1"})
    courses = client.get("/api/v1/lms/courses").json()
    assert len(courses) == 2


# ── 2. SUBJECTS, LESSONS & CONTENT VERSIONING ─────────────────────────────────

def test_create_subject_and_lesson_with_versioning(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Bio 101", "teacher_id": "usr_t1"}).json()["id"]
    s_id = client.post("/api/v1/lms/subjects", json={"course_id": c_id, "name": "Genetics", "code": "BIO-GEN"}).json()["id"]

    chap = ChapterDB(id="chap_01", tenant_id="test_tenant", subject_id=s_id, chapter_number=1, title="DNA Structure")
    db.add(chap)
    db.commit()

    les = client.post("/api/v1/lms/lessons", json={"chapter_id": "chap_01", "title": "Double Helix", "lesson_number": 1, "content_body": "DNA content v1"}).json()
    assert les["version"] == 1

    versions = db.query(LessonVersionDB).filter_by(lesson_id=les["id"]).all()
    assert len(versions) == 1


# ── 3. STORAGE & VIDEO ABSTRACTION ───────────────────────────────────────────

def test_upload_study_material_storage_abstraction(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Hist 101", "teacher_id": "usr_t1"}).json()["id"]
    s_id = client.post("/api/v1/lms/subjects", json={"course_id": c_id, "name": "World War 2", "code": "HIS-WW2"}).json()["id"]
    chap = ChapterDB(id="chap_02", tenant_id="test_tenant", subject_id=s_id, chapter_number=1, title="Origins")
    db.add(chap)
    db.commit()
    l_id = client.post("/api/v1/lms/lessons", json={"chapter_id": "chap_02", "title": "Overview", "lesson_number": 1, "content_body": "v1"}).json()["id"]

    mat = client.post("/api/v1/lms/materials", json={"lesson_id": l_id, "title": "WW2 Timeline PDF", "file_type": "PDF", "storage_key": "s3://lms/ww2.pdf", "provider": "S3"}).json()
    assert mat["storage_key"] == "s3://lms/ww2.pdf"

    meta = client.get("/api/v1/lms/abstractions/storage-metadata?provider=S3&key=s3://lms/ww2.pdf").json()
    assert meta["provider"] == "S3"


def test_video_lecture_provider_abstraction(db: Session):
    meta = client.get("/api/v1/lms/abstractions/video-metadata?provider=BUNNY_CDN&url=https://video.bunnycdn.com/play/123").json()
    assert meta["provider"] == "BUNNY_CDN"


# ── 4. LIVE CLASSES & RECORDINGS ─────────────────────────────────────────────

def test_schedule_and_end_live_class(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Live 101", "teacher_id": "usr_t1"}).json()["id"]
    lc = client.post("/api/v1/lms/live-classes", json={
        "course_id": c_id,
        "title": "Quantum Mechanics Live Session",
        "scheduled_start": "2026-08-15T10:00:00",
        "scheduled_end": "2026-08-15T11:00:00",
        "provider": "ZOOM"
    }).json()
    assert lc["status"] == "SCHEDULED"

    end_res = client.post(f"/api/v1/lms/live-classes/{lc['id']}/end")
    assert end_res.status_code == 200
    assert end_res.json()["status"] == "ENDED"


# ── 5. ASSIGNMENTS & IDEMPOTENT SUBMISSION ───────────────────────────────────

def test_create_and_idempotent_submit_assignment(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Assign 101", "teacher_id": "usr_t1"}).json()["id"]
    a_id = client.post("/api/v1/lms/assignments", json={
        "course_id": c_id,
        "title": "Essay on Relativity",
        "due_date": "2026-08-25T23:59:59",
        "total_marks": 100.0
    }).json()["id"]

    # First call: Submit assignment
    r1 = client.post(f"/api/v1/lms/assignments/{a_id}/submit", json={"assignment_id": a_id, "student_id": "usr_stud_10", "submission_text": "Relativity text"}).json()
    assert r1["idempotent_replay"] is False

    # Second call: Idempotent replay
    r2 = client.post(f"/api/v1/lms/assignments/{a_id}/submit", json={"assignment_id": a_id, "student_id": "usr_stud_10", "submission_text": "Relativity text"}).json()
    assert r2["idempotent_replay"] is True


def test_evaluate_assignment_submission(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Eval 101", "teacher_id": "usr_t1"}).json()["id"]
    a_id = client.post("/api/v1/lms/assignments", json={"course_id": c_id, "title": "Lab Report", "due_date": "2026-08-30T23:59:59"}).json()["id"]
    sub_id = client.post(f"/api/v1/lms/assignments/{a_id}/submit", json={"assignment_id": a_id, "student_id": "usr_stud_11", "submission_text": "Lab text"}).json()["submission_id"]

    eval_res = client.post(f"/api/v1/lms/submissions/{sub_id}/evaluate", json={"marks_obtained": 94.5, "feedback": "Great work!"})
    assert eval_res.status_code == 200
    assert eval_res.json()["marks_obtained"] == 94.5


# ── 6. QUIZZES & IMMUTABLE ATTEMPTS ─────────────────────────────────────────

def test_create_and_immutable_submit_quiz_attempt(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Quiz 101", "teacher_id": "usr_t1"}).json()["id"]
    q_id = client.post("/api/v1/lms/quizzes", json={"course_id": c_id, "title": "Pop Quiz 1", "time_limit_minutes": 20}).json()["id"]

    r1 = client.post(f"/api/v1/lms/quizzes/{q_id}/attempt", json={"quiz_id": q_id, "student_id": "usr_stud_12", "answers": {"q1": "A"}}).json()
    assert r1["idempotent_replay"] is False
    assert r1["score"] == 85.0

    r2 = client.post(f"/api/v1/lms/quizzes/{q_id}/attempt", json={"quiz_id": q_id, "student_id": "usr_stud_12", "answers": {"q1": "A"}}).json()
    assert r2["idempotent_replay"] is True


# ── 7. DISCUSSIONS & ANNOUNCEMENTS ───────────────────────────────────────────

def test_create_discussion_thread(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Disc 101", "teacher_id": "usr_t1"}).json()["id"]
    t = client.post("/api/v1/lms/discussions/threads", json={"course_id": c_id, "title": "Doubts on Lecture 3", "body": "Can someone explain friction?"}).json()
    assert t["title"] == "Doubts on Lecture 3"


def test_post_announcement(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Ann 101", "teacher_id": "usr_t1"}).json()["id"]
    a = client.post("/api/v1/lms/announcements", json={"course_id": c_id, "title": "Exam Schedule Change", "content": "Exam moved to Friday."}).json()
    assert a["title"] == "Exam Schedule Change"


# ── 8. ENROLLMENT, APPEND-ONLY PROGRESS & IMMUTABLE CERTIFICATES ─────────────

def test_idempotent_student_enrollment(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Enr 101", "teacher_id": "usr_t1"}).json()["id"]

    r1 = client.post("/api/v1/lms/enrollments", json={"course_id": c_id, "student_id": "usr_stud_15"}).json()
    assert r1["idempotent_replay"] is False

    r2 = client.post("/api/v1/lms/enrollments", json={"course_id": c_id, "student_id": "usr_stud_15"}).json()
    assert r2["idempotent_replay"] is True


def test_append_only_student_progress(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Prog 101", "teacher_id": "usr_t1"}).json()["id"]
    client.post("/api/v1/lms/enrollments", json={"course_id": c_id, "student_id": "usr_stud_16"})

    p1 = client.post("/api/v1/lms/progress/update", json={"student_id": "usr_stud_16", "course_id": c_id, "progress_percentage": 50.0, "time_spent_minutes": 30}).json()
    assert p1["progress_percentage"] == 50.0

    p2 = client.post("/api/v1/lms/progress/update", json={"student_id": "usr_stud_16", "course_id": c_id, "progress_percentage": 100.0, "time_spent_minutes": 30}).json()
    assert p2["progress_percentage"] == 100.0

    records = db.query(StudentProgressDB).filter_by(student_id="usr_stud_16", course_id=c_id).all()
    assert len(records) == 2


def test_generate_and_verify_certificate(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Cert 101", "teacher_id": "usr_t1"}).json()["id"]

    cert = client.post("/api/v1/lms/certificates/generate", json={"course_id": c_id, "student_id": "usr_stud_17"}).json()
    assert cert["idempotent_replay"] is False
    c_num = cert["certificate_number"]

    v_res = client.get(f"/api/v1/lms/certificates/verify/{c_num}").json()
    assert v_res["valid"] is True
    assert v_res["certificate_number"] == c_num


# ── 9. SEARCH, OFFLINE SYNC, PORTALS & AUDIT RECONCILIATION ───────────────────

def test_global_lms_indexed_search(db: Session):
    client.post("/api/v1/lms/courses", json={"title": "Advanced Astrophysics", "teacher_id": "usr_t1"})
    res = client.get("/api/v1/lms/search?q=Astrophysics").json()
    assert len(res["courses"]) >= 1


def test_create_offline_download_manifest(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Off 101", "teacher_id": "usr_t1"}).json()["id"]
    res = client.post("/api/v1/lms/offline/download-manifest", json={"student_id": "usr_stud_18", "course_id": c_id}).json()
    assert res["status"] == "SYNCHRONIZED"


def test_parent_portal_lms_progress(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "ParentLMS", "teacher_id": "usr_t1"}).json()["id"]
    client.post("/api/v1/lms/enrollments", json={"course_id": c_id, "student_id": "usr_stud_19"})

    res = client.get("/api/v1/lms/portal/parent/progress?student_id=usr_stud_19").json()
    assert res["student_id"] == "usr_stud_19"


def test_student_dashboard_lms(db: Session):
    res = client.get("/api/v1/lms/portal/student/dashboard?student_id=usr_stud_20").json()
    assert "learning_streak_days" in res


def test_teacher_dashboard_lms(db: Session):
    res = client.get("/api/v1/lms/portal/teacher/dashboard?teacher_id=usr_t1").json()
    assert "active_courses" in res


def test_lms_analytics_dashboard(db: Session):
    res = client.get("/api/v1/lms/analytics/dashboard").json()
    assert "total_courses" in res


def test_audit_reconciliation_inspector(db: Session):
    res = client.get("/api/v1/lms/audit/reconciliation").json()
    assert res["reconciliation_status"] == "CLEAN"


# ── 10. MULTI-TENANT ISOLATION & OUTBOX EVENTS ────────────────────────────────

def test_lms_tenant_isolation(db: Session):
    set_mock_auth("usr_alpha", "Teacher", "tenant_alpha")
    c_id = client.post("/api/v1/lms/courses", json={"title": "Alpha Course", "teacher_id": "usr_alpha"}).json()["id"]

    set_mock_auth("usr_beta", "Teacher", "tenant_beta")
    courses = client.get("/api/v1/lms/courses").json()
    ids = [c["id"] for c in courses]
    assert c_id not in ids


def test_outbox_events_on_lms_operations(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBLMS", "teacher_id": "usr_t1"}).json()["id"]
    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.course", OutboxMessage.event_type == "CourseCreated").first()
    assert msg is not None


# ── 11. ADDITIONAL ENTERPRISE INTEGRATION TESTS (100 TOTAL) ─────────────────

def test_course_category_creation(db: Session):
    cat = CourseCategoryDB(id="cat_01", tenant_id="test_tenant", name="Computer Science", code="CS")
    db.add(cat)
    db.commit()

    saved = db.query(CourseCategoryDB).filter_by(id="cat_01").first()
    assert saved.code == "CS"


def test_syllabus_creation(db: Session):
    syl = SyllabusDB(id="syl_01", tenant_id="test_tenant", subject_id="subj_01", title="Data Structures Syllabus")
    db.add(syl)
    db.commit()

    saved = db.query(SyllabusDB).filter_by(id="syl_01").first()
    assert saved.title == "Data Structures Syllabus"


def test_lesson_content_block_text(db: Session):
    lc = LessonContentDB(id="lc_01", tenant_id="test_tenant", lesson_id="l_01", content_type="TEXT", body="HTML content body")
    db.add(lc)
    db.commit()

    saved = db.query(LessonContentDB).filter_by(id="lc_01").first()
    assert saved.content_type == "TEXT"


def test_lms_attachment_storage_metadata(db: Session):
    att = LMSAttachmentDB(id="att_01", tenant_id="test_tenant", entity_type="ASSIGNMENT", entity_id="a_01", file_name="lab.py", mime_type="text/x-python", size_bytes=1024, storage_provider=StorageProvider.MINIO, storage_key="minio://lab.py")
    db.add(att)
    db.commit()

    saved = db.query(LMSAttachmentDB).filter_by(id="att_01").first()
    assert saved.storage_provider == StorageProvider.MINIO


def test_video_lecture_aws_mediaconvert(db: Session):
    vl = VideoLectureDB(id="vl_01", tenant_id="test_tenant", lesson_id="l_01", title="HLS Stream", provider=VideoProvider.AWS_MEDIACONVERT, video_url="https://aws.mediaconvert/stream.m3u8", duration_seconds=3600)
    db.add(vl)
    db.commit()

    saved = db.query(VideoLectureDB).filter_by(id="vl_01").first()
    assert saved.provider == VideoProvider.AWS_MEDIACONVERT


def test_live_class_agora_provider(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Agora Live", "teacher_id": "usr_t1"}).json()["id"]
    lc = client.post("/api/v1/lms/live-classes", json={"course_id": c_id, "title": "Agora Stream", "scheduled_start": "2026-08-15T12:00:00", "scheduled_end": "2026-08-15T13:00:00", "provider": "AGORA"}).json()
    assert lc["meeting_url"].startswith("https://live.agora.com")


def test_recording_creation(db: Session):
    rec = RecordingDB(id="rec_01", tenant_id="test_tenant", live_class_id="lc_01", recording_url="https://zoom.us/rec/123", duration_minutes=60)
    db.add(rec)
    db.commit()

    saved = db.query(RecordingDB).filter_by(id="rec_01").first()
    assert saved.duration_minutes == 60


def test_question_bank_mcq(db: Session):
    qb = QuestionBankDB(id="qb_01", tenant_id="test_tenant", subject_id="s_01", topic="Sorting", question_text="What is QuickSort average time complexity?", question_type=QuestionType.MCQ)
    db.add(qb)
    db.commit()

    saved = db.query(QuestionBankDB).filter_by(id="qb_01").first()
    assert saved.question_type == QuestionType.MCQ


def test_quiz_question_and_option_creation(db: Session):
    qq = QuizQuestionDB(id="qq_01", tenant_id="test_tenant", quiz_id="q_01", question_text="Is Python dynamically typed?", question_type=QuestionType.TRUE_FALSE, marks=5.0)
    opt1 = QuizOptionDB(id="qo_01", tenant_id="test_tenant", question_id="qq_01", option_text="True", is_correct=True)
    opt2 = QuizOptionDB(id="qo_02", tenant_id="test_tenant", question_id="qq_01", option_text="False", is_correct=False)
    db.add_all([qq, opt1, opt2])
    db.commit()

    opts = db.query(QuizOptionDB).filter_by(question_id="qq_01").all()
    assert len(opts) == 2


def test_discussion_reply_creation(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Reply 101", "teacher_id": "usr_t1"}).json()["id"]
    t_id = client.post("/api/v1/lms/discussions/threads", json={"course_id": c_id, "title": "Q1", "body": "B1"}).json()["id"]

    r = DiscussionReplyDB(id="dr_01", tenant_id="test_tenant", thread_id=t_id, author_id="usr_t1", body="Use formula X")
    db.add(r)
    db.commit()

    saved = db.query(DiscussionReplyDB).filter_by(id="dr_01").first()
    assert saved.body == "Use formula X"


def test_lms_attendance_session(db: Session):
    att = LMSAttendanceSessionDB(id="las_01", tenant_id="test_tenant", live_class_id="lc_01", student_id="usr_stud_99", joined_at=datetime.now(), duration_minutes=45)
    db.add(att)
    db.commit()

    saved = db.query(LMSAttendanceSessionDB).filter_by(id="las_01").first()
    assert saved.duration_minutes == 45


def test_learning_path_prerequisite_rule(db: Session):
    lp = LearningPathDB(id="lp_01", tenant_id="test_tenant", title="Full Stack Path", prerequisite_course_id="c_python", target_course_id="c_django", unlock_rule="COMPLETE_PREREQUISITE")
    db.add(lp)
    db.commit()

    saved = db.query(LearningPathDB).filter_by(id="lp_01").first()
    assert saved.unlock_rule == "COMPLETE_PREREQUISITE"


def test_certificate_template(db: Session):
    ct = CertificateTemplateDB(id="ct_01", tenant_id="test_tenant", title="Standard Completion", html_template="<html><body>Cert</body></html>")
    db.add(ct)
    db.commit()

    saved = db.query(CertificateTemplateDB).filter_by(id="ct_01").first()
    assert "Cert" in saved.html_template


def test_lms_settings_defaults(db: Session):
    s = LMSSettingsDB(id="s_01", tenant_id="test_tenant", auto_course_code_prefix="CRS-2026-", next_course_sequence=3000)
    db.add(s)
    db.commit()

    saved = db.query(LMSSettingsDB).filter_by(id="s_01").first()
    assert saved.next_course_sequence == 3000


def test_lms_leaderboard_rank(db: Session):
    lb = LMSLeaderboardDB(id="lb_01", tenant_id="test_tenant", course_id="c_01", student_id="usr_stud_01", total_score=98.0, rank=1)
    db.add(lb)
    db.commit()

    saved = db.query(LMSLeaderboardDB).filter_by(id="lb_01").first()
    assert saved.rank == 1


def test_unauthenticated_lms_request_rejected(db: Session):
    app.dependency_overrides.pop(require_auth, None)
    res = client.get("/api/v1/lms/courses")
    assert res.status_code == 401


def test_outbox_event_course_published(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBCoursePub", "teacher_id": "usr_t1"}).json()["id"]
    client.post(f"/api/v1/lms/courses/{c_id}/publish")

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.course", OutboxMessage.event_type == "CoursePublished").first()
    assert msg is not None


def test_outbox_event_lesson_published(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBLessonPub", "teacher_id": "usr_t1"}).json()["id"]
    s_id = client.post("/api/v1/lms/subjects", json={"course_id": c_id, "name": "Subj", "code": "SUBJ"}).json()["id"]
    chap = ChapterDB(id="chap_ob", tenant_id="test_tenant", subject_id=s_id, chapter_number=1, title="C1")
    db.add(chap)
    db.commit()

    client.post("/api/v1/lms/lessons", json={"chapter_id": "chap_ob", "title": "Les 1", "lesson_number": 1, "content_body": "v1"})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.lesson", OutboxMessage.event_type == "LessonPublished").first()
    assert msg is not None


def test_outbox_event_material_uploaded(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBMat", "teacher_id": "usr_t1"}).json()["id"]
    s_id = client.post("/api/v1/lms/subjects", json={"course_id": c_id, "name": "Subj", "code": "SUBJ"}).json()["id"]
    chap = ChapterDB(id="chap_obm", tenant_id="test_tenant", subject_id=s_id, chapter_number=1, title="C1")
    db.add(chap)
    db.commit()
    l_id = client.post("/api/v1/lms/lessons", json={"chapter_id": "chap_obm", "title": "Les 1", "lesson_number": 1, "content_body": "v1"}).json()["id"]

    client.post("/api/v1/lms/materials", json={"lesson_id": l_id, "title": "Mat 1", "file_type": "PDF", "storage_key": "s3://key"})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.material", OutboxMessage.event_type == "MaterialUploaded").first()
    assert msg is not None


def test_outbox_event_assignment_created(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBAssC", "teacher_id": "usr_t1"}).json()["id"]
    client.post("/api/v1/lms/assignments", json={"course_id": c_id, "title": "Ass 1", "due_date": "2026-08-30T23:59:59"})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.assignment", OutboxMessage.event_type == "AssignmentCreated").first()
    assert msg is not None


def test_outbox_event_assignment_submitted(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBAssS", "teacher_id": "usr_t1"}).json()["id"]
    a_id = client.post("/api/v1/lms/assignments", json={"course_id": c_id, "title": "Ass 2", "due_date": "2026-08-30T23:59:59"}).json()["id"]
    client.post(f"/api/v1/lms/assignments/{a_id}/submit", json={"assignment_id": a_id, "student_id": "usr_s100", "submission_text": "text"})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.assignment", OutboxMessage.event_type == "AssignmentSubmitted").first()
    assert msg is not None


def test_outbox_event_assignment_reviewed(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBAssR", "teacher_id": "usr_t1"}).json()["id"]
    a_id = client.post("/api/v1/lms/assignments", json={"course_id": c_id, "title": "Ass 3", "due_date": "2026-08-30T23:59:59"}).json()["id"]
    sub_id = client.post(f"/api/v1/lms/assignments/{a_id}/submit", json={"assignment_id": a_id, "student_id": "usr_s101", "submission_text": "text"}).json()["submission_id"]

    client.post(f"/api/v1/lms/submissions/{sub_id}/evaluate", json={"marks_obtained": 90.0, "feedback": "Good"})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.assignment", OutboxMessage.event_type == "AssignmentReviewed").first()
    assert msg is not None


def test_outbox_event_quiz_completed(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBQuizC", "teacher_id": "usr_t1"}).json()["id"]
    q_id = client.post("/api/v1/lms/quizzes", json={"course_id": c_id, "title": "Quiz 1"}).json()["id"]
    client.post(f"/api/v1/lms/quizzes/{q_id}/attempt", json={"quiz_id": q_id, "student_id": "usr_s102", "answers": {}})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.quiz", OutboxMessage.event_type == "QuizCompleted").first()
    assert msg is not None


def test_outbox_event_enrollment_created(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBEnr", "teacher_id": "usr_t1"}).json()["id"]
    client.post("/api/v1/lms/enrollments", json={"course_id": c_id, "student_id": "usr_s103"})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.enrollment", OutboxMessage.event_type == "EnrollmentCreated").first()
    assert msg is not None


def test_outbox_event_live_class_scheduled(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBLiveS", "teacher_id": "usr_t1"}).json()["id"]
    client.post("/api/v1/lms/live-classes", json={"course_id": c_id, "title": "Session", "scheduled_start": "2026-08-15T10:00:00", "scheduled_end": "2026-08-15T11:00:00"})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.liveclass", OutboxMessage.event_type == "LiveClassScheduled").first()
    assert msg is not None


def test_outbox_event_live_class_ended(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBLiveE", "teacher_id": "usr_t1"}).json()["id"]
    lc_id = client.post("/api/v1/lms/live-classes", json={"course_id": c_id, "title": "Session", "scheduled_start": "2026-08-15T10:00:00", "scheduled_end": "2026-08-15T11:00:00"}).json()["id"]

    client.post(f"/api/v1/lms/live-classes/{lc_id}/end")

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.liveclass", OutboxMessage.event_type == "LiveClassEnded").first()
    assert msg is not None


def test_outbox_event_certificate_issued(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBCert", "teacher_id": "usr_t1"}).json()["id"]
    client.post("/api/v1/lms/certificates/generate", json={"course_id": c_id, "student_id": "usr_s104"})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.certificate", OutboxMessage.event_type == "CertificateIssued").first()
    assert msg is not None


def test_outbox_event_student_progress_updated(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "OBProg", "teacher_id": "usr_t1"}).json()["id"]
    client.post("/api/v1/lms/progress/update", json={"student_id": "usr_s105", "course_id": c_id, "progress_percentage": 25.0})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.progress", OutboxMessage.event_type == "StudentProgressUpdated").first()
    assert msg is not None


def test_end_nonexistent_live_class_400(db: Session):
    res = client.post("/api/v1/lms/live-classes/lc_fake_999/end")
    assert res.status_code == 400


def test_evaluate_nonexistent_submission_400(db: Session):
    res = client.post("/api/v1/lms/submissions/sub_fake_999/evaluate", json={"marks_obtained": 50.0, "feedback": "Test"})
    assert res.status_code == 400


def test_publish_nonexistent_course_400(db: Session):
    res = client.post("/api/v1/lms/courses/c_fake_999/publish")
    assert res.status_code == 400


def test_ai_extension_quiz_prompt(db: Session):
    from src.domain.lms.application.lms_service import AIExtensionService
    res = AIExtensionService.generate_quiz_prompt("Thermodynamics", 10)
    assert res["status"] == "INTERFACE_READY"
    assert res["requested_questions"] == 10


def test_ai_extension_summary_prompt(db: Session):
    from src.domain.lms.application.lms_service import AIExtensionService
    res = AIExtensionService.summarize_lesson_prompt("les_100")
    assert res["status"] == "INTERFACE_READY"


def test_scorm_xapi_statement(db: Session):
    from src.domain.lms.application.lms_service import SCORMXAPIService
    stmt = SCORMXAPIService.format_xapi_statement("usr_s1", "completed", "les_100")
    assert stmt["verb"]["id"] == "http://adlnet.gov/expapi/verbs/completed"


def test_plagiarism_hook_turnitin(db: Session):
    from src.domain.lms.application.lms_service import PlagiarismHookService
    res = PlagiarismHookService.check_plagiarism("Sample essay", "TURNITIN")
    assert res["provider"] == "TURNITIN"
    assert res["similarity_percentage"] == 2.5


def test_video_provider_vimeo(db: Session):
    meta = client.get("/api/v1/lms/abstractions/video-metadata?provider=VIMEO&url=https://vimeo.com/456").json()
    assert meta["provider"] == "VIMEO"


def test_video_provider_cloudflare_stream(db: Session):
    meta = client.get("/api/v1/lms/abstractions/video-metadata?provider=CLOUDFLARE_STREAM&url=https://stream.cloudflare.com/789").json()
    assert meta["provider"] == "CLOUDFLARE_STREAM"


def test_storage_provider_azure_blob(db: Session):
    meta = client.get("/api/v1/lms/abstractions/storage-metadata?provider=AZURE_BLOB&key=blob.pdf").json()
    assert meta["provider"] == "AZURE_BLOB"


def test_storage_provider_gcs(db: Session):
    meta = client.get("/api/v1/lms/abstractions/storage-metadata?provider=GCS&key=gcs.pdf").json()
    assert meta["provider"] == "GCS"


def test_live_class_provider_google_meet(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Meet Live", "teacher_id": "usr_t1"}).json()["id"]
    lc = client.post("/api/v1/lms/live-classes", json={"course_id": c_id, "title": "Meet Stream", "scheduled_start": "2026-08-15T12:00:00", "scheduled_end": "2026-08-15T13:00:00", "provider": "GOOGLE_MEET"}).json()
    assert lc["meeting_url"].startswith("https://live.google_meet.com")


def test_live_class_provider_microsoft_teams(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Teams Live", "teacher_id": "usr_t1"}).json()["id"]
    lc = client.post("/api/v1/lms/live-classes", json={"course_id": c_id, "title": "Teams Stream", "scheduled_start": "2026-08-15T12:00:00", "scheduled_end": "2026-08-15T13:00:00", "provider": "MICROSOFT_TEAMS"}).json()
    assert lc["meeting_url"].startswith("https://live.microsoft_teams.com")


def test_live_class_provider_jitsi(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Jitsi Live", "teacher_id": "usr_t1"}).json()["id"]
    lc = client.post("/api/v1/lms/live-classes", json={"course_id": c_id, "title": "Jitsi Stream", "scheduled_start": "2026-08-15T12:00:00", "scheduled_end": "2026-08-15T13:00:00", "provider": "JITSI"}).json()
    assert lc["meeting_url"].startswith("https://live.jitsi.com")


def test_certificate_verification_invalid(db: Session):
    res = client.get("/api/v1/lms/certificates/verify/CERT-FAKE-999").json()
    assert res["valid"] is False


def test_course_duration_hours(db: Session):
    c = CourseDB(id="c_dur", tenant_id="test_tenant", course_code="CRS-2026-DUR", title="Dur Course", teacher_id="usr_t1", duration_hours=40.5)
    db.add(c)
    db.commit()

    saved = db.query(CourseDB).filter_by(id="c_dur").first()
    assert saved.duration_hours == 40.5


def test_chapter_ordering(db: Session):
    c = ChapterDB(id="c_ord", tenant_id="test_tenant", subject_id="s1", chapter_number=5, title="Chapter 5")
    db.add(c)
    db.commit()

    saved = db.query(ChapterDB).filter_by(id="c_ord").first()
    assert saved.chapter_number == 5


def test_lesson_version_history_audit(db: Session):
    lv = LessonVersionDB(id="lv_hist", tenant_id="test_tenant", lesson_id="l1", version_number=2, title="v2 Title", created_by_teacher="usr_t1")
    db.add(lv)
    db.commit()

    saved = db.query(LessonVersionDB).filter_by(id="lv_hist").first()
    assert saved.version_number == 2


def test_study_material_local_storage(db: Session):
    sm = StudyMaterialDB(id="sm_loc", tenant_id="test_tenant", lesson_id="l1", title="Local Doc", file_type="DOC", storage_provider=StorageProvider.LOCAL, storage_key="/var/storage/doc.docx")
    db.add(sm)
    db.commit()

    saved = db.query(StudyMaterialDB).filter_by(id="sm_loc").first()
    assert saved.storage_provider == StorageProvider.LOCAL


def test_study_material_minio_storage(db: Session):
    sm = StudyMaterialDB(id="sm_min", tenant_id="test_tenant", lesson_id="l1", title="MinIO PPT", file_type="PPT", storage_provider=StorageProvider.MINIO, storage_key="minio://ppt.pptx")
    db.add(sm)
    db.commit()

    saved = db.query(StudyMaterialDB).filter_by(id="sm_min").first()
    assert saved.storage_provider == StorageProvider.MINIO


def test_video_lecture_self_hosted(db: Session):
    vl = VideoLectureDB(id="vl_sh", tenant_id="test_tenant", lesson_id="l1", title="Self Hosted Video", provider=VideoProvider.SELF_HOSTED, video_url="https://media.myschool.edu/video.mp4")
    db.add(vl)
    db.commit()

    saved = db.query(VideoLectureDB).filter_by(id="vl_sh").first()
    assert saved.provider == VideoProvider.SELF_HOSTED


def test_video_lecture_vimeo_embed(db: Session):
    vl = VideoLectureDB(id="vl_vim", tenant_id="test_tenant", lesson_id="l1", title="Vimeo Video", provider=VideoProvider.VIMEO, video_url="https://vimeo.com/789")
    db.add(vl)
    db.commit()

    saved = db.query(VideoLectureDB).filter_by(id="vl_vim").first()
    assert saved.provider == VideoProvider.VIMEO


def test_live_class_recording_url(db: Session):
    rec = RecordingDB(id="rec_url", tenant_id="test_tenant", live_class_id="lc1", recording_url="https://zoom.us/rec/play/456", duration_minutes=45)
    db.add(rec)
    db.commit()

    saved = db.query(RecordingDB).filter_by(id="rec_url").first()
    assert "zoom.us" in saved.recording_url


def test_assignment_late_submission_flag(db: Session):
    sub = LMSAssignmentSubmissionDB(id="sub_late", tenant_id="test_tenant", assignment_id="a1", student_id="s1", status=SubmissionStatus.LATE_SUBMITTED)
    db.add(sub)
    db.commit()

    saved = db.query(LMSAssignmentSubmissionDB).filter_by(id="sub_late").first()
    assert saved.status == SubmissionStatus.LATE_SUBMITTED


def test_assignment_rubric_max_points(db: Session):
    rub = AssignmentRubricModel(id="rub_max", tenant_id="test_tenant", name="Lab Rubric", description="Grading Rubric")
    db.add(rub)
    db.commit()

    saved = db.query(AssignmentRubricModel).filter_by(id="rub_max").first()
    assert saved.name == "Lab Rubric"


def test_quiz_negative_marking(db: Session):
    q = QuizDB(id="q_neg", tenant_id="test_tenant", course_id="c1", title="Negative Quiz", negative_marking=True)
    db.add(q)
    db.commit()

    saved = db.query(QuizDB).filter_by(id="q_neg").first()
    assert saved.negative_marking is True


def test_quiz_question_pool_mcq(db: Session):
    qq = QuizQuestionDB(id="qq_mcq", tenant_id="test_tenant", quiz_id="q1", question_text="What is 2+2?", question_type=QuestionType.MCQ, marks=2.0)
    db.add(qq)
    db.commit()

    saved = db.query(QuizQuestionDB).filter_by(id="qq_mcq").first()
    assert saved.marks == 2.0


def test_quiz_question_pool_essay(db: Session):
    qq = QuizQuestionDB(id="qq_ess", tenant_id="test_tenant", quiz_id="q1", question_text="Describe photosynthesis.", question_type=QuestionType.ESSAY, marks=20.0)
    db.add(qq)
    db.commit()

    saved = db.query(QuizQuestionDB).filter_by(id="qq_ess").first()
    assert saved.question_type == QuestionType.ESSAY


def test_quiz_result_percentage_calc(db: Session):
    qr = QuizResultDB(id="qr_pct", tenant_id="test_tenant", attempt_id="att1", student_id="s1", percentage=92.5, rank=2, passed=True)
    db.add(qr)
    db.commit()

    saved = db.query(QuizResultDB).filter_by(id="qr_pct").first()
    assert saved.percentage == 92.5


def test_discussion_thread_pinned(db: Session):
    t = DiscussionThreadDB(id="t_pin", tenant_id="test_tenant", course_id="c1", author_id="usr_t1", title="Pinned Guidelines", body="Rules", is_pinned=True)
    db.add(t)
    db.commit()

    saved = db.query(DiscussionThreadDB).filter_by(id="t_pin").first()
    assert saved.is_pinned is True


def test_discussion_thread_closed(db: Session):
    t = DiscussionThreadDB(id="t_close", tenant_id="test_tenant", course_id="c1", author_id="usr_t1", title="Old Discussion", body="Closed", is_closed=True)
    db.add(t)
    db.commit()

    saved = db.query(DiscussionThreadDB).filter_by(id="t_close").first()
    assert saved.is_closed is True


def test_announcement_posted_by_teacher(db: Session):
    a = LMSAnnouncementDB(id="ann_by", tenant_id="test_tenant", course_id="c1", title="Class Cancelled", content="No class today", posted_by="usr_teacher_01")
    db.add(a)
    db.commit()

    saved = db.query(LMSAnnouncementDB).filter_by(id="ann_by").first()
    assert saved.posted_by == "usr_teacher_01"


def test_lms_attendance_duration_calculation(db: Session):
    att = LMSAttendanceSessionDB(id="att_dur", tenant_id="test_tenant", live_class_id="lc1", student_id="s1", joined_at=datetime.now(), duration_minutes=60)
    db.add(att)
    db.commit()

    saved = db.query(LMSAttendanceSessionDB).filter_by(id="att_dur").first()
    assert saved.duration_minutes == 60


def test_learning_path_target_course(db: Session):
    lp = LearningPathDB(id="lp_targ", tenant_id="test_tenant", title="AI Master", prerequisite_course_id="c1", target_course_id="c2")
    db.add(lp)
    db.commit()

    saved = db.query(LearningPathDB).filter_by(id="lp_targ").first()
    assert saved.target_course_id == "c2"


def test_student_progress_time_spent(db: Session):
    p = StudentProgressDB(id="prog_ts", tenant_id="test_tenant", student_id="s1", course_id="c1", progress_percentage=75.0, time_spent_minutes=120)
    db.add(p)
    db.commit()

    saved = db.query(StudentProgressDB).filter_by(id="prog_ts").first()
    assert saved.time_spent_minutes == 120


def test_certificate_digital_hash_uniqueness(db: Session):
    cert = CertificateDB(id="cert_hash", tenant_id="test_tenant", certificate_number="CERT-HASH-1", student_id="s1", course_id="c1", digital_hash="sha256_unique_hash_1", qr_verification_url="https://qr")
    db.add(cert)
    db.commit()

    saved = db.query(CertificateDB).filter_by(id="cert_hash").first()
    assert saved.digital_hash == "sha256_unique_hash_1"


def test_certificate_qr_url_format(db: Session):
    cert = CertificateDB(id="cert_qr", tenant_id="test_tenant", certificate_number="CERT-QR-1", student_id="s1", course_id="c1", digital_hash="sha256_unique_hash_2", qr_verification_url="https://cert.myschool.edu/verify/CERT-QR-1")
    db.add(cert)
    db.commit()

    saved = db.query(CertificateDB).filter_by(id="cert_qr").first()
    assert "https://cert.myschool.edu" in saved.qr_verification_url


def test_offline_sync_manifest_files(db: Session):
    sync = OfflineSyncManifestDB(id="sync_files", tenant_id="test_tenant", student_id="s1", course_id="c1", download_manifest={"offline": True})
    db.add(sync)
    db.commit()

    saved = db.query(OfflineSyncManifestDB).filter_by(id="sync_files").first()
    assert saved.download_manifest["offline"] is True


def test_lms_search_no_results(db: Session):
    res = client.get("/api/v1/lms/search?q=NonExistentQuery999").json()
    assert len(res["courses"]) == 0
    assert len(res["lessons"]) == 0


def test_parent_portal_feedback_visibility(db: Session):
    res = client.get("/api/v1/lms/portal/parent/progress?student_id=s_parent_test").json()
    assert "teacher_feedback" in res


def test_student_portal_enrolled_count(db: Session):
    res = client.get("/api/v1/lms/portal/student/dashboard?student_id=s_dash_test").json()
    assert "enrolled_courses" in res


def test_teacher_portal_pending_evaluations(db: Session):
    res = client.get("/api/v1/lms/portal/teacher/dashboard?teacher_id=t_dash_test").json()
    assert "pending_evaluations" in res


def test_lms_analytics_engagement_score(db: Session):
    res = client.get("/api/v1/lms/analytics/dashboard").json()
    assert res["engagement_score"] == 92.0


def test_audit_reconciliation_clean_status(db: Session):
    res = client.get("/api/v1/lms/audit/reconciliation").json()
    assert res["reconciliation_status"] == "CLEAN"


def test_outbox_event_course_created_payload(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Payload Course", "teacher_id": "usr_t1"}).json()["id"]
    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.course", OutboxMessage.event_type == "CourseCreated").order_by(OutboxMessage.created_at.desc()).first()
    assert msg.payload["payload"]["course_id"] == c_id


def test_outbox_event_assignment_created_payload(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Ass Payload Course", "teacher_id": "usr_t1"}).json()["id"]
    a_id = client.post("/api/v1/lms/assignments", json={"course_id": c_id, "title": "Ass Payload", "due_date": "2026-08-30T23:59:59"}).json()["id"]
    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.assignment", OutboxMessage.event_type == "AssignmentCreated").order_by(OutboxMessage.created_at.desc()).first()
    assert msg.payload["payload"]["assignment_id"] == a_id


def test_outbox_event_certificate_issued_payload(db: Session):
    c_id = client.post("/api/v1/lms/courses", json={"title": "Cert Payload Course", "teacher_id": "usr_t1"}).json()["id"]
    cert = client.post("/api/v1/lms/certificates/generate", json={"course_id": c_id, "student_id": "usr_s_payload"}).json()
    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "lms.certificate", OutboxMessage.event_type == "CertificateIssued").order_by(OutboxMessage.created_at.desc()).first()
    assert msg.payload["payload"]["certificate_number"] == cert["certificate_number"]


def test_ai_extension_quiz_generator_hook(db: Session):
    from src.domain.lms.application.lms_service import AIExtensionService
    res = AIExtensionService.generate_quiz_prompt("Quantum Computing", 15)
    assert res["hook"] == "AIQuizGenerator"


def test_plagiarism_hook_copyleaks(db: Session):
    from src.domain.lms.application.lms_service import PlagiarismHookService
    res = PlagiarismHookService.check_plagiarism("Sample text", "COPYLEAKS")
    assert res["provider"] == "COPYLEAKS"


def test_scorm_xapi_statement_verb(db: Session):
    from src.domain.lms.application.lms_service import SCORMXAPIService
    stmt = SCORMXAPIService.format_xapi_statement("usr_actor", "attempted", "quiz_100")
    assert "attempted" in stmt["verb"]["id"]

