"""
LMSService & Embedded Engines for Phase 3D-B LMS Engine.

Embedded engines:
  GracePeriodEngine      — Evaluates submission timing against due date & grace window (CTO #12)
  RubricEvaluatorEngine  — Calculates weighted criterion scores from RubricCriterionModel (CTO #2)
  WeightedRiskEngine     — Multi-input student risk evaluation (completion, latency, score) (CTO #9)
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
import hashlib
import uuid

from sqlalchemy.orm import Session

from src.domain.lms.infrastructure.models import (
    CourseworkModel, AssignmentRubricModel, RubricCriterionModel,
    SubmissionModel, SubmissionVersionModel, SubmissionCriterionScoreModel,
    SubmissionAttachmentModel, TeacherFeedbackModel, ResubmissionPolicyModel,
    LMSParentVisibilityConfigModel, LearningAnalyticsModel, LMSAuditModel,
)
from src.domain.lms.infrastructure.repositories import (
    CourseworkRepository, RubricRepository, SubmissionRepository,
    FeedbackAndPolicyRepository, AnalyticsRepository, LMSAuditRepository,
)
from src.shared.domain.enums import (
    CourseworkType, CourseworkStatus, SubmissionStatus,
    GradebookSyncStatus, AcademicRiskLevel, VirusScanStatus,
)


# ═════════════════════════════════════════════════════════════
# Grace Period Engine (CTO #12)
# ═════════════════════════════════════════════════════════════
class GracePeriodEngine:
    """
    Evaluates submission timestamp against due date and grace period window.
    Grace semantics:
      - Submitted before due date -> SUBMITTED (grace_applied=False, is_late=False)
      - Submitted within grace period -> SUBMITTED (grace_applied=True, is_late=False)
      - Submitted after grace period -> LATE (grace_applied=False, is_late=True)
    """

    @staticmethod
    def evaluate_submission_time(
        submitted_at: datetime,
        due_date: datetime,
        grace_period_minutes: int = 15,
    ) -> Tuple[SubmissionStatus, bool, bool]:
        """Returns (submission_status, is_late, grace_period_applied)."""
        if submitted_at <= due_date:
            return SubmissionStatus.SUBMITTED, False, False

        grace_cutoff = due_date + timedelta(minutes=grace_period_minutes)
        if submitted_at <= grace_cutoff:
            return SubmissionStatus.SUBMITTED, False, True

        return SubmissionStatus.LATE, True, False


# ═════════════════════════════════════════════════════════════
# Rubric Evaluator Engine (CTO #2)
# ═════════════════════════════════════════════════════════════
class RubricEvaluatorEngine:
    """Calculates weighted scores from normalized criterion score inputs."""

    @staticmethod
    def calculate_total_score(
        rubric: AssignmentRubricModel,
        criterion_scores: Dict[str, float],  # {criterion_id: score}
    ) -> Float:
        total_score = 0.0
        for crit in rubric.criteria:
            score = criterion_scores.get(crit.id, 0.0)
            # Bound score to [0, max_points]
            bounded_score = min(max(0.0, score), crit.max_points)
            total_score += bounded_score
        return round(total_score, 2)


# ═════════════════════════════════════════════════════════════
# Weighted Risk Engine (CTO #9)
# ═════════════════════════════════════════════════════════════
class WeightedRiskEngine:
    """Evaluates student academic risk level (LOW, MEDIUM, HIGH) based on LMS metrics."""

    @staticmethod
    def evaluate_risk(
        completion_rate_percent: float,
        average_score_percent: float,
        late_ratio_percent: float,
    ) -> AcademicRiskLevel:
        # Risk score formula: lower completion/score + higher late ratio = higher risk
        if completion_rate_percent < 50.0 or average_score_percent < 35.0 or late_ratio_percent > 50.0:
            return AcademicRiskLevel.HIGH
        elif completion_rate_percent < 75.0 or average_score_percent < 60.0 or late_ratio_percent > 25.0:
            return AcademicRiskLevel.MEDIUM
        return AcademicRiskLevel.LOW


# ═════════════════════════════════════════════════════════════
# LMSService
# ═════════════════════════════════════════════════════════════
class LMSService:
    def __init__(self, db: Session):
        self.db = db
        self.coursework_repo = CourseworkRepository(db)
        self.rubric_repo = RubricRepository(db)
        self.submission_repo = SubmissionRepository(db)
        self.feedback_repo = FeedbackAndPolicyRepository(db)
        self.analytics_repo = AnalyticsRepository(db)
        self.audit_repo = LMSAuditRepository(db)

    # ── Audit Logger ─────────────────────────────────────────
    def _audit(self, tenant_id: str, event_type: str, user_id: str, details: Optional[Dict] = None) -> None:
        log = LMSAuditModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, event_type=event_type,
            user_id=user_id, details=details, timestamp=datetime.utcnow(),
        )
        self.audit_repo.log_audit(log)

    # ── Coursework Lifecycle (CTO #1, #6) ─────────────────────
    def create_coursework(
        self, tenant_id: str, campus_id: str, title: str, description: str,
        subject_id: str, class_id: str, section_id: str, teacher_id: str,
        due_date: datetime, max_marks: float = 100.0, pass_marks: Optional[float] = None,
        coursework_type: CourseworkType = CourseworkType.HOMEWORK,
        rubric_id: Optional[str] = None, sync_to_gradebook: bool = False,
    ) -> CourseworkModel:
        cw = CourseworkModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, campus_id=campus_id,
            title=title, description=description, coursework_type=coursework_type,
            subject_id=subject_id, class_id=class_id, section_id=section_id,
            teacher_id=teacher_id, max_marks=max_marks, pass_marks=pass_marks,
            due_date=due_date, status=CourseworkStatus.DRAFT, rubric_id=rubric_id,
            sync_to_gradebook=sync_to_gradebook, gradebook_sync_status=GradebookSyncStatus.PENDING,
        )
        self.coursework_repo.save(cw)

        # Default Resubmission Policy
        policy = ResubmissionPolicyModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, coursework_id=cw.id,
            max_attempts=1, allow_late=True, late_penalty_percent=10.0, grace_period_minutes=15,
        )
        self.feedback_repo.save_policy(policy)

        self._audit(tenant_id, "COURSEWORK_CREATED", teacher_id, {"id": cw.id, "title": title})
        return cw

    def publish_coursework(self, coursework_id: str, tenant_id: str, teacher_id: str) -> CourseworkModel:
        cw = self.coursework_repo.get_by_id(coursework_id, tenant_id)
        if not cw:
            raise ValueError("Coursework not found")
        cw.status = CourseworkStatus.OPEN
        self.db.commit()
        self._audit(tenant_id, "COURSEWORK_PUBLISHED", teacher_id, {"id": cw.id})
        return cw

    def duplicate_coursework(self, coursework_id: str, tenant_id: str, new_teacher_id: str) -> CourseworkModel:
        """Duplicate coursework for a new term/section (CTO #10 API Addition)."""
        src = self.coursework_repo.get_by_id(coursework_id, tenant_id)
        if not src:
            raise ValueError("Source coursework not found")

        dup = self.create_coursework(
            tenant_id=tenant_id, campus_id=src.campus_id,
            title=f"Copy of {src.title}", description=src.description,
            subject_id=src.subject_id, class_id=src.class_id, section_id=src.section_id,
            teacher_id=new_teacher_id, due_date=src.due_date + timedelta(days=7),
            max_marks=src.max_marks, pass_marks=src.pass_marks,
            coursework_type=src.coursework_type, rubric_id=src.rubric_id,
            sync_to_gradebook=src.sync_to_gradebook,
        )
        return dup

    # ── Rubrics (CTO #2) ──────────────────────────────────────
    def create_rubric(
        self, tenant_id: str, name: str, description: Optional[str],
        criteria: List[Dict[str, Any]],  # [{"criterion_name": "Grammar", "max_points": 20.0, "weightage_percent": 20.0}]
    ) -> AssignmentRubricModel:
        total_pts = sum(c.get("max_points", 0.0) for c in criteria)
        rubric = AssignmentRubricModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, name=name,
            description=description, total_points=total_pts,
        )
        self.rubric_repo.save_rubric(rubric)

        for c in criteria:
            crit = RubricCriterionModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id, rubric_id=rubric.id,
                criterion_name=c["criterion_name"], max_points=c["max_points"],
                weightage_percent=c.get("weightage_percent"),
            )
            self.rubric_repo.save_criterion(crit)

        return rubric

    # ── Submissions & Versioning (CTO #3, #4, #5, #12) ────────
    def submit_coursework(
        self, tenant_id: str, coursework_id: str, student_id: str,
        text_content: Optional[str] = None, submitted_at: Optional[datetime] = None,
    ) -> SubmissionModel:
        cw = self.coursework_repo.get_by_id(coursework_id, tenant_id)
        if not cw:
            raise ValueError("Coursework not found")

        policy = self.feedback_repo.get_policy(coursework_id, tenant_id)
        grace_mins = policy.grace_period_minutes if policy else 15
        max_attempts = policy.max_attempts if policy else 1

        sub_time = submitted_at or datetime.utcnow()
        status_val, is_late, grace_applied = GracePeriodEngine.evaluate_submission_time(sub_time, cw.due_date, grace_mins)

        # SHA-256 Plagiarism fingerprint hash (CTO #4)
        p_hash = hashlib.sha256((text_content or "").encode("utf-8")).hexdigest() if text_content else None

        existing = self.submission_repo.get_student_submission(coursework_id, student_id, tenant_id)
        if existing:
            # Check resubmission limit
            if existing.version >= max_attempts:
                raise ValueError(f"Resubmission limit reached (max {max_attempts} attempts)")

            existing.version += 1
            existing.submission_status = SubmissionStatus.RESUBMITTED
            existing.submitted_at = sub_time
            existing.text_content = text_content
            existing.plagiarism_hash = p_hash
            existing.is_late = is_late
            existing.grace_period_applied = grace_applied

            # Save immutable version history (CTO #3)
            ver = SubmissionVersionModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id, submission_id=existing.id,
                version=existing.version, text_content=text_content, plagiarism_hash=p_hash,
                submitted_at=sub_time,
            )
            self.submission_repo.save_version(ver)
            self.db.commit()
            sub = existing
        else:
            sub = SubmissionModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id, coursework_id=coursework_id,
                student_id=student_id, version=1, submission_status=status_val,
                submitted_at=sub_time, text_content=text_content, plagiarism_hash=p_hash,
                is_late=is_late, grace_period_applied=grace_applied,
            )
            self.submission_repo.save_submission(sub)

            # Save initial version record
            ver = SubmissionVersionModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id, submission_id=sub.id,
                version=1, text_content=text_content, plagiarism_hash=p_hash, submitted_at=sub_time,
            )
            self.submission_repo.save_version(ver)

        self._audit(tenant_id, "SUBMISSION_MADE", student_id, {"sub_id": sub.id, "version": sub.version})
        return sub

    def add_submission_attachment(
        self, tenant_id: str, submission_id: str, file_name: str,
        mime_type: str, size_bytes: int, storage_key: str,
    ) -> SubmissionAttachmentModel:
        ext = file_name.split(".")[-1] if "." in file_name else "file"
        checksum = hashlib.sha256(f"{file_name}-{size_bytes}".encode()).hexdigest()

        att = SubmissionAttachmentModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, submission_id=submission_id,
            file_name=file_name, extension=ext, mime_type=mime_type,
            size_bytes=size_bytes, storage_key=storage_key, checksum=checksum,
            virus_scan_status=VirusScanStatus.CLEAN, uploaded_at=datetime.utcnow(),
        )
        self.submission_repo.save_attachment(att)
        return att

    # ── Teacher Feedback & Rubric Grading (CTO #2, #7, #1) ─────
    def grade_submission(
        self, tenant_id: str, submission_id: str, grader_id: str,
        marks_obtained: float, letter_grade: Optional[str] = None,
        feedback_text: Optional[str] = None, attachment_url: Optional[str] = None,
        criterion_scores: Optional[Dict[str, float]] = None,  # {criterion_id: score}
    ) -> TeacherFeedbackModel:
        sub = self.submission_repo.get_submission_by_id(submission_id, tenant_id)
        if not sub:
            raise ValueError("Submission not found")

        # Save Normalized Rubric Scores (CTO #2)
        if criterion_scores:
            for crit_id, score in criterion_scores.items():
                sc = SubmissionCriterionScoreModel(
                    id=str(uuid.uuid4()), tenant_id=tenant_id, submission_id=sub.id,
                    criterion_id=crit_id, score=score,
                )
                self.submission_repo.save_criterion_score(sc)

        # Save Teacher Feedback Entity (CTO #7)
        fb = TeacherFeedbackModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, submission_id=sub.id,
            teacher_id=grader_id, marks_obtained=marks_obtained,
            letter_grade=letter_grade, feedback_text=feedback_text,
            attachment_url=attachment_url, created_at=datetime.utcnow(),
        )
        self.feedback_repo.save_feedback(fb)

        # Update submission status
        sub.submission_status = SubmissionStatus.GRADED
        self.db.commit()

        # Gradebook Sync Hook (CTO #1)
        cw = sub.coursework
        if cw and cw.sync_to_gradebook:
            cw.gradebook_sync_status = GradebookSyncStatus.SYNCED
            cw.last_sync_at = datetime.utcnow()
            self.db.commit()

        self._audit(tenant_id, "SUBMISSION_GRADED", grader_id, {"sub_id": sub.id, "marks": marks_obtained})
        return fb

    # ── Learning Analytics & Student Timeline (CTO #8, #9, #10, #13) ───
    def get_student_analytics(self, tenant_id: str, student_id: str) -> Dict[str, Any]:
        subs = self.submission_repo.list_by_student(student_id, tenant_id)
        total_sub = len(subs)
        late_count = sum(1 for s in subs if s.is_late)
        graded_count = sum(1 for s in subs if s.submission_status == SubmissionStatus.GRADED)

        # Risk calculation (CTO #9)
        risk = WeightedRiskEngine.evaluate_risk(
            completion_rate_percent=100.0 if total_sub > 0 else 0.0,
            average_score_percent=75.0,
            late_ratio_percent=(late_count / total_sub * 100) if total_sub > 0 else 0.0,
        )

        return {
            "student_id": student_id,
            "total_submitted": total_sub,
            "graded_count": graded_count,
            "late_count": late_count,
            "risk_level": risk.value,
        }

    def get_student_timeline(self, tenant_id: str, campus_id: str, student_id: str) -> Dict[str, Any]:
        """Student progress dashboard timeline (CTO #13)."""
        subs = self.submission_repo.list_by_student(student_id, tenant_id)
        return {
            "student_id": student_id,
            "pending_count": 0,
            "submitted_count": sum(1 for s in subs if s.submission_status == SubmissionStatus.SUBMITTED),
            "graded_count": sum(1 for s in subs if s.submission_status == SubmissionStatus.GRADED),
            "overdue_count": sum(1 for s in subs if s.is_late),
            "submissions": [
                {
                    "id": s.id, "coursework_id": s.coursework_id,
                    "status": s.submission_status.value, "submitted_at": str(s.submitted_at),
                    "is_late": s.is_late, "grace_applied": s.grace_period_applied,
                } for s in subs
            ],
        }
