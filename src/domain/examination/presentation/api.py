from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from src.domain.examination.application.services import ExaminationService
from src.domain.examination.presentation.schemas import (
    ExamSessionCreateSchema, ExamSessionResponseSchema,
    AssessmentTemplateCreateSchema, AssessmentTemplateResponseSchema,
    SubjectExamCreateSchema, SubjectExamResponseSchema,
    MarksEntryCreateSchema, MarksEntryResponseSchema,
    GradeBoundaryCreateSchema,
    PromotionRuleCreateSchema,
    ComputeResultsSchema, StudentResultResponseSchema,
    SubmitForApprovalSchema, HODApproveSchema, PrincipalApproveSchema, ApprovalResponseSchema,
    GenerateReportCardsSchema, ReportCardResponseSchema,
    GenerateTranscriptSchema, TranscriptResponseSchema,
    ModerationRequestCreateSchema, ModerationResponseSchema, ModerationDecideSchema,
    LockMarksSchema, RecomputeResultsSchema, AnalyticsResponseSchema,
)
from src.shared.domain.enums import ModerationDecision
from src.shared.events.outbox import SessionLocal
from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext

router = APIRouter(prefix="/api/v1/examination", tags=["Examination, Grading & Report Card Engine"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _handle_exception(e: Exception):
    err_str = str(e)
    if "CONCURRENCY_ERROR" in err_str or "stale" in err_str.lower() or "conflict" in err_str.lower():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Concurrency conflict: The record was modified by another request. Please reload."
        )
    if "LOCK_CONTENTION" in err_str or "lock" in err_str.lower():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Lock contention: Operation is already in progress."
        )
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=err_str)


# ════════════════════════════════════════════════════════════
# 1. Exam Sessions
# ════════════════════════════════════════════════════════════

