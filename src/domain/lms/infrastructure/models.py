"""
Phase 3.3 — Milestone 14: Learning Management System (LMS) & Digital Classroom Engine
SQLAlchemy Domain Models (all inheriting BaseEntity for Multi-Tenant RLS, OCC, Soft Delete, Audit)
"""

import uuid
from datetime import datetime, date, time, UTC
from enum import Enum as PyEnum
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    Date, DateTime, Time as SQLTime, Enum as SQLEnum, ForeignKey, JSON, Text, Numeric
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base, BaseEntity


# ── M14 ENUMS ─────────────────────────────────────────────────────────────────

class CourseStatus(str, PyEnum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    ARCHIVED = "ARCHIVED"


class StorageProvider(str, PyEnum):
    LOCAL = "LOCAL"
    S3 = "S3"
    AZURE_BLOB = "AZURE_BLOB"
    GCS = "GCS"
    MINIO = "MINIO"


class VideoProvider(str, PyEnum):
    YOUTUBE = "YOUTUBE"
    VIMEO = "VIMEO"
    BUNNY_CDN = "BUNNY_CDN"
    CLOUDFLARE_STREAM = "CLOUDFLARE_STREAM"
    AWS_MEDIACONVERT = "AWS_MEDIACONVERT"
    SELF_HOSTED = "SELF_HOSTED"


class LiveClassProvider(str, PyEnum):
    ZOOM = "ZOOM"
    GOOGLE_MEET = "GOOGLE_MEET"
    MICROSOFT_TEAMS = "MICROSOFT_TEAMS"
    AGORA = "AGORA"
    JITSI = "JITSI"


class QuestionType(str, PyEnum):
    MCQ = "MCQ"
    TRUE_FALSE = "TRUE_FALSE"
    FILL_BLANK = "FILL_BLANK"
    SHORT_ANSWER = "SHORT_ANSWER"
    ESSAY = "ESSAY"


class QuizStatus(str, PyEnum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    CLOSED = "CLOSED"


class AssignmentStatus(str, PyEnum):
    DRAFT = "DRAFT"
    PUBLISHED = "PUBLISHED"
    CLOSED = "CLOSED"


class SubmissionStatus(str, PyEnum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    LATE_SUBMITTED = "LATE_SUBMITTED"
    REVIEWED = "REVIEWED"


# ── LEGACY LMS MODELS (Preserved for 100% Backward Compatibility) ───────────

class CourseworkModel(Base):
    __tablename__ = "lms_coursework"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    subject_id = Column(String, nullable=False)
    class_id = Column(String, nullable=False)
    section_id = Column(String, nullable=False)
    teacher_id = Column(String, nullable=False)
    max_marks = Column(Float, nullable=False, default=100.0)
    due_date = Column(DateTime, nullable=False)


class AssignmentRubricModel(Base):
    __tablename__ = "lms_rubrics"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)


class RubricCriterionModel(Base):
    __tablename__ = "lms_rubric_criteria"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    rubric_id = Column(String, ForeignKey("lms_rubrics.id"), nullable=False, index=True)
    criterion_name = Column(String, nullable=False)
    max_points = Column(Float, nullable=False)


class SubmissionModel(Base):
    __tablename__ = "lms_submissions"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    coursework_id = Column(String, ForeignKey("lms_coursework.id"), nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    version = Column(Integer, nullable=False, default=1)
    text_content = Column(Text, nullable=True)


class SubmissionVersionModel(Base):
    __tablename__ = "lms_submission_versions"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    submission_id = Column(String, ForeignKey("lms_submissions.id"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    text_content = Column(Text, nullable=True)


class SubmissionCriterionScoreModel(Base):
    __tablename__ = "lms_submission_criterion_scores"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    submission_id = Column(String, ForeignKey("lms_submissions.id"), nullable=False, index=True)
    criterion_id = Column(String, ForeignKey("lms_rubric_criteria.id"), nullable=False, index=True)
    score = Column(Float, nullable=False)


class SubmissionAttachmentModel(Base):
    __tablename__ = "lms_submission_attachments"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    submission_id = Column(String, ForeignKey("lms_submissions.id"), nullable=False, index=True)
    file_name = Column(String, nullable=False)
    storage_key = Column(String, nullable=False)


class TeacherFeedbackModel(Base):
    __tablename__ = "lms_teacher_feedbacks"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    submission_id = Column(String, ForeignKey("lms_submissions.id"), nullable=False, index=True)
    teacher_id = Column(String, nullable=False, index=True)
    marks_obtained = Column(Float, nullable=False)
    feedback_text = Column(Text, nullable=True)


class ResubmissionPolicyModel(Base):
    __tablename__ = "lms_resubmission_policies"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    coursework_id = Column(String, ForeignKey("lms_coursework.id"), nullable=False, index=True)
    max_attempts = Column(Integer, nullable=False, default=1)


class LMSParentVisibilityConfigModel(Base):
    __tablename__ = "lms_parent_visibility_configs"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    show_draft_grades = Column(Boolean, nullable=False, default=False)


class LearningAnalyticsModel(Base):
    __tablename__ = "lms_learning_analytics"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    subject_id = Column(String, nullable=False, index=True)
    total_assigned = Column(Integer, nullable=False, default=0)


class LMSAuditModel(Base):
    __tablename__ = "lms_audits"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    event_type = Column(String, nullable=False)
    user_id = Column(String, nullable=False)


# ── M14 NEW LMS DOMAIN ENTITIES (Inheriting BaseEntity) ──────────────────────

class CourseCategoryDB(BaseEntity):
    """Course category master hierarchy."""
    __tablename__ = "lms_categories_v2"

    name = Column(String(150), nullable=False, index=True)
    code = Column(String(50), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)


class CourseDB(BaseEntity):
    """Master course entity with gap-safe course code."""
    __tablename__ = "lms_courses_v2"

    course_code = Column(String(100), nullable=False, unique=True, index=True)
    title = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)
    category_id = Column(String, ForeignKey("lms_categories_v2.id"), nullable=True, index=True)
    teacher_id = Column(String(100), nullable=False, index=True)
    status = Column(SQLEnum(CourseStatus), default=CourseStatus.DRAFT, nullable=False)
    thumbnail_key = Column(String(255), nullable=True)
    duration_hours = Column(Float, default=0.0, nullable=False)


class CourseEnrollmentDB(BaseEntity):
    """Student course enrollment record."""
    __tablename__ = "lms_enrollments_v2"

    course_id = Column(String, ForeignKey("lms_courses_v2.id"), nullable=False, index=True)
    student_id = Column(String(100), nullable=False, index=True)
    enrolled_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    completion_status = Column(String(50), default="IN_PROGRESS", nullable=False)
    completion_percentage = Column(Float, default=0.0, nullable=False)


class LMSSubjectDB(BaseEntity):
    """LMS subject aggregate."""
    __tablename__ = "lms_subjects_v2"

    course_id = Column(String, ForeignKey("lms_courses_v2.id"), nullable=False, index=True)
    name = Column(String(150), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)


class SyllabusDB(BaseEntity):
    """Syllabus structure."""
    __tablename__ = "lms_syllabi_v2"

    subject_id = Column(String, ForeignKey("lms_subjects_v2.id"), nullable=False, index=True)
    title = Column(String(150), nullable=False)
    objectives = Column(Text, nullable=True)


class ChapterDB(BaseEntity):
    """Chapter structure under subject."""
    __tablename__ = "lms_chapters_v2"

    subject_id = Column(String, ForeignKey("lms_subjects_v2.id"), nullable=False, index=True)
    chapter_number = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)


class LessonDB(BaseEntity):
    """Lesson aggregate."""
    __tablename__ = "lms_lessons_v2"

    chapter_id = Column(String, ForeignKey("lms_chapters_v2.id"), nullable=False, index=True)
    lesson_number = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False, index=True)
    current_version = Column(Integer, default=1, nullable=False)
    is_published = Column(Boolean, default=False, nullable=False)
    scorm_package_key = Column(String(255), nullable=True)


class LessonVersionDB(BaseEntity):
    """Immutable append-only lesson content version history."""
    __tablename__ = "lms_lesson_versions_v2"

    lesson_id = Column(String, ForeignKey("lms_lessons_v2.id"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    title = Column(String(200), nullable=False)
    content_body = Column(Text, nullable=True)
    created_by_teacher = Column(String(100), nullable=False)


class LessonContentDB(BaseEntity):
    """Rich content blocks inside lessons."""
    __tablename__ = "lms_lesson_contents_v2"

    lesson_id = Column(String, ForeignKey("lms_lessons_v2.id"), nullable=False, index=True)
    content_type = Column(String(50), nullable=False) # TEXT, VIDEO, AUDIO, SCORM, PDF
    body = Column(Text, nullable=True)


class StudyMaterialDB(BaseEntity):
    """Study material master entity."""
    __tablename__ = "lms_study_materials_v2"

    lesson_id = Column(String, ForeignKey("lms_lessons_v2.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    file_type = Column(String(50), nullable=False) # PDF, DOC, PPT, ZIP, IMAGE, URL
    storage_provider = Column(SQLEnum(StorageProvider), default=StorageProvider.S3, nullable=False)
    storage_key = Column(String(255), nullable=False)


class LMSAttachmentDB(BaseEntity):
    """Storage-abstracted attachment entity."""
    __tablename__ = "lms_attachments_v2"

    entity_type = Column(String(50), nullable=False, index=True) # LESSON, ASSIGNMENT, QUIZ
    entity_id = Column(String, nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    mime_type = Column(String(100), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    storage_provider = Column(SQLEnum(StorageProvider), default=StorageProvider.S3, nullable=False)
    storage_key = Column(String(255), nullable=False)


class VideoLectureDB(BaseEntity):
    """Video lecture with provider abstraction."""
    __tablename__ = "lms_video_lectures_v2"

    lesson_id = Column(String, ForeignKey("lms_lessons_v2.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    provider = Column(SQLEnum(VideoProvider), default=VideoProvider.YOUTUBE, nullable=False)
    video_url = Column(String(500), nullable=False)
    duration_seconds = Column(Integer, default=0, nullable=False)


class LiveClassDB(BaseEntity):
    """Scheduled live online classroom session."""
    __tablename__ = "lms_live_classes_v2"

    course_id = Column(String, ForeignKey("lms_courses_v2.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    provider = Column(SQLEnum(LiveClassProvider), default=LiveClassProvider.ZOOM, nullable=False)
    meeting_url = Column(String(500), nullable=False)
    scheduled_start = Column(DateTime, nullable=False)
    scheduled_end = Column(DateTime, nullable=False)
    status = Column(String(50), default="SCHEDULED", nullable=False) # SCHEDULED, LIVE, ENDED
    teacher_id = Column(String(100), nullable=False)


class RecordingDB(BaseEntity):
    """Recorded live class session playback."""
    __tablename__ = "lms_recordings_v2"

    live_class_id = Column(String, ForeignKey("lms_live_classes_v2.id"), nullable=False, index=True)
    recording_url = Column(String(500), nullable=False)
    duration_minutes = Column(Integer, default=0, nullable=False)


class LMSAssignmentDB(BaseEntity):
    """LMS Assignment aggregate."""
    __tablename__ = "lms_assignments_v2"

    course_id = Column(String, ForeignKey("lms_courses_v2.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False, index=True)
    instructions = Column(Text, nullable=True)
    total_marks = Column(Float, default=100.0, nullable=False)
    due_date = Column(DateTime, nullable=False)
    status = Column(SQLEnum(AssignmentStatus), default=AssignmentStatus.DRAFT, nullable=False)


class LMSAssignmentSubmissionDB(BaseEntity):
    """Assignment submission by student."""
    __tablename__ = "lms_assignment_submissions_v2"

    assignment_id = Column(String, ForeignKey("lms_assignments_v2.id"), nullable=False, index=True)
    student_id = Column(String(100), nullable=False, index=True)
    submission_text = Column(Text, nullable=True)
    attachment_key = Column(String(255), nullable=True)
    submitted_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    status = Column(SQLEnum(SubmissionStatus), default=SubmissionStatus.SUBMITTED, nullable=False)
    plagiarism_score = Column(Float, nullable=True)


class LMSAssignmentEvaluationDB(BaseEntity):
    """Assignment grading & evaluation."""
    __tablename__ = "lms_assignment_evaluations_v2"

    submission_id = Column(String, ForeignKey("lms_assignment_submissions_v2.id"), nullable=False, index=True)
    evaluator_id = Column(String(100), nullable=False)
    marks_obtained = Column(Float, nullable=False)
    feedback = Column(Text, nullable=True)
    evaluated_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


class QuestionBankDB(BaseEntity):
    """Central question repository for quizzes."""
    __tablename__ = "lms_question_banks_v2"

    subject_id = Column(String, nullable=False, index=True)
    topic = Column(String(100), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    question_type = Column(SQLEnum(QuestionType), default=QuestionType.MCQ, nullable=False)


class QuizDB(BaseEntity):
    """Quiz master record."""
    __tablename__ = "lms_quizzes_v2"

    course_id = Column(String, ForeignKey("lms_courses_v2.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False, index=True)
    time_limit_minutes = Column(Integer, default=30, nullable=False)
    total_marks = Column(Float, default=100.0, nullable=False)
    negative_marking = Column(Boolean, default=False, nullable=False)
    status = Column(SQLEnum(QuizStatus), default=QuizStatus.DRAFT, nullable=False)


class QuizQuestionDB(BaseEntity):
    """Individual question inside quiz."""
    __tablename__ = "lms_quiz_questions_v2"

    quiz_id = Column(String, ForeignKey("lms_quizzes_v2.id"), nullable=False, index=True)
    question_text = Column(Text, nullable=False)
    question_type = Column(SQLEnum(QuestionType), default=QuestionType.MCQ, nullable=False)
    marks = Column(Float, default=5.0, nullable=False)


class QuizOptionDB(BaseEntity):
    """Multiple choice options for quiz questions."""
    __tablename__ = "lms_quiz_options_v2"

    question_id = Column(String, ForeignKey("lms_quiz_questions_v2.id"), nullable=False, index=True)
    option_text = Column(String(300), nullable=False)
    is_correct = Column(Boolean, default=False, nullable=False)


class QuizAttemptDB(BaseEntity):
    """Immutable quiz attempt by student."""
    __tablename__ = "lms_quiz_attempts_v2"

    quiz_id = Column(String, ForeignKey("lms_quizzes_v2.id"), nullable=False, index=True)
    student_id = Column(String(100), nullable=False, index=True)
    started_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    submitted_at = Column(DateTime, nullable=True)
    score_obtained = Column(Float, default=0.0, nullable=False)
    is_completed = Column(Boolean, default=False, nullable=False)


class QuizResultDB(BaseEntity):
    """Evaluated quiz result."""
    __tablename__ = "lms_quiz_results_v2"

    attempt_id = Column(String, ForeignKey("lms_quiz_attempts_v2.id"), nullable=False, index=True)
    student_id = Column(String(100), nullable=False, index=True)
    percentage = Column(Float, nullable=False)
    rank = Column(Integer, nullable=True)
    passed = Column(Boolean, default=True, nullable=False)


class DiscussionThreadDB(BaseEntity):
    """Forum discussion thread."""
    __tablename__ = "lms_discussion_threads_v2"

    course_id = Column(String, ForeignKey("lms_courses_v2.id"), nullable=False, index=True)
    author_id = Column(String(100), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    is_pinned = Column(Boolean, default=False, nullable=False)
    is_closed = Column(Boolean, default=False, nullable=False)


class DiscussionReplyDB(BaseEntity):
    """Reply to discussion thread."""
    __tablename__ = "lms_discussion_replies_v2"

    thread_id = Column(String, ForeignKey("lms_discussion_threads_v2.id"), nullable=False, index=True)
    author_id = Column(String(100), nullable=False)
    body = Column(Text, nullable=False)


class LMSAnnouncementDB(BaseEntity):
    """Course broadcast announcement."""
    __tablename__ = "lms_announcements_v2"

    course_id = Column(String, ForeignKey("lms_courses_v2.id"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    posted_by = Column(String(100), nullable=False)


class LMSAttendanceSessionDB(BaseEntity):
    """Live class attendance session log."""
    __tablename__ = "lms_attendance_sessions_v2"

    live_class_id = Column(String, ForeignKey("lms_live_classes_v2.id"), nullable=False, index=True)
    student_id = Column(String(100), nullable=False, index=True)
    joined_at = Column(DateTime, nullable=False)
    left_at = Column(DateTime, nullable=True)
    duration_minutes = Column(Integer, default=0, nullable=False)


class LearningPathDB(BaseEntity):
    """Structured learning path sequence."""
    __tablename__ = "lms_learning_paths_v2"

    title = Column(String(200), nullable=False)
    prerequisite_course_id = Column(String, nullable=True, index=True)
    target_course_id = Column(String, ForeignKey("lms_courses_v2.id"), nullable=False, index=True)
    unlock_rule = Column(String(100), default="COMPLETE_PREREQUISITE", nullable=False)


class StudentProgressDB(BaseEntity):
    """Append-only student learning progress log."""
    __tablename__ = "lms_student_progress_v2"

    student_id = Column(String(100), nullable=False, index=True)
    course_id = Column(String, ForeignKey("lms_courses_v2.id"), nullable=False, index=True)
    lesson_id = Column(String, nullable=True, index=True)
    progress_percentage = Column(Float, default=0.0, nullable=False)
    time_spent_minutes = Column(Integer, default=0, nullable=False)
    last_activity_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


class CertificateTemplateDB(BaseEntity):
    """Certificate visual template layout."""
    __tablename__ = "lms_certificate_templates_v2"

    title = Column(String(150), nullable=False)
    html_template = Column(Text, nullable=False)


class CertificateDB(BaseEntity):
    """Immutable issued completion certificate with SHA-256 digital hash & QR code verification URL."""
    __tablename__ = "lms_certificates_v2"

    certificate_number = Column(String(100), nullable=False, unique=True, index=True)
    student_id = Column(String(100), nullable=False, index=True)
    course_id = Column(String, ForeignKey("lms_courses_v2.id"), nullable=False, index=True)
    issued_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    digital_hash = Column(String(255), nullable=False, unique=True, index=True)
    qr_verification_url = Column(String(500), nullable=False)


class LMSAuditLogDB(BaseEntity):
    """Immutable audit trail for LMS operations."""
    __tablename__ = "lms_audit_logs_v2"

    action = Column(String(100), nullable=False, index=True)
    entity_name = Column(String(100), nullable=False)
    entity_id = Column(String, nullable=False)
    performed_by = Column(String(100), nullable=False)
    details = Column(JSON, nullable=True)


class LMSSettingsDB(BaseEntity):
    """Tenant-level LMS configuration settings."""
    __tablename__ = "lms_settings_v2"

    auto_course_code_prefix = Column(String(20), default="CRS-2026-", nullable=False)
    next_course_sequence = Column(Integer, default=1001, nullable=False)
    ai_features_enabled = Column(Boolean, default=True, nullable=False)


class LMSLeaderboardDB(BaseEntity):
    """Student leaderboard ranking cache."""
    __tablename__ = "lms_leaderboards_v2"

    course_id = Column(String, ForeignKey("lms_courses_v2.id"), nullable=False, index=True)
    student_id = Column(String(100), nullable=False, index=True)
    total_score = Column(Float, default=0.0, nullable=False)
    rank = Column(Integer, nullable=False)


class OfflineSyncManifestDB(BaseEntity):
    """Offline learning download & synchronization state manifest."""
    __tablename__ = "lms_offline_syncs_v2"

    student_id = Column(String(100), nullable=False, index=True)
    course_id = Column(String, ForeignKey("lms_courses_v2.id"), nullable=False, index=True)
    download_manifest = Column(JSON, nullable=False)
    last_synced_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
