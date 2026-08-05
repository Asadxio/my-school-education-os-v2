"""
ExaminationService — Application layer for Phase 3C.

Embedded engines:
  GradeEngine   — tenant-configurable GPA/grade lookup (versioned boundaries)
  RankingEngine — Dense / Competition / Ordinal policies
  PromotionEngine — extended rules (mandatory subjects, attendance, compartment)
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple
from datetime import date, datetime
import uuid
import time as time_module
import threading
import logging

from sqlalchemy.orm import Session
from src.shared.events.outbox import OutboxMessage

logger = logging.getLogger(__name__)

_in_memory_locks: Dict[str, float] = {}
_in_memory_locks_mutex = threading.Lock()

def _get_distributed_lock(lock_key: str, expire_seconds: int = 30):
    """Context manager: acquire Redis lock, fall back to in-memory threading lock."""
    from contextlib import contextmanager

    @contextmanager
    def _lock():
        redis_acquired = False
        in_memory_acquired = False

        try:
            from src.shared.caching.redis import redis_client
        except Exception:
            redis_client = None

        if redis_client:
            try:
                redis_acquired = bool(redis_client.set(lock_key, "1", nx=True, ex=expire_seconds))
            except Exception:
                redis_acquired = False  # Fall through to in-memory

        if not redis_acquired:
            # In-memory fallback
            now = time_module.time()
            with _in_memory_locks_mutex:
                # Clean expired entries
                expired = [k for k, exp in _in_memory_locks.items() if exp < now]
                for k in expired:
                    del _in_memory_locks[k]
                if lock_key in _in_memory_locks:
                    in_memory_acquired = False
                else:
                    _in_memory_locks[lock_key] = now + expire_seconds
                    in_memory_acquired = True

        if not redis_acquired and not in_memory_acquired:
            raise RuntimeError(f"LOCK_CONTENTION: {lock_key}")
        try:
            yield
        finally:
            # Release from whichever store was used
            if redis_acquired:
                try:
                    redis_client.delete(lock_key)
                except Exception:
                    pass
            if in_memory_acquired:
                with _in_memory_locks_mutex:
                    _in_memory_locks.pop(lock_key, None)

    return _lock()

def _build_outbox(event_type: str, topic: str, payload: dict) -> OutboxMessage:
    return OutboxMessage(
        id=str(uuid.uuid4()),
        topic=topic,
        event_type=event_type,
        payload=payload,
    )

def _log_examination_operation(
    operation: str,
    status: str,
    entity_type: str,
    entity_id: str,
    tenant_id: str,
    start_time: float,
    correlation_id: Optional[str] = None,
) -> None:
    import json
    duration_ms = int((time_module.time() - start_time) * 1000)
    log_entry = {
        "event": "examination_operation",
        "operation": operation,
        "status": status,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "tenant_id": tenant_id,
        "duration_ms": duration_ms,
        "correlation_id": correlation_id or "unknown",
        "timestamp": datetime.utcnow().isoformat(),
    }
    logger.info(json.dumps(log_entry))

from src.domain.examination.infrastructure.models import (
    ExamSessionModel, AssessmentTemplateModel, AssessmentComponentModel,
    SubjectExamModel, MarksEntryModel, MarksAuditModel, GradeBoundaryModel,
    StudentResultModel, ResultPublicationApprovalModel, PromotionRuleModel,
    ReportCardModel, ModerationRequestModel, TranscriptModel,
)
from src.domain.examination.infrastructure.repositories import (
    ExamSessionRepository, AssessmentRepository, MarksRepository,
    GradeRepository, ResultRepository,
)
from src.domain.examination.infrastructure.attendance_facade import AttendanceFacade
from src.shared.events.audit import AuditLog
from src.shared.domain.enums import (
    ExamSessionType, ExamSessionStatus, MarksEntryStatus,
    StudentResultStatus, ModerationDecision, CreditSource,
    RankingPolicy, ResultApprovalStatus,
)


# ═════════════════════════════════════════════════════════════
# Grade Engine
# ═════════════════════════════════════════════════════════════
class GradeEngine:
    """
    Lookup grade/GPA from versioned GradeBoundary configuration.
    Uses the scale version active on exam_date to ensure old report cards
    are never recalculated with new boundaries (CTO mandate #3).
    """

    def __init__(self, boundaries: List[GradeBoundaryModel]):
        # Sorted descending by min_percentage for first-match lookup
        self.boundaries = sorted(boundaries, key=lambda b: b.min_percentage, reverse=True)

    def lookup(self, percentage: float) -> Tuple[str, float, bool, str]:
        """Returns (grade_label, grade_points, is_passing, remarks)."""
        for b in self.boundaries:
            if b.min_percentage <= percentage <= b.max_percentage:
                return b.grade_label, b.grade_points, b.is_passing, (b.remarks or "")
        # Below all defined boundaries → F
        return "F", 0.0, False, "Below minimum threshold"

    def compute_gpa(self, subject_results: List[Dict]) -> float:
        """
        Weighted GPA: Σ(grade_points × credit_hours) / Σ(credit_hours)
        subject_results: [{"grade_points": float, "credit_hours": float}, ...]
        """
        total_weight = sum(s["credit_hours"] for s in subject_results)
        if total_weight == 0:
            return 0.0
        weighted_sum = sum(s["grade_points"] * s["credit_hours"] for s in subject_results)
        return round(weighted_sum / total_weight, 2)


# ═════════════════════════════════════════════════════════════
# Ranking Engine  (CTO mandate #7)
# ═════════════════════════════════════════════════════════════
class RankingEngine:
    """Assigns ranks according to the configured policy."""

    @staticmethod
    def assign_ranks(
        results: List[StudentResultModel],
        policy: RankingPolicy = RankingPolicy.COMPETITION,
    ) -> List[StudentResultModel]:
        sorted_results = sorted(
            results,
            key=lambda r: (-(r.percentage or 0), r.student_id),  # desc % then alpha
        )

        if policy == RankingPolicy.ORDINAL:
            for i, r in enumerate(sorted_results, start=1):
                r.rank_in_section = i

        elif policy == RankingPolicy.DENSE:
            rank = 1
            prev_pct = None
            for r in sorted_results:
                if prev_pct is not None and r.percentage != prev_pct:
                    rank += 1
                r.rank_in_section = rank
                prev_pct = r.percentage

        else:  # COMPETITION (default)
            rank = 1
            for i, r in enumerate(sorted_results):
                if i > 0 and sorted_results[i].percentage != sorted_results[i - 1].percentage:
                    rank = i + 1
                r.rank_in_section = rank

        return sorted_results


# ═════════════════════════════════════════════════════════════
# Promotion Engine  (CTO mandate #8)
# ═════════════════════════════════════════════════════════════
class PromotionEngine:
    """
    Extended rule evaluation:
    - Attendance threshold
    - Mandatory subjects must be individually passed
    - Optional subjects excluded from fail count
    - Compartment vs detention threshold
    """

    def __init__(self, rule: Optional[PromotionRuleModel]):
        self.rule = rule

    def evaluate(
        self,
        student_id: str,
        subject_breakdown: List[Dict],
        attendance_percent: float,
    ) -> Tuple[StudentResultStatus, bool, bool, str]:
        """
        Returns: (result_status, is_promoted, is_detained, remarks)
        subject_breakdown: [{subject_id, is_passing, is_mandatory, is_optional}, ...]
        """
        if not self.rule:
            # No rule configured — pass everyone
            return StudentResultStatus.PASS, True, False, "No promotion rule configured"

        rule = self.rule
        mandatory_ids = set(rule.mandatory_subject_ids or [])
        optional_ids = set(rule.optional_subject_ids or [])

        # 1. Attendance check
        if attendance_percent < rule.min_attendance_percent:
            return (StudentResultStatus.FAIL, False, True,
                    f"Attendance {attendance_percent:.1f}% < required {rule.min_attendance_percent}%")

        # 2. Mandatory subjects — each must individually pass
        failed_mandatory = [
            s for s in subject_breakdown
            if s["subject_id"] in mandatory_ids and not s["is_passing"]
        ]
        if failed_mandatory:
            return (StudentResultStatus.FAIL, False, True,
                    f"Failed mandatory subject(s): {[s['subject_id'] for s in failed_mandatory]}")

        # 3. Count non-optional failed subjects
        failed_non_optional = [
            s for s in subject_breakdown
            if not s["is_passing"] and s["subject_id"] not in optional_ids
        ]
        fail_count = len(failed_non_optional)

        # 4. Apply thresholds
        if fail_count > rule.max_failed_subjects:
            return (StudentResultStatus.FAIL, False, True,
                    f"Failed {fail_count} subjects, maximum allowed: {rule.max_failed_subjects}")

        if 1 <= fail_count <= rule.compartment_max_subjects:
            return (StudentResultStatus.COMPARTMENT, False, False,
                    f"Compartment: {fail_count} subject(s) failed")

        return StudentResultStatus.PASS, True, False, "Promoted"


# ═════════════════════════════════════════════════════════════
# ExaminationService
# ═════════════════════════════════════════════════════════════
class ExaminationService:
    def __init__(self, db: Session):
        self.db = db
        self.session_repo = ExamSessionRepository(db)
        self.assessment_repo = AssessmentRepository(db)
        self.marks_repo = MarksRepository(db)
        self.grade_repo = GradeRepository(db)
        self.result_repo = ResultRepository(db)
        self.attendance = AttendanceFacade(db)

    # ── Internal ─────────────────────────────────────────────
    def _audit(self, tenant_id: str, entity_name: str, entity_id: str,
                action: str, details: str) -> None:
        log = AuditLog(
            tenant_id=tenant_id, entity_name=entity_name,
            entity_id=entity_id, action=action, changes=details,
            timestamp=datetime.utcnow(),
        )
        self.db.add(log)
        self.db.commit()

    def _record_marks_audit(
        self, marks_entry: MarksEntryModel, old_marks: Optional[float],
        new_marks: Optional[float], old_component: Optional[Dict],
        new_component: Optional[Dict], old_status: Optional[str],
        new_status: Optional[str], changed_by: str,
        change_type: str, reason: Optional[str] = None,
    ) -> None:
        audit = MarksAuditModel(
            id=str(uuid.uuid4()),
            tenant_id=marks_entry.tenant_id,
            marks_entry_id=marks_entry.id,
            old_marks=old_marks, new_marks=new_marks,
            old_component_marks=old_component, new_component_marks=new_component,
            old_status=old_status, new_status=new_status,
            changed_by=changed_by, changed_at=datetime.utcnow(),
            reason=reason, change_type=change_type,
        )
        self.db.add(audit)
        self.db.commit()

    # ── Exam Session ─────────────────────────────────────────
    def create_exam_session(
        self, tenant_id: str, campus_id: str, academic_year: str,
        term: str, name: str, session_type: ExamSessionType,
        start_date: date, end_date: date,
        ranking_policy: RankingPolicy = RankingPolicy.COMPETITION,
        grade_scale_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> ExamSessionModel:
        start_time = time_module.time()
        if end_date < start_date:
            raise ValueError("end_date must be >= start_date")
        session = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, campus_id=campus_id,
            academic_year=academic_year, term=term, name=name,
            session_type=session_type, start_date=start_date, end_date=end_date,
            status=ExamSessionStatus.DRAFT, ranking_policy=ranking_policy,
            grade_scale_id=grade_scale_id,
        )
        self.session_repo.save(session)
        
        evt = _build_outbox(
            event_type="ExamSessionCreated",
            topic="exams.lifecycle",
            payload={
                "event_id": str(uuid.uuid4()),
                "event_version": "v1",
                "payload": {
                    "session_id": session.id,
                    "tenant_id": tenant_id,
                    "campus_id": campus_id,
                    "name": name,
                    "academic_year": academic_year,
                    "term": term,
                    "status": "DRAFT",
                }
            }
        )
        self.db.add(evt)
        self.db.commit()

        self._audit(tenant_id, "ExamSessionModel", session.id, "CREATE", f"Created exam session: {name}")
        _log_examination_operation("create_exam_session", "SUCCESS", "ExamSessionModel", session.id, tenant_id, start_time, correlation_id)
        return self.session_repo.get_by_id(session.id, tenant_id)

    def schedule_exam_session(self, session_id: str, tenant_id: str, correlation_id: Optional[str] = None) -> ExamSessionModel:
        start_time = time_module.time()
        session = self.session_repo.get_by_id(session_id, tenant_id)
        if not session:
            raise ValueError("Exam session not found")
        if session.status != ExamSessionStatus.DRAFT:
            raise ValueError(f"Cannot schedule session in status {session.status}")
        session.status = ExamSessionStatus.SCHEDULED
        
        evt = _build_outbox(
            event_type="ExamSessionScheduled",
            topic="exams.lifecycle",
            payload={
                "event_id": str(uuid.uuid4()),
                "event_version": "v1",
                "payload": {
                    "session_id": session.id,
                    "tenant_id": tenant_id,
                    "status": "SCHEDULED",
                }
            }
        )
        self.db.add(evt)
        self.db.commit()

        self._audit(tenant_id, "ExamSessionModel", session_id, "UPDATE", "Session scheduled")
        _log_examination_operation("schedule_exam_session", "SUCCESS", "ExamSessionModel", session_id, tenant_id, start_time, correlation_id)
        return self.session_repo.get_by_id(session_id, tenant_id)

    def list_exam_sessions(self, tenant_id: str, campus_id: str,
                             academic_year: Optional[str] = None,
                             term: Optional[str] = None) -> List[ExamSessionModel]:
        return self.session_repo.list_by_campus(tenant_id, campus_id, academic_year, term)

    # ── Assessment Templates ──────────────────────────────────
    def create_assessment_template(
        self, tenant_id: str, name: str, total_marks: float, pass_marks: float,
        description: Optional[str] = None,
        components: Optional[List[Dict]] = None,
    ) -> AssessmentTemplateModel:
        template = AssessmentTemplateModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id,
            name=name, total_marks=total_marks, pass_marks=pass_marks,
            description=description,
        )
        if components:
            for c in components:
                comp = AssessmentComponentModel(
                    id=str(uuid.uuid4()), tenant_id=tenant_id,
                    template_id=template.id, name=c["name"],
                    max_marks=c["max_marks"], pass_marks=c.get("pass_marks", 0.0),
                    weightage_percent=c.get("weightage_percent"),
                    is_mandatory=c.get("is_mandatory", True),
                    display_order=c.get("display_order", 1),
                    template=template,
                )
                template.components.append(comp)
        self.assessment_repo.save_template(template)
        self._audit(tenant_id, "AssessmentTemplateModel", template.id, "CREATE", f"Template: {name}")
        return self.assessment_repo.get_template_by_id(template.id, tenant_id)

    def add_subject_exam(
        self, tenant_id: str, exam_session_id: str, subject_id: str,
        subject_name: str, class_id: str, section_id: str,
        credit_hours: float = 1.0,
        credit_source: CreditSource = CreditSource.MANUAL,
        template_id: Optional[str] = None,
        is_mandatory: bool = True,
        exam_date: Optional[date] = None,
        duration_minutes: Optional[int] = None,
        venue: Optional[str] = None,
        invigilator_id: Optional[str] = None,
    ) -> SubjectExamModel:
        session = self.session_repo.get_by_id(exam_session_id, tenant_id)
        if not session:
            raise ValueError("Exam session not found")
        subject_exam = SubjectExamModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id,
            exam_session_id=exam_session_id, subject_id=subject_id,
            subject_name=subject_name, class_id=class_id, section_id=section_id,
            credit_hours=credit_hours, credit_source=credit_source,
            template_id=template_id, is_mandatory=is_mandatory,
            exam_date=exam_date, duration_minutes=duration_minutes,
            venue=venue, invigilator_id=invigilator_id,
        )
        self.assessment_repo.save_subject_exam(subject_exam)
        self._audit(tenant_id, "SubjectExamModel", subject_exam.id, "CREATE",
                    f"Subject exam: {subject_name}")
        return self.assessment_repo.get_subject_exam_by_id(subject_exam.id, tenant_id)

    # ── Grade Boundaries ──────────────────────────────────────
    def configure_grade_boundary(
        self, tenant_id: str, grade_scale_id: str, grade_scale_name: str,
        grade_scale_version: int, effective_from: date,
        grade_label: str, min_percentage: float, max_percentage: float,
        grade_points: float, is_passing: bool,
        remarks: Optional[str] = None,
        effective_to: Optional[date] = None,
    ) -> GradeBoundaryModel:
        boundary = GradeBoundaryModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id,
            grade_scale_id=grade_scale_id, grade_scale_name=grade_scale_name,
            grade_scale_version=grade_scale_version, effective_from=effective_from,
            effective_to=effective_to, grade_label=grade_label,
            min_percentage=min_percentage, max_percentage=max_percentage,
            grade_points=grade_points, is_passing=is_passing, remarks=remarks,
        )
        self.grade_repo.save_boundary(boundary)
        self._audit(tenant_id, "GradeBoundaryModel", boundary.id, "CREATE",
                    f"Grade boundary: {grade_label} ({min_percentage}-{max_percentage}%)")
        return boundary

    def configure_promotion_rule(
        self, tenant_id: str, academic_year: str, from_class_id: str,
        to_class_id: str, min_attendance_percent: float = 75.0,
        min_overall_percentage: float = 35.0, max_failed_subjects: int = 2,
        compartment_max_subjects: int = 2,
        mandatory_subject_ids: Optional[List[str]] = None,
        optional_subject_ids: Optional[List[str]] = None,
    ) -> PromotionRuleModel:
        rule = PromotionRuleModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id,
            academic_year=academic_year, from_class_id=from_class_id,
            to_class_id=to_class_id, min_attendance_percent=min_attendance_percent,
            min_overall_percentage=min_overall_percentage,
            max_failed_subjects=max_failed_subjects,
            compartment_max_subjects=compartment_max_subjects,
            mandatory_subject_ids=mandatory_subject_ids or [],
            optional_subject_ids=optional_subject_ids or [],
        )
        self.grade_repo.save_promotion_rule(rule)
        self._audit(tenant_id, "PromotionRuleModel", rule.id, "CREATE",
                    f"Promotion rule: {from_class_id} → {to_class_id}")
        return rule

    # ── Marks Entry ───────────────────────────────────────────
    def enter_marks(
        self, tenant_id: str, subject_exam_id: str, student_id: str,
        component_marks: Dict[str, float],
        entered_by: str, is_absent: bool = False, is_exempted: bool = False,
        version: Optional[int] = None,
        correlation_id: Optional[str] = None,
    ) -> MarksEntryModel:
        from sqlalchemy.orm.exc import StaleDataError
        start_time = time_module.time()
        subject_exam = self.assessment_repo.get_subject_exam_by_id(subject_exam_id, tenant_id)
        if not subject_exam:
            raise ValueError("Subject exam not found")

        existing = self.marks_repo.get_entry(subject_exam_id, student_id, tenant_id)
        if existing and existing.entry_status == MarksEntryStatus.LOCKED:
            raise ValueError("Cannot edit LOCKED marks entry")

        total = sum(component_marks.values()) if not is_absent and not is_exempted else None

        if existing:
            # Optimistic Locking Check
            if version is not None and existing.version != version:
                raise ValueError("CONCURRENCY_ERROR")

            old_marks = existing.total_marks_obtained
            old_components = existing.component_marks
            existing.component_marks = component_marks
            existing.total_marks_obtained = total
            existing.is_absent = is_absent
            existing.is_exempted = is_exempted
            existing.entered_by = entered_by

            # Create transactional outbox event
            evt = _build_outbox(
                event_type="MarksEntered",
                topic="exams.marks",
                payload={
                    "event_id": str(uuid.uuid4()),
                    "event_version": "v1",
                    "payload": {
                        "entry_id": existing.id,
                        "tenant_id": tenant_id,
                        "subject_exam_id": subject_exam_id,
                        "student_id": student_id,
                        "total_marks_obtained": total,
                        "is_absent": is_absent,
                        "is_exempted": is_exempted,
                        "version": existing.version,
                    }
                }
            )
            self.db.add(evt)

            try:
                self.db.commit()
            except StaleDataError:
                self.db.rollback()
                raise ValueError("CONCURRENCY_ERROR")

            self._record_marks_audit(
                existing, old_marks, total, old_components, component_marks,
                existing.entry_status.value, existing.entry_status.value,
                entered_by, "MARKS_EDIT", "Marks updated",
            )
            _log_examination_operation("enter_marks", "SUCCESS", "MarksEntry", existing.id, tenant_id, start_time, correlation_id)
            return self.marks_repo.get_entry_by_id(existing.id, tenant_id)
        else:
            entry = MarksEntryModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id,
                exam_session_id=subject_exam.exam_session_id,
                subject_exam_id=subject_exam_id, student_id=student_id,
                component_marks=component_marks, total_marks_obtained=total,
                is_absent=is_absent, is_exempted=is_exempted,
                entry_status=MarksEntryStatus.DRAFT, entered_by=entered_by,
            )
            self.db.add(entry)

            # Create transactional outbox event
            evt = _build_outbox(
                event_type="MarksEntered",
                topic="exams.marks",
                payload={
                    "event_id": str(uuid.uuid4()),
                    "event_version": "v1",
                    "payload": {
                        "entry_id": entry.id,
                        "tenant_id": tenant_id,
                        "subject_exam_id": subject_exam_id,
                        "student_id": student_id,
                        "total_marks_obtained": total,
                        "is_absent": is_absent,
                        "is_exempted": is_exempted,
                        "version": 1,
                    }
                }
            )
            self.db.add(evt)

            try:
                self.db.commit()
            except StaleDataError:
                self.db.rollback()
                raise ValueError("CONCURRENCY_ERROR")

            self._record_marks_audit(
                entry, None, total, None, component_marks,
                None, MarksEntryStatus.DRAFT.value,
                entered_by, "MARKS_EDIT", "Initial marks entry",
            )
            _log_examination_operation("enter_marks", "SUCCESS", "MarksEntry", entry.id, tenant_id, start_time, correlation_id)
            return self.marks_repo.get_entry_by_id(entry.id, tenant_id)

    def submit_marks(self, tenant_id: str, subject_exam_id: str, submitted_by: str, correlation_id: Optional[str] = None) -> int:
        """Bulk-submit all DRAFT marks for a subject exam → SUBMITTED."""
        from sqlalchemy.orm.exc import StaleDataError
        start_time = time_module.time()
        entries = self.marks_repo.list_by_subject_exam(subject_exam_id, tenant_id)
        count = 0
        for entry in entries:
            if entry.entry_status == MarksEntryStatus.DRAFT:
                old_status = entry.entry_status.value
                entry.entry_status = MarksEntryStatus.SUBMITTED
                
                # Add outbox event
                evt = _build_outbox(
                    event_type="MarksEntered",
                    topic="exams.marks",
                    payload={
                        "event_id": str(uuid.uuid4()),
                        "event_version": "v1",
                        "payload": {
                            "entry_id": entry.id,
                            "tenant_id": tenant_id,
                            "subject_exam_id": subject_exam_id,
                            "student_id": entry.student_id,
                            "status": "SUBMITTED",
                        }
                    }
                )
                self.db.add(evt)

                # Add audit log
                audit = MarksAuditModel(
                    id=str(uuid.uuid4()),
                    tenant_id=entry.tenant_id,
                    marks_entry_id=entry.id,
                    old_marks=entry.total_marks_obtained, new_marks=entry.total_marks_obtained,
                    old_component_marks=entry.component_marks, new_component_marks=entry.component_marks,
                    old_status=old_status, new_status=MarksEntryStatus.SUBMITTED.value,
                    changed_by=submitted_by, changed_at=datetime.utcnow(),
                    reason="Marks submitted for review", change_type="STATUS_CHANGE",
                )
                self.db.add(audit)
                count += 1

        if count > 0:
            try:
                self.db.commit()
            except StaleDataError:
                self.db.rollback()
                raise ValueError("CONCURRENCY_ERROR")

        _log_examination_operation("submit_marks", "SUCCESS", "SubjectExam", subject_exam_id, tenant_id, start_time, correlation_id)
        return count

    def lock_marks(self, tenant_id: str, subject_exam_id: str, locked_by: str, correlation_id: Optional[str] = None) -> int:
        """Lock all FINALIZED marks — no further edits allowed."""
        from sqlalchemy.orm.exc import StaleDataError
        start_time = time_module.time()
        entries = self.marks_repo.list_by_subject_exam(subject_exam_id, tenant_id)
        count = 0
        for entry in entries:
            if entry.entry_status == MarksEntryStatus.FINALIZED:
                old_status = entry.entry_status.value
                entry.entry_status = MarksEntryStatus.LOCKED
                entry.locked_by = locked_by
                entry.locked_at = datetime.utcnow()
                
                # Add outbox event
                evt = _build_outbox(
                    event_type="MarksLocked",
                    topic="exams.marks",
                    payload={
                        "event_id": str(uuid.uuid4()),
                        "event_version": "v1",
                        "payload": {
                            "entry_id": entry.id,
                            "tenant_id": tenant_id,
                            "locked_by": locked_by,
                            "locked_at": entry.locked_at.isoformat(),
                        }
                    }
                )
                self.db.add(evt)

                # Add audit log
                audit = MarksAuditModel(
                    id=str(uuid.uuid4()),
                    tenant_id=entry.tenant_id,
                    marks_entry_id=entry.id,
                    old_marks=entry.total_marks_obtained, new_marks=entry.total_marks_obtained,
                    old_component_marks=entry.component_marks, new_component_marks=entry.component_marks,
                    old_status=old_status, new_status=MarksEntryStatus.LOCKED.value,
                    changed_by=locked_by, changed_at=datetime.utcnow(),
                    reason="Marks locked — no further edits", change_type="LOCK",
                )
                self.db.add(audit)
                count += 1

        if count > 0:
            try:
                self.db.commit()
            except StaleDataError:
                self.db.rollback()
                raise ValueError("CONCURRENCY_ERROR")

        _log_examination_operation("lock_marks", "SUCCESS", "SubjectExam", subject_exam_id, tenant_id, start_time, correlation_id)
        return count

    # ── Moderation ────────────────────────────────────────────
    def request_moderation(
        self, tenant_id: str, marks_entry_id: str, requested_by: str,
        reason: str, proposed_marks: Optional[float] = None,
        version: Optional[int] = None,
    ) -> ModerationRequestModel:
        entry = self.marks_repo.get_entry_by_id(marks_entry_id, tenant_id)
        if not entry:
            raise ValueError("Marks entry not found")
        if entry.entry_status == MarksEntryStatus.LOCKED:
            raise ValueError("Cannot request moderation on LOCKED marks")
            
        # Concurrency verification of MarksEntry version
        if version is not None and entry.version != version:
            raise ValueError("CONCURRENCY_ERROR")

        req = ModerationRequestModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id,
            marks_entry_id=marks_entry_id, requested_by=requested_by,
            requested_at=datetime.utcnow(), reason=reason,
            original_marks=entry.total_marks_obtained,
            proposed_marks=proposed_marks,
            decision=ModerationDecision.PENDING,
        )
        self.marks_repo.save_moderation(req)
        return req

    def decide_moderation(
        self, tenant_id: str, moderation_request_id: str, decided_by: str,
        decision: ModerationDecision, decision_remarks: Optional[str] = None,
        approved_marks: Optional[float] = None,
        version: Optional[int] = None,
        entry_version: Optional[int] = None,
        correlation_id: Optional[str] = None,
    ) -> ModerationRequestModel:
        from sqlalchemy.orm.exc import StaleDataError
        start_time = time_module.time()
        req = self.marks_repo.get_moderation_by_id(moderation_request_id, tenant_id)
        if not req:
            raise ValueError("Moderation request not found")
        if req.decision != ModerationDecision.PENDING:
            raise ValueError(f"Moderation already decided: {req.decision}")

        # Concurrency checks
        if version is not None and req.version != version:
            raise ValueError("CONCURRENCY_ERROR")

        req.decision = decision
        req.decided_by = decided_by
        req.decided_at = datetime.utcnow()
        req.decision_remarks = decision_remarks

        if decision == ModerationDecision.APPROVED and approved_marks is not None:
            entry = self.marks_repo.get_entry_by_id(req.marks_entry_id, tenant_id)
            if entry:
                if entry_version is not None and entry.version != entry_version:
                    raise ValueError("CONCURRENCY_ERROR")
                old_marks = entry.total_marks_obtained
                entry.total_marks_obtained = approved_marks
                entry.moderated_by = decided_by
                entry.entry_status = MarksEntryStatus.MODERATED
                
                # Record audit trail
                audit = MarksAuditModel(
                    id=str(uuid.uuid4()),
                    tenant_id=entry.tenant_id,
                    marks_entry_id=entry.id,
                    old_marks=old_marks, new_marks=approved_marks,
                    old_component_marks=None, new_component_marks=None,
                    old_status=MarksEntryStatus.SUBMITTED.value, new_status=MarksEntryStatus.MODERATED.value,
                    changed_by=decided_by, changed_at=datetime.utcnow(),
                    reason=f"Moderation approved: {decision_remarks}", change_type="MODERATION",
                )
                self.db.add(audit)

        # Emit outbox event
        evt = _build_outbox(
            event_type="MarksModerated",
            topic="exams.marks",
            payload={
                "event_id": str(uuid.uuid4()),
                "event_version": "v1",
                "payload": {
                    "moderation_request_id": req.id,
                    "tenant_id": tenant_id,
                    "marks_entry_id": req.marks_entry_id,
                    "decision": decision.value,
                    "decided_by": decided_by,
                    "approved_marks": approved_marks,
                    "version": req.version,
                }
            }
        )
        self.db.add(evt)

        try:
            self.db.commit()
        except StaleDataError:
            self.db.rollback()
            raise ValueError("CONCURRENCY_ERROR")

        _log_examination_operation("decide_moderation", "SUCCESS", "ModerationRequest", req.id, tenant_id, start_time, correlation_id)
        return req

    # ── Results Computation ───────────────────────────────────
    def compute_student_result(
        self, tenant_id: str, exam_session_id: str, student_id: str,
        class_id: str, section_id: str, grade_scale_id: str,
        exam_date: Optional[date] = None,
        expected_version: Optional[int] = None,
    ) -> StudentResultModel:
        """Aggregate marks → compute percentage, grade, GPA for one student."""
        from sqlalchemy.orm.exc import StaleDataError
        session = self.session_repo.get_by_id(exam_session_id, tenant_id)
        if not session:
            raise ValueError("Exam session not found")
        if session.status == ExamSessionStatus.PUBLISHED:
            raise ValueError("Cannot recompute published results")

        # Check approval locking
        approval = self.result_repo.get_approval(exam_session_id, section_id, tenant_id)
        if approval and approval.approval_status in [ResultApprovalStatus.APPROVED, ResultApprovalStatus.PENDING_HOD, ResultApprovalStatus.PENDING_PRINCIPAL]:
            raise ValueError("Cannot compute results: publication workflow is active or approved")

        boundaries = self.grade_repo.get_active_scale(grade_scale_id, tenant_id, exam_date)
        engine = GradeEngine(boundaries)

        subject_exams = self.assessment_repo.list_subject_exams(exam_session_id, tenant_id, section_id)
        marks_entries = self.marks_repo.list_by_student_session(student_id, exam_session_id, tenant_id)
        marks_by_subject = {m.subject_exam_id: m for m in marks_entries}

        total_obtained = 0.0
        total_possible = 0.0
        subject_breakdown = []
        failed_count = 0
        gpa_inputs = []

        for se in subject_exams:
            entry = marks_by_subject.get(se.id)
            obtained = 0.0
            is_absent = False
            is_exempted = False
            if entry:
                obtained = entry.total_marks_obtained or 0.0
                is_absent = entry.is_absent
                is_exempted = entry.is_exempted
            template = self.assessment_repo.get_template_by_id(se.template_id, tenant_id) if se.template_id else None
            max_marks = template.total_marks if template else 100.0
            pass_marks = template.pass_marks if template else 35.0
            sub_pct = round((obtained / max_marks) * 100, 2) if max_marks > 0 and not is_absent else 0.0
            grade_label, grade_points, is_passing, remarks = engine.lookup(sub_pct) if not is_absent else ("ABS", 0.0, False, "Absent")
            if not is_exempted:
                total_obtained += obtained
                total_possible += max_marks
                if not is_passing and not is_absent:
                    failed_count += 1
                gpa_inputs.append({"grade_points": grade_points, "credit_hours": se.credit_hours})
            subject_breakdown.append({
                "subject_id": se.subject_id, "subject_name": se.subject_name,
                "marks_obtained": obtained, "max_marks": max_marks,
                "percentage": sub_pct, "grade": grade_label,
                "grade_points": grade_points, "is_passing": is_passing,
                "is_absent": is_absent, "is_exempted": is_exempted,
                "credit_hours": se.credit_hours, "credit_source": se.credit_source.value,
                "is_mandatory": se.is_mandatory,
            })

        overall_pct = round((total_obtained / total_possible) * 100, 2) if total_possible > 0 else 0.0
        overall_grade, overall_gp, overall_pass, _ = engine.lookup(overall_pct)
        gpa = engine.compute_gpa(gpa_inputs)

        # Immutable Result Versioning: Check for existing result to archive
        existing = self.result_repo.get_result(exam_session_id, student_id, tenant_id)
        if existing:
            # Check version mismatch for optimistic concurrency
            if expected_version is not None and existing.version != expected_version:
                raise ValueError("CONCURRENCY_ERROR")

            new_version = existing.result_version + 1
            prev_id = existing.id

            # Archive the previous version: soft delete it
            existing.is_deleted = True
            existing.deleted_at = datetime.utcnow()
            self.db.add(existing)
            try:
                self.db.commit()
            except StaleDataError:
                self.db.rollback()
                raise ValueError("CONCURRENCY_ERROR")
        else:
            new_version = 1
            prev_id = None

        result = StudentResultModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id,
            exam_session_id=exam_session_id, student_id=student_id,
            class_id=class_id, section_id=section_id,
            result_version=new_version, previous_result_id=prev_id,
            subject_breakdown=subject_breakdown,
            total_marks_obtained=total_obtained, total_marks_possible=total_possible,
            percentage=overall_pct, gpa=gpa, grade=overall_grade,
            failed_subject_count=failed_count, computed_at=datetime.utcnow(),
        )
        self.result_repo.save_result(result)
        return result

    def compute_section_results(
        self, tenant_id: str, exam_session_id: str,
        class_id: str, section_id: str, grade_scale_id: str,
        student_ids: List[str],
        correlation_id: Optional[str] = None,
    ) -> List[StudentResultModel]:
        """Batch compute for all students in a section and assign ranks (guarded by lock)."""
        from sqlalchemy.orm.exc import StaleDataError
        start_time = time_module.time()
        lock_key = f"exams:compute:{tenant_id}:{exam_session_id}:{section_id}"
        
        with _get_distributed_lock(lock_key, expire_seconds=30):
            session = self.session_repo.get_by_id(exam_session_id, tenant_id)
            if not session:
                raise ValueError("Exam session not found")
            if session.status == ExamSessionStatus.PUBLISHED:
                raise ValueError("Cannot recompute published results")

            # Check workflow lock
            approval = self.result_repo.get_approval(exam_session_id, section_id, tenant_id)
            if approval and approval.approval_status in [ResultApprovalStatus.APPROVED, ResultApprovalStatus.PENDING_HOD, ResultApprovalStatus.PENDING_PRINCIPAL]:
                raise ValueError("Cannot compute results: publication workflow is active or approved")

            results = []
            for sid in student_ids:
                r = self.compute_student_result(
                    tenant_id, exam_session_id, sid, class_id, section_id,
                    grade_scale_id, session.start_date,
                )
                results.append(r)
                
            # Assign ranks per configured policy
            results = RankingEngine.assign_ranks(results, session.ranking_policy)
            
            # Emit ResultsComputed outbox event
            evt = _build_outbox(
                event_type="ResultsComputed",
                topic="exams.results",
                payload={
                    "event_id": str(uuid.uuid4()),
                    "event_version": "v1",
                    "payload": {
                        "exam_session_id": exam_session_id,
                        "class_id": class_id,
                        "section_id": section_id,
                        "tenant_id": tenant_id,
                        "student_count": len(results),
                    }
                }
            )
            self.db.add(evt)
            
            try:
                self.db.commit()
            except StaleDataError:
                self.db.rollback()
                raise ValueError("CONCURRENCY_ERROR")

            self._audit(tenant_id, "ExamSessionModel", exam_session_id, "UPDATE",
                        f"Computed results for {len(results)} students in section {section_id}")
            _log_examination_operation("compute_section_results", "SUCCESS", "Section", section_id, tenant_id, start_time, correlation_id)
            return results

    def apply_promotion_rules(
        self, tenant_id: str, exam_session_id: str,
        academic_year: str, class_id: str, section_id: str,
    ) -> List[StudentResultModel]:
        """Apply promotion/detention logic to computed results."""
        from sqlalchemy.orm.exc import StaleDataError
        results = self.result_repo.list_section_results(exam_session_id, section_id, tenant_id)
        rule = self.grade_repo.get_promotion_rule(tenant_id, academic_year, class_id)
        engine = PromotionEngine(rule)
        for result in results:
            attendance_pct = self.attendance.get_attendance_percentage(
                result.student_id, tenant_id, academic_year,
            )
            sub_breakdown = result.subject_breakdown or []
            status, is_promoted, is_detained, remarks = engine.evaluate(
                result.student_id, sub_breakdown, attendance_pct,
            )
            result.result_status = status
            result.is_promoted = is_promoted
            result.is_detained = is_detained
            result.remarks = remarks
        try:
            self.db.commit()
        except StaleDataError:
            self.db.rollback()
            raise ValueError("CONCURRENCY_ERROR")
        return results

    # ── Result Publication Workflow ───────────────────────────
    def submit_for_approval(
        self, tenant_id: str, exam_session_id: str, section_id: str, submitted_by: str,
        correlation_id: Optional[str] = None,
    ) -> ResultPublicationApprovalModel:
        """Teacher submits section results for HOD approval."""
        start_time = time_module.time()
        lock_key = f"exams:workflow:{tenant_id}:{exam_session_id}:{section_id}"
        with _get_distributed_lock(lock_key, expire_seconds=30):
            existing = self.result_repo.get_approval(exam_session_id, section_id, tenant_id)
            if existing:
                raise ValueError(f"Approval already submitted, status: {existing.approval_status}")
            approval = ResultPublicationApprovalModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id,
                exam_session_id=exam_session_id, section_id=section_id,
                submitted_by=submitted_by, submitted_at=datetime.utcnow(),
                approval_status=ResultApprovalStatus.PENDING_HOD,
            )
            self.result_repo.save_approval(approval)
            self._audit(tenant_id, "ResultPublicationApprovalModel", approval.id, "CREATE",
                        f"Submitted for HOD approval: section {section_id}")
            _log_examination_operation("submit_for_approval", "SUCCESS", "Approval", approval.id, tenant_id, start_time, correlation_id)
            return approval

    def hod_approve(
        self, tenant_id: str, exam_session_id: str, section_id: str, hod_id: str,
        remarks: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> ResultPublicationApprovalModel:
        from sqlalchemy.orm.exc import StaleDataError
        start_time = time_module.time()
        lock_key = f"exams:workflow:{tenant_id}:{exam_session_id}:{section_id}"
        with _get_distributed_lock(lock_key, expire_seconds=30):
            approval = self.result_repo.get_approval(exam_session_id, section_id, tenant_id)
            if not approval:
                raise ValueError("Approval record not found")
            if approval.approval_status != ResultApprovalStatus.PENDING_HOD:
                raise ValueError(f"Not in PENDING_HOD status: {approval.approval_status}")
            approval.hod_id = hod_id
            approval.hod_approved_at = datetime.utcnow()
            approval.hod_remarks = remarks
            approval.approval_status = ResultApprovalStatus.PENDING_PRINCIPAL
            try:
                self.db.commit()
            except StaleDataError:
                self.db.rollback()
                raise ValueError("CONCURRENCY_ERROR")
            self._audit(tenant_id, "ResultPublicationApprovalModel", approval.id, "UPDATE",
                        f"HOD approved — forwarded to Principal")
            _log_examination_operation("hod_approve", "SUCCESS", "Approval", approval.id, tenant_id, start_time, correlation_id)
            return approval

    def principal_approve_and_publish(
        self, tenant_id: str, exam_session_id: str, section_id: str, principal_id: str,
        remarks: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> ResultPublicationApprovalModel:
        from sqlalchemy.orm.exc import StaleDataError
        start_time = time_module.time()
        lock_key = f"exams:workflow:{tenant_id}:{exam_session_id}:{section_id}"
        with _get_distributed_lock(lock_key, expire_seconds=30):
            approval = self.result_repo.get_approval(exam_session_id, section_id, tenant_id)
            if not approval:
                raise ValueError("Approval record not found")
            if approval.approval_status != ResultApprovalStatus.PENDING_PRINCIPAL:
                raise ValueError(f"Not in PENDING_PRINCIPAL status: {approval.approval_status}")
            approval.principal_id = principal_id
            approval.principal_approved_at = datetime.utcnow()
            approval.principal_remarks = remarks
            approval.approval_status = ResultApprovalStatus.APPROVED
            
            # Transition exam session → PUBLISHED
            session = self.session_repo.get_by_id(exam_session_id, tenant_id)
            if session:
                session.status = ExamSessionStatus.PUBLISHED
                session.result_published_at = datetime.utcnow()
                
            # Emit ResultsPublished outbox event
            evt = _build_outbox(
                event_type="ResultsPublished",
                topic="exams.results",
                payload={
                    "event_id": str(uuid.uuid4()),
                    "event_version": "v1",
                    "payload": {
                        "exam_session_id": exam_session_id,
                        "section_id": section_id,
                        "tenant_id": tenant_id,
                        "principal_id": principal_id,
                        "published_at": datetime.utcnow().isoformat(),
                    }
                }
            )
            self.db.add(evt)
            
            try:
                self.db.commit()
            except StaleDataError:
                self.db.rollback()
                raise ValueError("CONCURRENCY_ERROR")
            self._audit(tenant_id, "ResultPublicationApprovalModel", approval.id, "UPDATE",
                        "Principal approved — results published")
            _log_examination_operation("principal_approve_and_publish", "SUCCESS", "Approval", approval.id, tenant_id, start_time, correlation_id)
            return approval

    # ── Report Cards ──────────────────────────────────────────
    def generate_report_card(
        self, tenant_id: str, exam_session_id: str, student_id: str, generated_by: str,
        correlation_id: Optional[str] = None,
    ) -> ReportCardModel:
        from sqlalchemy.orm.exc import StaleDataError
        start_time = time_module.time()
        lock_key = f"exams:report_card:{tenant_id}:{exam_session_id}:{student_id}"
        with _get_distributed_lock(lock_key, expire_seconds=30):
            result = self.result_repo.get_result(exam_session_id, student_id, tenant_id)
            if not result:
                raise ValueError(f"No computed result for student {student_id}")
            session = self.session_repo.get_by_id(exam_session_id, tenant_id)

            existing = self.result_repo.get_report_card(exam_session_id, student_id, tenant_id)
            if existing and existing.is_published:
                raise ValueError("Cannot regenerate a published report card")
                
            version = (existing.version + 1) if existing else 1

            snapshot = {
                "student_id": student_id,
                "exam_session_id": exam_session_id,
                "session_name": session.name if session else "",
                "academic_year": session.academic_year if session else "",
                "term": session.term if session else "",
                "percentage": result.percentage,
                "grade": result.grade,
                "gpa": result.gpa,
                "rank_in_section": result.rank_in_section,
                "result_status": result.result_status.value if result.result_status else None,
                "is_promoted": result.is_promoted,
                "subject_breakdown": result.subject_breakdown,
                "generated_at": datetime.utcnow().isoformat(),
                "generated_by": generated_by,
            }
            
            if existing:
                self.db.delete(existing)
                
            card = ReportCardModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id,
                exam_session_id=exam_session_id, student_id=student_id,
                version=version, generated_from_result_version=result.result_version,
                generated_at=datetime.utcnow(), generated_by=generated_by,
                data_snapshot=snapshot, is_published=False,
            )
            self.result_repo.save_report_card(card)
            
            # Emit outbox event
            evt = _build_outbox(
                event_type="ReportCardGenerated",
                topic="exams.report_cards",
                payload={
                    "event_id": str(uuid.uuid4()),
                    "event_version": "v1",
                    "payload": {
                        "report_card_id": card.id,
                        "tenant_id": tenant_id,
                        "exam_session_id": exam_session_id,
                        "student_id": student_id,
                        "version": version,
                    }
                }
            )
            self.db.add(evt)
            
            try:
                self.db.commit()
            except StaleDataError:
                self.db.rollback()
                raise ValueError("CONCURRENCY_ERROR")

            self._audit(tenant_id, "ReportCardModel", card.id, "CREATE",
                        f"Report card v{version} generated for student {student_id}")
            _log_examination_operation("generate_report_card", "SUCCESS", "ReportCard", card.id, tenant_id, start_time, correlation_id)
            return self.result_repo.get_report_card(exam_session_id, student_id, tenant_id)

    def publish_report_cards(
        self, tenant_id: str, exam_session_id: str, published_by: str,
        correlation_id: Optional[str] = None,
    ) -> int:
        from sqlalchemy.orm.exc import StaleDataError
        start_time = time_module.time()
        lock_key = f"exams:publish:{tenant_id}:{exam_session_id}"
        with _get_distributed_lock(lock_key, expire_seconds=30):
            results = self.result_repo.list_session_results(exam_session_id, tenant_id)
            count = 0
            for result in results:
                card = self.result_repo.get_report_card(exam_session_id, result.student_id, tenant_id)
                if card and not card.is_published:
                    card.is_published = True
                    card.published_at = datetime.utcnow()
                    
                    # Emit outbox event
                    evt = _build_outbox(
                        event_type="ReportCardPublished",
                        topic="exams.report_cards",
                        payload={
                            "event_id": str(uuid.uuid4()),
                            "event_version": "v1",
                            "payload": {
                                "report_card_id": card.id,
                                "tenant_id": tenant_id,
                                "exam_session_id": exam_session_id,
                                "student_id": card.student_id,
                            }
                        }
                    )
                    self.db.add(evt)
                    count += 1
            try:
                self.db.commit()
            except StaleDataError:
                self.db.rollback()
                raise ValueError("CONCURRENCY_ERROR")
            self._audit(tenant_id, "ExamSessionModel", exam_session_id, "UPDATE",
                        f"Published {count} report cards")
            _log_examination_operation("publish_report_cards", "SUCCESS", "Session", exam_session_id, tenant_id, start_time, correlation_id)
            return count

    # ── Transcripts ───────────────────────────────────────────
    def generate_transcript(
        self, tenant_id: str, student_id: str, academic_year: str,
        exam_session_ids: List[str], generated_by: str, is_official: bool = False,
        correlation_id: Optional[str] = None,
    ) -> TranscriptModel:
        from sqlalchemy.orm.exc import StaleDataError
        start_time = time_module.time()
        lock_key = f"exams:transcript:{tenant_id}:{student_id}"
        with _get_distributed_lock(lock_key, expire_seconds=30):
            all_results = []
            total_gpa_sum = 0.0
            term_count = 0
            for sid in exam_session_ids:
                result = self.result_repo.get_result(sid, student_id, tenant_id)
                session = self.session_repo.get_by_id(sid, tenant_id)
                if result and session:
                    all_results.append({
                        "exam_session_id": sid,
                        "session_name": session.name,
                        "term": session.term,
                        "session_type": session.session_type.value,
                        "percentage": result.percentage,
                        "grade": result.grade,
                        "gpa": result.gpa,
                        "result_status": result.result_status.value if result.result_status else None,
                        "subject_breakdown": result.subject_breakdown,
                    })
                    if result.gpa is not None:
                        total_gpa_sum += result.gpa
                        term_count += 1

            cgpa = round(total_gpa_sum / term_count, 2) if term_count > 0 else None
            official_number = f"TRN-{academic_year[:4]}-{str(uuid.uuid4())[:8].upper()}" if is_official else None

            transcript = TranscriptModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id,
                student_id=student_id, academic_year=academic_year,
                official_number=official_number,
                cumulative_gpa=all_results[-1]["gpa"] if all_results else None,
                cumulative_cgpa=cgpa,
                data_snapshot={"academic_year": academic_year, "sessions": all_results,
                               "cumulative_cgpa": cgpa},
                generated_at=datetime.utcnow(), generated_by=generated_by,
                is_official=is_official,
                issued_at=datetime.utcnow() if is_official else None,
            )
            self.result_repo.save_transcript(transcript)
            
            # Emit outbox event
            evt = _build_outbox(
                event_type="TranscriptIssued",
                topic="exams.transcripts",
                payload={
                    "event_id": str(uuid.uuid4()),
                    "event_version": "v1",
                    "payload": {
                        "transcript_id": transcript.id,
                        "tenant_id": tenant_id,
                        "student_id": student_id,
                        "is_official": is_official,
                        "issued_at": transcript.issued_at.isoformat() if transcript.issued_at else None,
                    }
                }
            )
            self.db.add(evt)
            
            try:
                self.db.commit()
            except StaleDataError:
                self.db.rollback()
                raise ValueError("CONCURRENCY_ERROR")

            self._audit(tenant_id, "TranscriptModel", transcript.id, "CREATE",
                        f"Transcript generated for student {student_id}")
            _log_examination_operation("generate_transcript", "SUCCESS", "Transcript", transcript.id, tenant_id, start_time, correlation_id)
            return transcript

    # ── Analytics (CTO mandate #12) ───────────────────────────
    def get_rank_analytics(
        self, tenant_id: str, exam_session_id: str, section_id: str,
    ) -> Dict[str, Any]:
        results = self.result_repo.list_section_results(exam_session_id, section_id, tenant_id)
        if not results:
            return {"section_id": section_id, "student_count": 0}

        sorted_results = sorted(results, key=lambda r: r.percentage or 0, reverse=True)
        pass_count = sum(1 for r in results if r.result_status == StudentResultStatus.PASS)
        fail_count = sum(1 for r in results if r.result_status == StudentResultStatus.FAIL)
        compartment_count = sum(1 for r in results if r.result_status == StudentResultStatus.COMPARTMENT)
        percentages = [r.percentage or 0 for r in results]
        avg_pct = round(sum(percentages) / len(percentages), 2) if percentages else 0

        grade_histogram: Dict[str, int] = {}
        for r in results:
            grade_histogram[r.grade or "N/A"] = grade_histogram.get(r.grade or "N/A", 0) + 1

        topper_list = [
            {"student_id": r.student_id, "percentage": r.percentage,
             "grade": r.grade, "rank": r.rank_in_section}
            for r in sorted_results[:10]
        ]

        return {
            "section_id": section_id,
            "student_count": len(results),
            "pass_count": pass_count,
            "fail_count": fail_count,
            "compartment_count": compartment_count,
            "pass_percentage": round((pass_count / len(results)) * 100, 2),
            "average_percentage": avg_pct,
            "highest_percentage": max(percentages),
            "lowest_percentage": min(percentages),
            "grade_histogram": grade_histogram,
            "topper_list": topper_list,
        }

    def recompute_results(
        self, tenant_id: str, exam_session_id: str, section_id: str,
        class_id: str, grade_scale_id: str, student_ids: List[str],
        correlation_id: Optional[str] = None,
    ) -> List[StudentResultModel]:
        """Explicit recompute trigger — useful after moderation (CTO API addition)."""
        start_time = time_module.time()
        res = self.compute_section_results(
            tenant_id, exam_session_id, class_id, section_id, grade_scale_id, student_ids, correlation_id=correlation_id
        )
        
        # Emit GpaRecalculated outbox event
        evt = _build_outbox(
            event_type="GpaRecalculated",
            topic="exams.gpa_audit",
            payload={
                "event_id": str(uuid.uuid4()),
                "event_version": "v1",
                "payload": {
                    "exam_session_id": exam_session_id,
                    "section_id": section_id,
                    "tenant_id": tenant_id,
                    "student_ids": student_ids,
                }
            }
        )
        self.db.add(evt)
        try:
            self.db.commit()
        except StaleDataError:
            self.db.rollback()
            raise ValueError("CONCURRENCY_ERROR")
            
        _log_examination_operation("recompute_results", "SUCCESS", "Section", section_id, tenant_id, start_time, correlation_id)
        return res