@router.post("/sessions", response_model=ExamSessionResponseSchema, status_code=status.HTTP_201_CREATED)
def create_exam_session(
    req: ExamSessionCreateSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        session = svc.create_exam_session(
            tenant_id=tenant_id, campus_id=req.campus_id,
            academic_year=req.academic_year, term=req.term, name=req.name,
            session_type=req.session_type, start_date=req.start_date, end_date=req.end_date,
            ranking_policy=req.ranking_policy, grade_scale_id=req.grade_scale_id,
        )
        return session
    except Exception as e:
        _handle_exception(e)


@router.get("/sessions", response_model=List[ExamSessionResponseSchema])
def list_exam_sessions(
    campus_id: str = Query(...),
    academic_year: Optional[str] = Query(default=None),
    term: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_auth),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    return svc.list_exam_sessions(tenant_id, campus_id, academic_year, term)


@router.get("/sessions/{session_id}", response_model=ExamSessionResponseSchema)
def get_exam_session(
    session_id: str,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_auth),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    session = svc.session_repo.get_by_id(session_id, tenant_id)
    if not session:
        raise HTTPException(status_code=404, detail="Exam session not found")
    return session


@router.patch("/sessions/{session_id}/schedule", response_model=ExamSessionResponseSchema)
def schedule_exam_session(
    session_id: str,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        return svc.schedule_exam_session(session_id, tenant_id)
    except Exception as e:
        _handle_exception(e)


# ════════════════════════════════════════════════════════════
# 2. Assessment Templates
# ════════════════════════════════════════════════════════════

@router.post("/templates", response_model=AssessmentTemplateResponseSchema, status_code=status.HTTP_201_CREATED)
def create_assessment_template(
    req: AssessmentTemplateCreateSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        comps = [c.model_dump() for c in req.components] if req.components else None
        return svc.create_assessment_template(
            tenant_id=tenant_id, name=req.name, total_marks=req.total_marks,
            pass_marks=req.pass_marks, description=req.description, components=comps,
        )
    except Exception as e:
        _handle_exception(e)


@router.get("/templates", response_model=List[AssessmentTemplateResponseSchema])
def list_templates(
    db: Session = Depends(get_db),
    claims: dict = Depends(require_auth),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    return svc.assessment_repo.list_templates(tenant_id)


# ════════════════════════════════════════════════════════════
# 3. Subject Exams
# ════════════════════════════════════════════════════════════

@router.post("/sessions/{session_id}/subject-exams",
             response_model=SubjectExamResponseSchema, status_code=status.HTTP_201_CREATED)
def add_subject_exam(
    session_id: str,
    req: SubjectExamCreateSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        return svc.add_subject_exam(
            tenant_id=tenant_id, exam_session_id=session_id,
            subject_id=req.subject_id, subject_name=req.subject_name,
            class_id=req.class_id, section_id=req.section_id,
            credit_hours=req.credit_hours, credit_source=req.credit_source,
            template_id=req.template_id, is_mandatory=req.is_mandatory,
            exam_date=req.exam_date, duration_minutes=req.duration_minutes,
            venue=req.venue, invigilator_id=req.invigilator_id,
        )
    except Exception as e:
        _handle_exception(e)


@router.get("/sessions/{session_id}/subject-exams", response_model=List[SubjectExamResponseSchema])
def list_subject_exams(
    session_id: str,
    section_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_auth),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    return svc.assessment_repo.list_subject_exams(session_id, tenant_id, section_id)


# ════════════════════════════════════════════════════════════
# 4. Marks Entry
# ════════════════════════════════════════════════════════════

@router.post("/subject-exams/{subject_exam_id}/marks",
             response_model=MarksEntryResponseSchema, status_code=status.HTTP_201_CREATED)
def enter_marks(
    subject_exam_id: str,
    req: MarksEntryCreateSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["teacher", "admin"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        return svc.enter_marks(
            tenant_id=tenant_id, subject_exam_id=subject_exam_id,
            student_id=req.student_id, component_marks=req.component_marks,
            entered_by=req.entered_by, is_absent=req.is_absent, is_exempted=req.is_exempted,
            version=req.version,
        )
    except Exception as e:
        _handle_exception(e)


@router.get("/subject-exams/{subject_exam_id}/marks", response_model=List[MarksEntryResponseSchema])
def list_marks(
    subject_exam_id: str,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_auth),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    return svc.marks_repo.list_by_subject_exam(subject_exam_id, tenant_id)


@router.post("/subject-exams/{subject_exam_id}/submit")
def submit_marks(
    subject_exam_id: str,
    submitted_by: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["teacher", "admin"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        count = svc.submit_marks(tenant_id, subject_exam_id, submitted_by)
        return {"submitted_count": count}
    except Exception as e:
        _handle_exception(e)


@router.post("/subject-exams/{subject_exam_id}/lock")
def lock_marks(
    subject_exam_id: str,
    req: LockMarksSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        count = svc.lock_marks(tenant_id, subject_exam_id, req.locked_by)
        return {"locked_count": count}
    except Exception as e:
        _handle_exception(e)


# ════════════════════════════════════════════════════════════
# 5. Grade Boundaries & Promotion Rules
# ════════════════════════════════════════════════════════════

@router.post("/grade-boundaries", status_code=status.HTTP_201_CREATED)
def configure_grade_boundary(
    req: GradeBoundaryCreateSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        b = svc.configure_grade_boundary(
            tenant_id=tenant_id, grade_scale_id=req.grade_scale_id,
            grade_scale_name=req.grade_scale_name,
            grade_scale_version=req.grade_scale_version,
            effective_from=req.effective_from, effective_to=req.effective_to,
            grade_label=req.grade_label, min_percentage=req.min_percentage,
            max_percentage=req.max_percentage, grade_points=req.grade_points,
            is_passing=req.is_passing, remarks=req.remarks,
        )
        return {"id": b.id, "grade_label": b.grade_label, "grade_scale_version": b.grade_scale_version}
    except Exception as e:
        _handle_exception(e)


@router.get("/grade-boundaries")
def list_grade_scales(
    db: Session = Depends(get_db),
    claims: dict = Depends(require_auth),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    return [
        {"id": b.id, "grade_scale_id": b.grade_scale_id, "grade_label": b.grade_label,
         "min_percentage": b.min_percentage, "max_percentage": b.max_percentage,
         "grade_points": b.grade_points, "is_passing": b.is_passing,
         "grade_scale_version": b.grade_scale_version, "effective_from": str(b.effective_from)}
        for b in svc.grade_repo.list_scales(tenant_id)
    ]


@router.post("/promotion-rules", status_code=status.HTTP_201_CREATED)
def configure_promotion_rule(
    req: PromotionRuleCreateSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        rule = svc.configure_promotion_rule(
            tenant_id=tenant_id, academic_year=req.academic_year,
            from_class_id=req.from_class_id, to_class_id=req.to_class_id,
            min_attendance_percent=req.min_attendance_percent,
            min_overall_percentage=req.min_overall_percentage,
            max_failed_subjects=req.max_failed_subjects,
            compartment_max_subjects=req.compartment_max_subjects,
            mandatory_subject_ids=req.mandatory_subject_ids,
            optional_subject_ids=req.optional_subject_ids,
        )
        return {"id": rule.id, "from_class_id": rule.from_class_id, "to_class_id": rule.to_class_id}
    except Exception as e:
        _handle_exception(e)


# ════════════════════════════════════════════════════════════
# 6. Results Computation
# ════════════════════════════════════════════════════════════

@router.post("/sessions/{session_id}/compute-results", response_model=List[StudentResultResponseSchema])
def compute_section_results(
    session_id: str,
    req: ComputeResultsSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        return svc.compute_section_results(
            tenant_id=tenant_id, exam_session_id=session_id,
            class_id=req.class_id, section_id=req.section_id,
            grade_scale_id=req.grade_scale_id, student_ids=req.student_ids,
        )
    except Exception as e:
        _handle_exception(e)


@router.post("/sessions/{session_id}/recompute-results", response_model=List[StudentResultResponseSchema])
def recompute_results(
    session_id: str,
    req: RecomputeResultsSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        return svc.recompute_results(
            tenant_id, session_id, req.section_id, req.class_id, req.grade_scale_id, req.student_ids,
        )
    except Exception as e:
        _handle_exception(e)


@router.post("/sessions/{session_id}/apply-promotion-rules", response_model=List[StudentResultResponseSchema])
def apply_promotion_rules(
    session_id: str,
    academic_year: str = Query(...),
    class_id: str = Query(...),
    section_id: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        return svc.apply_promotion_rules(tenant_id, session_id, academic_year, class_id, section_id)
    except Exception as e:
        _handle_exception(e)


@router.get("/sessions/{session_id}/results", response_model=List[StudentResultResponseSchema])
def get_session_results(
    session_id: str,
    section_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_auth),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    if section_id:
        return svc.result_repo.list_section_results(session_id, section_id, tenant_id)
    return svc.result_repo.list_session_results(session_id, tenant_id)


@router.get("/sessions/{session_id}/analytics", response_model=AnalyticsResponseSchema)
def get_analytics(
    session_id: str,
    section_id: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_auth),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    return svc.get_rank_analytics(tenant_id, session_id, section_id)


# ════════════════════════════════════════════════════════════
# 7. Result Publication Workflow (Teacher→HOD→Principal)
# ════════════════════════════════════════════════════════════

@router.post("/sessions/{session_id}/submit-for-approval", response_model=ApprovalResponseSchema,
             status_code=status.HTTP_201_CREATED)
def submit_for_approval(
    session_id: str,
    req: SubmitForApprovalSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["teacher", "admin"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        return svc.submit_for_approval(tenant_id, session_id, req.section_id, req.submitted_by)
    except Exception as e:
        _handle_exception(e)


@router.patch("/sessions/{session_id}/hod-approve", response_model=ApprovalResponseSchema)
def hod_approve(
    session_id: str,
    req: HODApproveSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["hod", "admin"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        return svc.hod_approve(tenant_id, session_id, req.section_id, req.hod_id, req.remarks)
    except Exception as e:
        _handle_exception(e)


@router.patch("/sessions/{session_id}/principal-approve", response_model=ApprovalResponseSchema)
def principal_approve(
    session_id: str,
    req: PrincipalApproveSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["principal", "admin"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        return svc.principal_approve_and_publish(
            tenant_id, session_id, req.section_id, req.principal_id, req.remarks,
        )
    except Exception as e:
        _handle_exception(e)


# ════════════════════════════════════════════════════════════
# 8. Report Cards
# ════════════════════════════════════════════════════════════

@router.post("/sessions/{session_id}/report-cards", status_code=status.HTTP_201_CREATED)
def generate_report_cards(
    session_id: str,
    req: GenerateReportCardsSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    generated = []
    errors = []
    for student_id in req.student_ids:
        try:
            card = svc.generate_report_card(tenant_id, session_id, student_id, req.generated_by)
            generated.append({"student_id": student_id, "report_card_id": card.id, "version": card.version})
        except Exception as e:
            err_str = str(e)
            if "CONCURRENCY_ERROR" in err_str or "stale" in err_str.lower() or "conflict" in err_str.lower():
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err_str)
            errors.append({"student_id": student_id, "error": err_str})
    return {"generated": generated, "errors": errors, "total": len(generated)}


@router.post("/sessions/{session_id}/publish-report-cards")
def publish_report_cards(
    session_id: str,
    published_by: str = Query(...),
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        count = svc.publish_report_cards(tenant_id, session_id, published_by)
        return {"published_count": count}
    except Exception as e:
        _handle_exception(e)


@router.get("/report-cards/{student_id}", response_model=List[ReportCardResponseSchema])
def get_student_report_cards(
    student_id: str,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_auth),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    return svc.result_repo.list_student_report_cards(student_id, tenant_id)


@router.get("/sessions/{session_id}/report-cards/{student_id}/preview")
def preview_report_card(
    session_id: str,
    student_id: str,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_auth),
):
    """Preview report card data without persisting (CTO API addition)."""
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    result = svc.result_repo.get_result(session_id, student_id, tenant_id)
    if not result:
        raise HTTPException(status_code=404, detail="No result found for student")
    session = svc.session_repo.get_by_id(session_id, tenant_id)
    return {
        "preview": True,
        "student_id": student_id,
        "session_name": session.name if session else None,
        "percentage": result.percentage,
        "grade": result.grade,
        "gpa": result.gpa,
        "rank_in_section": result.rank_in_section,
        "result_status": result.result_status.value if result.result_status else None,
        "subject_breakdown": result.subject_breakdown,
    }


# ════════════════════════════════════════════════════════════
# 9. Transcripts
# ════════════════════════════════════════════════════════════

@router.post("/transcripts", response_model=TranscriptResponseSchema, status_code=status.HTTP_201_CREATED)
def generate_transcript(
    req: GenerateTranscriptSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        return svc.generate_transcript(
            tenant_id=tenant_id, student_id=req.student_id,
            academic_year=req.academic_year, exam_session_ids=req.exam_session_ids,
            generated_by=req.generated_by, is_official=req.is_official,
        )
    except Exception as e:
        _handle_exception(e)


@router.get("/transcripts/{student_id}", response_model=List[TranscriptResponseSchema])
def get_student_transcripts(
    student_id: str,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_auth),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    return svc.result_repo.list_student_transcripts(student_id, tenant_id)


# ════════════════════════════════════════════════════════════
# 10. Moderation
# ════════════════════════════════════════════════════════════

@router.post("/moderation-requests", response_model=ModerationResponseSchema,
             status_code=status.HTTP_201_CREATED)
def request_moderation(
    req: ModerationRequestCreateSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["teacher", "admin"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        return svc.request_moderation(
            tenant_id=tenant_id, marks_entry_id=req.marks_entry_id,
            requested_by=req.requested_by, reason=req.reason,
            proposed_marks=req.proposed_marks,
            version=req.version,
        )
    except Exception as e:
        _handle_exception(e)


@router.patch("/moderation-requests/{request_id}/decide", response_model=ModerationResponseSchema)
def decide_moderation(
    request_id: str,
    req: ModerationDecideSchema,
    db: Session = Depends(get_db),
    claims: dict = Depends(require_role(["admin", "academic_admin", "principal", "hod"])),
):
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    svc = ExaminationService(db)
    try:
        return svc.decide_moderation(
            tenant_id=tenant_id, moderation_request_id=request_id,
            decided_by=req.decided_by, decision=req.decision,
            decision_remarks=req.decision_remarks, approved_marks=req.approved_marks,
            version=req.version, entry_version=req.entry_version,
        )
    except Exception as e:
        _handle_exception(e)
