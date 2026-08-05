import uuid
from datetime import datetime, date
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    Date, DateTime, Enum as SQLEnum, ForeignKey, JSON, Text,
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base
from src.shared.domain.enums import (
    ExamSessionType, ExamSessionStatus,
    MarksEntryStatus, StudentResultStatus,
    ModerationDecision, CreditSource,
    RankingPolicy, ResultApprovalStatus,
)


# ─────────────────────────────────────────────────────────────
# 1. ExamSessionModel
# ─────────────────────────────────────────────────────────────
class ExamSessionModel(Base):
    """An academic examination period (e.g. Mid-Term 2026-TERM-1)."""
    __tablename__ = "exam_sessions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=False, index=True)
    academic_year = Column(String, nullable=False)
    term = Column(String, nullable=False)
    name = Column(String, nullable=False)
    session_type = Column(SQLEnum(ExamSessionType), nullable=False, default=ExamSessionType.MIDTERM)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(SQLEnum(ExamSessionStatus), nullable=False, default=ExamSessionStatus.DRAFT)
    ranking_policy = Column(SQLEnum(RankingPolicy), nullable=False, default=RankingPolicy.COMPETITION)
    result_published_at = Column(DateTime, nullable=True)
    grade_scale_id = Column(String, nullable=True)  # FK to grade_boundaries scale

    subject_exams = relationship("SubjectExamModel", back_populates="exam_session",
                                 cascade="all, delete-orphan", lazy="select")
    student_results = relationship("StudentResultModel", back_populates="exam_session",
                                   cascade="all, delete-orphan", lazy="select")
    report_cards = relationship("ReportCardModel", back_populates="exam_session",
                                cascade="all, delete-orphan", lazy="select")
    approval_workflow = relationship("ResultPublicationApprovalModel",
                                     back_populates="exam_session",
                                     cascade="all, delete-orphan", lazy="select")


# ─────────────────────────────────────────────────────────────
# 2. AssessmentTemplateModel
# ─────────────────────────────────────────────────────────────
class AssessmentTemplateModel(Base):
    """Reusable mark scheme template (e.g. 'Standard 100-mark paper')."""
    __tablename__ = "assessment_templates"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    total_marks = Column(Float, nullable=False)
    pass_marks = Column(Float, nullable=False)
    description = Column(Text, nullable=True)

    components = relationship("AssessmentComponentModel", back_populates="template",
                               cascade="all, delete-orphan", lazy="joined")
    subject_exams = relationship("SubjectExamModel", back_populates="template", lazy="select")


# ─────────────────────────────────────────────────────────────
# 3. AssessmentComponentModel  (normalized — CTO mandate #11)
# ─────────────────────────────────────────────────────────────
class AssessmentComponentModel(Base):
    """Individual component of an assessment template (Theory, Practical, Viva, etc.)."""
    __tablename__ = "assessment_components"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    template_id = Column(String, ForeignKey("assessment_templates.id"), nullable=False, index=True)
    name = Column(String, nullable=False)      # e.g. "Theory", "Practical", "Internal", "Viva", "Project"
    max_marks = Column(Float, nullable=False)
    pass_marks = Column(Float, nullable=False)
    weightage_percent = Column(Float, nullable=True)
    is_mandatory = Column(Boolean, default=True, nullable=False)
    display_order = Column(Integer, default=1, nullable=False)

    template = relationship("AssessmentTemplateModel", back_populates="components")


