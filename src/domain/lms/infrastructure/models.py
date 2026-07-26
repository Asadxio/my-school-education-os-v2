import uuid
from datetime import datetime, date
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    Date, DateTime, Enum as SQLEnum, ForeignKey, JSON, Text,
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base
from src.shared.domain.enums import (
    CourseworkType, CourseworkStatus, SubmissionStatus,
    GradebookSyncStatus, AcademicRiskLevel, VirusScanStatus,
)


# ─────────────────────────────────────────────────────────────
# 1. CourseworkModel (CTO #1, #6)
# ─────────────────────────────────────────────────────────────
class CourseworkModel(Base):
    """Homework, assignments, projects, quizzes, and coursework items."""
    __tablename__ = "lms_coursework"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    coursework_type = Column(SQLEnum(CourseworkType), nullable=False, default=CourseworkType.HOMEWORK)
    subject_id = Column(String, nullable=False)
    class_id = Column(String, nullable=False)
    section_id = Column(String, nullable=False)
    teacher_id = Column(String, nullable=False)
    max_marks = Column(Float, nullable=False, default=100.0)
    pass_marks = Column(Float, nullable=True)
    due_date = Column(DateTime, nullable=False)
    status = Column(SQLEnum(CourseworkStatus), nullable=False, default=CourseworkStatus.DRAFT)
    rubric_id = Column(String, ForeignKey("lms_rubrics.id"), nullable=True)
    sync_to_gradebook = Column(Boolean, nullable=False, default=False)
    gradebook_sync_status = Column(SQLEnum(GradebookSyncStatus), nullable=False, default=GradebookSyncStatus.PENDING)
    last_sync_at = Column(DateTime, nullable=True)
    sync_error = Column(Text, nullable=True)

    rubric = relationship("AssignmentRubricModel", back_populates="coursework_list", lazy="joined")
    submissions = relationship("SubmissionModel", back_populates="coursework",
                               cascade="all, delete-orphan", lazy="select")
    resubmission_policy = relationship("ResubmissionPolicyModel", back_populates="coursework",
                                       uselist=False, cascade="all, delete-orphan", lazy="joined")


# ─────────────────────────────────────────────────────────────
# 2. AssignmentRubricModel & 3. RubricCriterionModel (CTO #2)
# ─────────────────────────────────────────────────────────────
class AssignmentRubricModel(Base):
    """Structured grading rubrics with weighted criteria for objective grading."""
    __tablename__ = "lms_rubrics"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    total_points = Column(Float, nullable=False, default=100.0)

    criteria = relationship("RubricCriterionModel", back_populates="rubric",
                            cascade="all, delete-orphan", lazy="joined")
    coursework_list = relationship("CourseworkModel", back_populates="rubric", lazy="select")


class RubricCriterionModel(Base):
    """Individual criterion within a grading rubric."""
    __tablename__ = "lms_rubric_criteria"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    rubric_id = Column(String, ForeignKey("lms_rubrics.id"), nullable=False, index=True)
    criterion_name = Column(String, nullable=False)   # e.g. "Clarity", "Grammar", "Research"
    max_points = Column(Float, nullable=False)
    weightage_percent = Column(Float, nullable=True)

    rubric = relationship("AssignmentRubricModel", back_populates="criteria")


# ─────────────────────────────────────────────────────────────
# 4. SubmissionModel, 5. VersionModel & 6. ScoreModel (CTO #2, #3, #4, #12)
# ─────────────────────────────────────────────────────────────
class SubmissionModel(Base):
    """Student submission record supporting grace period semantics, plagiarism metadata, and versioning."""
    __tablename__ = "lms_submissions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    coursework_id = Column(String, ForeignKey("lms_coursework.id"), nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    version = Column(Integer, nullable=False, default=1)
    submission_status = Column(SQLEnum(SubmissionStatus), nullable=False, default=SubmissionStatus.DRAFT)
    submitted_at = Column(DateTime, nullable=True)
    text_content = Column(Text, nullable=True)
    plagiarism_hash = Column(String, nullable=True)           # SHA-256 fingerprint
    plagiarism_provider = Column(String, nullable=True)       # TURNITIN, COPYLEAKS, MOCK
    plagiarism_score = Column(Float, nullable=True)          # 0-100 similarity score
    plagiarism_checked_at = Column(DateTime, nullable=True)
    is_late = Column(Boolean, nullable=False, default=False)
    grace_period_applied = Column(Boolean, nullable=False, default=False)  # CTO #12: SUBMITTED + grace flag

    coursework = relationship("CourseworkModel", back_populates="submissions")
    versions = relationship("SubmissionVersionModel", back_populates="submission",
                            cascade="all, delete-orphan", lazy="select")
    criterion_scores = relationship("SubmissionCriterionScoreModel", back_populates="submission",
                                    cascade="all, delete-orphan", lazy="joined")
    attachments = relationship("SubmissionAttachmentModel", back_populates="submission",
                               cascade="all, delete-orphan", lazy="joined")
    feedbacks = relationship("TeacherFeedbackModel", back_populates="submission",
                             cascade="all, delete-orphan", lazy="select")


