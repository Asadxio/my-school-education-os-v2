from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from src.domain.lms.application.services import LMSService
from src.domain.lms.presentation.schemas import (
    CourseworkCreateSchema, CourseworkResponseSchema,
    RubricCreateSchema, RubricResponseSchema,
    SubmissionCreateSchema, SubmissionResponseSchema,
    SubmissionAttachmentCreateSchema, GradeSubmissionSchema,
    TeacherFeedbackResponseSchema, ResubmissionPolicyCreateSchema,
)
from src.shared.domain.enums import CourseworkStatus, SubmissionStatus
from src.shared.events.outbox import SessionLocal

router = APIRouter(prefix="/api/v1/lms", tags=["Learning Management System (LMS) Engine"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ════════════════════════════════════════════════════════════
# 1. Coursework & Assignments (CTO #1, #6, #10)
# ════════════════════════════════════════════════════════════

@router.post("/coursework", response_model=CourseworkResponseSchema, status_code=status.HTTP_201_CREATED)
def create_coursework(
    req: CourseworkCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    return svc.create_coursework(
        tenant_id=tenant_id, campus_id=req.campus_id, title=req.title,
        description=req.description, subject_id=req.subject_id,
        class_id=req.class_id, section_id=req.section_id, teacher_id=req.teacher_id,
        due_date=req.due_date, max_marks=req.max_marks, pass_marks=req.pass_marks,
        coursework_type=req.coursework_type, rubric_id=req.rubric_id,
        sync_to_gradebook=req.sync_to_gradebook,
    )


@router.get("/coursework", response_model=List[CourseworkResponseSchema])
def list_coursework(
    campus_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    class_id: Optional[str] = Query(default=None),
    section_id: Optional[str] = Query(default=None),
    subject_id: Optional[str] = Query(default=None),
    status: Optional[CourseworkStatus] = Query(default=None),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    return svc.coursework_repo.list_coursework(tenant_id, campus_id, class_id, section_id, subject_id, status)


@router.get("/coursework/{coursework_id}", response_model=CourseworkResponseSchema)
def get_coursework(
    coursework_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    cw = svc.coursework_repo.get_by_id(coursework_id, tenant_id)
    if not cw:
        raise HTTPException(status_code=404, detail="Coursework not found")
    return cw


@router.patch("/coursework/{coursework_id}/publish", response_model=CourseworkResponseSchema)
def publish_coursework(
    coursework_id: str,
    teacher_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    try:
        return svc.publish_coursework(coursework_id, tenant_id, teacher_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/coursework/{coursework_id}/duplicate", response_model=CourseworkResponseSchema,
             status_code=status.HTTP_201_CREATED)
def duplicate_coursework(
    coursework_id: str,
    new_teacher_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    try:
        return svc.duplicate_coursework(coursework_id, tenant_id, new_teacher_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ════════════════════════════════════════════════════════════
# 2. Rubrics (CTO #2)
# ════════════════════════════════════════════════════════════

@router.post("/rubrics", response_model=RubricResponseSchema, status_code=status.HTTP_201_CREATED)
def create_rubric(
    req: RubricCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    crit_dicts = [c.model_dump() for c in req.criteria]
    return svc.create_rubric(tenant_id, req.name, req.description, crit_dicts)


@router.get("/rubrics/{rubric_id}", response_model=RubricResponseSchema)
def get_rubric(
    rubric_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    rubric = svc.rubric_repo.get_rubric_by_id(rubric_id, tenant_id)
    if not rubric:
        raise HTTPException(status_code=404, detail="Rubric not found")
    return rubric


# ════════════════════════════════════════════════════════════
# 3. Submissions, Attachments & Versioning (CTO #3, #4, #5, #12)
# ════════════════════════════════════════════════════════════

@router.post("/coursework/{coursework_id}/submissions", response_model=SubmissionResponseSchema,
             status_code=status.HTTP_201_CREATED)
def submit_coursework(
    coursework_id: str,
    req: SubmissionCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    try:
        return svc.submit_coursework(tenant_id, coursework_id, req.student_id, req.text_content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/coursework/{coursework_id}/submissions", response_model=List[SubmissionResponseSchema])
def list_coursework_submissions(
    coursework_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    return svc.submission_repo.list_by_coursework(coursework_id, tenant_id)


@router.get("/submissions/student/{student_id}", response_model=List[SubmissionResponseSchema])
def list_student_submissions(
    student_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    return svc.submission_repo.list_by_student(student_id, tenant_id)


@router.post("/submissions/{submission_id}/attachments", status_code=status.HTTP_201_CREATED)
def add_submission_attachment(
    submission_id: str,
    req: SubmissionAttachmentCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    att = svc.add_submission_attachment(
        tenant_id, submission_id, req.file_name, req.mime_type, req.size_bytes, req.storage_key
    )
    return {"id": att.id, "file_name": att.file_name, "checksum": att.checksum, "virus_scan_status": att.virus_scan_status.value}


# ════════════════════════════════════════════════════════════
# 4. Grading & Teacher Feedback (CTO #2, #7, #1)
# ════════════════════════════════════════════════════════════

@router.post("/submissions/{submission_id}/grade", response_model=TeacherFeedbackResponseSchema,
             status_code=status.HTTP_201_CREATED)
def grade_submission(
    submission_id: str,
    req: GradeSubmissionSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    try:
        return svc.grade_submission(
            tenant_id=tenant_id, submission_id=submission_id, grader_id=req.grader_id,
            marks_obtained=req.marks_obtained, letter_grade=req.letter_grade,
            feedback_text=req.feedback_text, attachment_url=req.attachment_url,
            criterion_scores=req.criterion_scores,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ════════════════════════════════════════════════════════════
# 5. Learning Analytics & Student Timeline (CTO #8, #9, #10, #13)
# ════════════════════════════════════════════════════════════

@router.get("/analytics/student/{student_id}")
def get_student_analytics(
    student_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    return svc.get_student_analytics(tenant_id, student_id)


@router.get("/timeline/student/{student_id}")
def get_student_timeline(
    student_id: str,
    campus_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LMSService(db)
    return svc.get_student_timeline(tenant_id, campus_id, student_id)