# ─────────────────────────────────────────────────────────────
# 4. SubjectExamModel
# ─────────────────────────────────────────────────────────────
class SubjectExamModel(Base):
    """Links an exam session to a subject for a specific class/section."""
    __tablename__ = "subject_exams"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    exam_session_id = Column(String, ForeignKey("exam_sessions.id"), nullable=False, index=True)
    template_id = Column(String, ForeignKey("assessment_templates.id"), nullable=True)
    subject_id = Column(String, nullable=False)
    subject_name = Column(String, nullable=False)
    class_id = Column(String, nullable=False)
    section_id = Column(String, nullable=False)
    credit_hours = Column(Float, nullable=False, default=1.0)
    credit_source = Column(SQLEnum(CreditSource), nullable=False, default=CreditSource.MANUAL)
    is_mandatory = Column(Boolean, default=True, nullable=False)
    exam_date = Column(Date, nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    venue = Column(String, nullable=True)
    invigilator_id = Column(String, nullable=True)

    exam_session = relationship("ExamSessionModel", back_populates="subject_exams")
    template = relationship("AssessmentTemplateModel", back_populates="subject_exams")
    marks_entries = relationship("MarksEntryModel", back_populates="subject_exam",
                                  cascade="all, delete-orphan", lazy="select")


# ─────────────────────────────────────────────────────────────
# 5. MarksEntryModel
# ─────────────────────────────────────────────────────────────
class MarksEntryModel(Base):
    """Actual marks recorded for a student in a subject exam."""
    __tablename__ = "marks_entries"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    exam_session_id = Column(String, ForeignKey("exam_sessions.id"), nullable=False, index=True)
    subject_exam_id = Column(String, ForeignKey("subject_exams.id"), nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    component_marks = Column(JSON, nullable=True)     # {component_id: marks_obtained}
    total_marks_obtained = Column(Float, nullable=True)
    is_absent = Column(Boolean, default=False, nullable=False)
    is_exempted = Column(Boolean, default=False, nullable=False)
    entry_status = Column(SQLEnum(MarksEntryStatus), nullable=False, default=MarksEntryStatus.DRAFT)
    entered_by = Column(String, nullable=True)
    moderated_by = Column(String, nullable=True)
    locked_by = Column(String, nullable=True)
    locked_at = Column(DateTime, nullable=True)

    subject_exam = relationship("SubjectExamModel", back_populates="marks_entries")
    audit_trail = relationship("MarksAuditModel", back_populates="marks_entry",
                               cascade="all, delete-orphan", lazy="select")
    moderation_requests = relationship("ModerationRequestModel", back_populates="marks_entry",
                                        cascade="all, delete-orphan", lazy="select")


# ─────────────────────────────────────────────────────────────
# 6. MarksAuditModel  (CTO mandate #4 — marks audit trail)
# ─────────────────────────────────────────────────────────────
class MarksAuditModel(Base):
    """Immutable audit log of every marks change — independent of moderation."""
    __tablename__ = "marks_audit"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    marks_entry_id = Column(String, ForeignKey("marks_entries.id"), nullable=False, index=True)
    old_marks = Column(Float, nullable=True)
    new_marks = Column(Float, nullable=True)
    old_component_marks = Column(JSON, nullable=True)
    new_component_marks = Column(JSON, nullable=True)
    old_status = Column(String, nullable=True)
    new_status = Column(String, nullable=True)
    changed_by = Column(String, nullable=False)
    changed_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    reason = Column(Text, nullable=True)
    change_type = Column(String, nullable=False)  # MARKS_EDIT, STATUS_CHANGE, LOCK, UNLOCK

    marks_entry = relationship("MarksEntryModel", back_populates="audit_trail")


# ─────────────────────────────────────────────────────────────
# 7. GradeBoundaryModel  (CTO mandate #3 — versioning)
# ─────────────────────────────────────────────────────────────
class GradeBoundaryModel(Base):
    """Configurable grade scale with full versioning — old report cards are never recalculated."""
    __tablename__ = "grade_boundaries"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    grade_scale_id = Column(String, nullable=False, index=True)   # groups boundaries into a named scale
    grade_scale_name = Column(String, nullable=False)
    grade_scale_version = Column(Integer, nullable=False, default=1)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)     # Null = currently active
    grade_label = Column(String, nullable=False)   # e.g. "A+", "A", "B+"
    min_percentage = Column(Float, nullable=False)
    max_percentage = Column(Float, nullable=False)
    grade_points = Column(Float, nullable=False)   # e.g. 4.0
    is_passing = Column(Boolean, nullable=False, default=True)
    remarks = Column(String, nullable=True)        # e.g. "Outstanding"


# ─────────────────────────────────────────────────────────────
# 8. StudentResultModel
# ─────────────────────────────────────────────────────────────
class StudentResultModel(Base):
    """Consolidated result per student per exam session."""
    __tablename__ = "student_results"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    exam_session_id = Column(String, ForeignKey("exam_sessions.id"), nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    class_id = Column(String, nullable=False)
    section_id = Column(String, nullable=False)
    result_version = Column(Integer, nullable=False, default=1)
    previous_result_id = Column(String, ForeignKey("student_results.id"), nullable=True)
    subject_breakdown = Column(JSON, nullable=True)   # per-subject marks/grade/GPA snapshot
    total_marks_obtained = Column(Float, nullable=True)
    total_marks_possible = Column(Float, nullable=True)
    percentage = Column(Float, nullable=True)
    gpa = Column(Float, nullable=True)
    grade = Column(String, nullable=True)
    rank_in_section = Column(Integer, nullable=True)
    rank_in_class = Column(Integer, nullable=True)
    failed_subject_count = Column(Integer, nullable=True, default=0)
    is_promoted = Column(Boolean, nullable=True)
    is_detained = Column(Boolean, nullable=True)
    result_status = Column(SQLEnum(StudentResultStatus), nullable=True)
    remarks = Column(Text, nullable=True)
    computed_at = Column(DateTime, nullable=True)

    exam_session = relationship("ExamSessionModel", back_populates="student_results")


# ─────────────────────────────────────────────────────────────
# 9. ResultPublicationApprovalModel  (CTO mandate #10 — workflow)
# ─────────────────────────────────────────────────────────────
class ResultPublicationApprovalModel(Base):
    """Teacher → HOD → Principal approval workflow before results are published."""
    __tablename__ = "result_publication_approvals"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    exam_session_id = Column(String, ForeignKey("exam_sessions.id"), nullable=False, index=True)
    section_id = Column(String, nullable=False)
    submitted_by = Column(String, nullable=False)   # Teacher who submits for approval
    submitted_at = Column(DateTime, nullable=True)
    hod_id = Column(String, nullable=True)
    hod_approved_at = Column(DateTime, nullable=True)
    hod_remarks = Column(String, nullable=True)
    principal_id = Column(String, nullable=True)
    principal_approved_at = Column(DateTime, nullable=True)
    principal_remarks = Column(String, nullable=True)
    approval_status = Column(SQLEnum(ResultApprovalStatus), nullable=False,
                              default=ResultApprovalStatus.PENDING_HOD)
    rejected_by = Column(String, nullable=True)
    rejected_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)

    exam_session = relationship("ExamSessionModel", back_populates="approval_workflow")


# ─────────────────────────────────────────────────────────────
# 10. PromotionRuleModel  (CTO mandate #8 — extended)
# ─────────────────────────────────────────────────────────────
class PromotionRuleModel(Base):
    """Configurable promotion/detention/compartment criteria per class per year."""
    __tablename__ = "promotion_rules"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    academic_year = Column(String, nullable=False)
    from_class_id = Column(String, nullable=False)
    to_class_id = Column(String, nullable=False)
    min_attendance_percent = Column(Float, nullable=False, default=75.0)
    min_overall_percentage = Column(Float, nullable=False, default=35.0)
    max_failed_subjects = Column(Integer, nullable=False, default=2)
    compartment_max_subjects = Column(Integer, nullable=False, default=2)
    mandatory_subject_ids = Column(JSON, nullable=True)   # Must pass these subjects
    optional_subject_ids = Column(JSON, nullable=True)    # Not counted in fail threshold
    requires_all_subjects_submitted = Column(Boolean, default=True, nullable=False)
    # Future: conduct/discipline hook
    conduct_check_enabled = Column(Boolean, default=False, nullable=False)


# ─────────────────────────────────────────────────────────────
# 11. ReportCardModel  (CTO mandate #6 — versioning)
# ─────────────────────────────────────────────────────────────
class ReportCardModel(Base):
    """Generated report card with frozen data snapshot and version tracking."""
    __tablename__ = "report_cards"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    exam_session_id = Column(String, ForeignKey("exam_sessions.id"), nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    version = Column(Integer, nullable=False, default=1)
    generated_from_result_version = Column(Integer, nullable=False, default=1)
    generated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    generated_by = Column(String, nullable=True)
    data_snapshot = Column(JSON, nullable=False)    # Full frozen report card data
    is_published = Column(Boolean, default=False, nullable=False)
    published_at = Column(DateTime, nullable=True)
    pdf_url = Column(String, nullable=True)         # Phase 4: PDF rendering

    exam_session = relationship("ExamSessionModel", back_populates="report_cards")


# ─────────────────────────────────────────────────────────────
# 12. ModerationRequestModel
# ─────────────────────────────────────────────────────────────
class ModerationRequestModel(Base):
    """Re-evaluation request for a marks entry — independent of audit trail."""
    __tablename__ = "moderation_requests"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    marks_entry_id = Column(String, ForeignKey("marks_entries.id"), nullable=False, index=True)
    requested_by = Column(String, nullable=False)
    requested_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    reason = Column(Text, nullable=False)
    original_marks = Column(Float, nullable=True)
    proposed_marks = Column(Float, nullable=True)
    decision = Column(SQLEnum(ModerationDecision), nullable=False, default=ModerationDecision.PENDING)
    decided_by = Column(String, nullable=True)
    decided_at = Column(DateTime, nullable=True)
    decision_remarks = Column(Text, nullable=True)

    marks_entry = relationship("MarksEntryModel", back_populates="moderation_requests")


# ─────────────────────────────────────────────────────────────
# 13. TranscriptModel  (CTO mandate #9 — immutable + official)
# ─────────────────────────────────────────────────────────────
class TranscriptModel(Base):
    """Official cumulative academic transcript — immutable once issued."""
    __tablename__ = "transcripts"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    academic_year = Column(String, nullable=False)
    official_number = Column(String, nullable=True, unique=True)  # e.g. "TRN-2026-00421"
    cumulative_gpa = Column(Float, nullable=True)
    cumulative_cgpa = Column(Float, nullable=True)
    data_snapshot = Column(JSON, nullable=False)    # All terms included, frozen
    generated_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    generated_by = Column(String, nullable=True)
    is_official = Column(Boolean, default=False, nullable=False)
    issued_at = Column(DateTime, nullable=True)
    revoked_at = Column(DateTime, nullable=True)
    reissue_reason = Column(Text, nullable=True)


# ─────────────────────────────────────────────────────────────
# 14. ExamModerationRequestModel & 15. GpaAuditModel (CTO Hardening)
# ─────────────────────────────────────────────────────────────
class ExamModerationRequestModel(Base):
    """Workflow state for exam session result review and approval."""
    __tablename__ = "exam_moderation_requests"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    exam_session_id = Column(String, ForeignKey("exam_sessions.id"), nullable=False, index=True)
    status = Column(String, nullable=False, default="SUBMITTED")  # SUBMITTED, REVIEWED, APPROVED
    reviewed_by = Column(String, nullable=True)
    approved_by = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class GpaAuditModel(Base):
    """Audit log history tracking GPA recalculations and corrections."""
    __tablename__ = "gpa_audit_history"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    academic_year_id = Column(String, nullable=False, index=True)
    old_gpa = Column(Float, nullable=True)
    new_gpa = Column(Float, nullable=True)
    reason = Column(String, nullable=False)
    calculated_by = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