class SubmissionVersionModel(Base):
    """Immutable submission version history preserving every resubmission (CTO #3)."""
    __tablename__ = "lms_submission_versions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    submission_id = Column(String, ForeignKey("lms_submissions.id"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    text_content = Column(Text, nullable=True)
    plagiarism_hash = Column(String, nullable=True)
    submitted_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    submission = relationship("SubmissionModel", back_populates="versions")


class SubmissionCriterionScoreModel(Base):
    """Normalized rubric criterion scores assigned during grading (CTO #2)."""
    __tablename__ = "lms_submission_criterion_scores"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    submission_id = Column(String, ForeignKey("lms_submissions.id"), nullable=False, index=True)
    criterion_id = Column(String, ForeignKey("lms_rubric_criteria.id"), nullable=False, index=True)
    score = Column(Float, nullable=False)
    remarks = Column(Text, nullable=True)

    submission = relationship("SubmissionModel", back_populates="criterion_scores")


# ─────────────────────────────────────────────────────────────
# 7. SubmissionAttachmentModel (CTO #5 — file validation)
# ─────────────────────────────────────────────────────────────
class SubmissionAttachmentModel(Base):
    """Normalized file attachments for student submissions with checksum & virus scan (CTO #5)."""
    __tablename__ = "lms_submission_attachments"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    submission_id = Column(String, ForeignKey("lms_submissions.id"), nullable=False, index=True)
    file_name = Column(String, nullable=False)
    extension = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    storage_key = Column(String, nullable=False)
    checksum = Column(String, nullable=True)                  # SHA-256 file checksum
    virus_scan_status = Column(SQLEnum(VirusScanStatus), nullable=False, default=VirusScanStatus.CLEAN)
    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    submission = relationship("SubmissionModel", back_populates="attachments")


# ─────────────────────────────────────────────────────────────
# 8. TeacherFeedbackModel (CTO #7 — separate feedback entity)
# ─────────────────────────────────────────────────────────────
class TeacherFeedbackModel(Base):
    """Dedicated feedback entity supporting text, rubric comments, attachment URLs (CTO #7)."""
    __tablename__ = "lms_teacher_feedbacks"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    submission_id = Column(String, ForeignKey("lms_submissions.id"), nullable=False, index=True)
    teacher_id = Column(String, nullable=False, index=True)
    marks_obtained = Column(Float, nullable=False)
    letter_grade = Column(String, nullable=True)
    feedback_text = Column(Text, nullable=True)
    attachment_url = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    submission = relationship("SubmissionModel", back_populates="feedbacks")


# ─────────────────────────────────────────────────────────────
# 9. ResubmissionPolicyModel
# ─────────────────────────────────────────────────────────────
class ResubmissionPolicyModel(Base):
    """Configurable resubmission rules per coursework."""
    __tablename__ = "lms_resubmission_policies"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    coursework_id = Column(String, ForeignKey("lms_coursework.id"), nullable=False, index=True)
    max_attempts = Column(Integer, nullable=False, default=1)
    allow_late = Column(Boolean, nullable=False, default=True)
    late_penalty_percent = Column(Float, nullable=False, default=10.0)
    grace_period_minutes = Column(Integer, nullable=False, default=15)

    coursework = relationship("CourseworkModel", back_populates="resubmission_policy")


# ─────────────────────────────────────────────────────────────
# 10. LMSParentVisibilityConfigModel (CTO #14)
# ─────────────────────────────────────────────────────────────
class LMSParentVisibilityConfigModel(Base):
    """Tenant configuration for parent visibility into draft grades, feedback, rubrics (CTO #14)."""
    __tablename__ = "lms_parent_visibility_configs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    show_draft_grades = Column(Boolean, nullable=False, default=False)
    show_teacher_feedback = Column(Boolean, nullable=False, default=True)
    show_rubric_breakdown = Column(Boolean, nullable=False, default=True)
    show_plagiarism_score = Column(Boolean, nullable=False, default=False)


# ─────────────────────────────────────────────────────────────
# 11. LearningAnalyticsModel (CTO #8, #9)
# ─────────────────────────────────────────────────────────────
class LearningAnalyticsModel(Base):
    """Aggregated student LMS performance metrics & weighted academic risk score (CTO #8, #9)."""
    __tablename__ = "lms_learning_analytics"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    subject_id = Column(String, nullable=False, index=True)
    total_assigned = Column(Integer, nullable=False, default=0)
    total_submitted = Column(Integer, nullable=False, default=0)
    total_late = Column(Integer, nullable=False, default=0)
    average_score_percent = Column(Float, nullable=False, default=0.0)
    submission_latency_hours = Column(Float, nullable=False, default=0.0)
    risk_level = Column(SQLEnum(AcademicRiskLevel), nullable=False, default=AcademicRiskLevel.LOW)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)


# ─────────────────────────────────────────────────────────────
# 12. LMSAuditModel
# ─────────────────────────────────────────────────────────────
class LMSAuditModel(Base):
    """Immutable audit log for all LMS events."""
    __tablename__ = "lms_audits"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    event_type = Column(String, nullable=False)        # COURSEWORK_PUBLISHED, SUBMISSION_GRADED, SYNC_GRADEBOOK
    user_id = Column(String, nullable=False)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
