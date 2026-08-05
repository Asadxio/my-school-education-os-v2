"""
Phase 3.3 — Milestone 14: Learning Management System (LMS) & Digital Classroom Engine
REST API Router (/api/v1/lms)

RBAC Protected:
  - Super Admin, Admin, Teacher, Student, Parent, Admissions Officer, Principal, Finance Manager
Tenant Resolution:
  - Exclusively resolved via TenantContext / JWT claims (never accepted from request payload)
"""

from datetime import date, datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.unit_of_work import UnitOfWork

from src.domain.lms.application.lms_service import (
    CourseService, SubjectService, LessonService, StudyMaterialService,
    LiveClassService, AssignmentService, EvaluationService, QuizService,
    DiscussionService, AnnouncementService, EnrollmentService, ProgressService,
    CertificateService, LMSSearchService, AnalyticsService, TeacherDashboardService,
    StudentDashboardService, ParentDashboardService, AuditReconciliationService,
    StorageAbstractionService, VideoProviderService, OfflineSyncService
)

router = APIRouter(prefix="/api/v1/lms", tags=["LMS & Digital Classroom Engine V1"])


def get_uow() -> UnitOfWork:
    return UnitOfWork()


def get_current_claims(claims: dict = Depends(require_auth)) -> dict:
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    if tenant_id:
        TenantContext.set_tenant_id(tenant_id)
    user_id = claims.get("sub") or claims.get("user_id") or UserContext.get_user_id()
    if user_id:
        UserContext.set_user_id(user_id)
    return claims


# ── SCHEMAS ───────────────────────────────────────────────────────────────────

class CreateCourseRequest(BaseModel):
    title: str
    teacher_id: str
    description: Optional[str] = None
    category_id: Optional[str] = None


class CreateSubjectRequest(BaseModel):
    course_id: str
    name: str
    code: str


class CreateLessonRequest(BaseModel):
    chapter_id: str
    title: str
    lesson_number: int = 1
    content_body: str = ""


class UploadMaterialRequest(BaseModel):
    lesson_id: str
    title: str
    file_type: str = "PDF"
    storage_key: str
    provider: str = "S3"


class ScheduleLiveClassRequest(BaseModel):
    course_id: str
    title: str
    scheduled_start: datetime
    scheduled_end: datetime
    provider: str = "ZOOM"


class CreateAssignmentRequest(BaseModel):
    course_id: str
    title: str
    due_date: datetime
    total_marks: float = 100.0


class SubmitAssignmentRequest(BaseModel):
    assignment_id: str
    student_id: str
    submission_text: Optional[str] = None


class EvaluateSubmissionRequest(BaseModel):
    marks_obtained: float
    feedback: str


class CreateQuizRequest(BaseModel):
    course_id: str
    title: str
    time_limit_minutes: int = 30


class SubmitQuizAttemptRequest(BaseModel):
    quiz_id: str
    student_id: str
    answers: Dict[str, str] = {}


class CreateDiscussionThreadRequest(BaseModel):
    course_id: str
    title: str
    body: str


class PostAnnouncementRequest(BaseModel):
    course_id: str
    title: str
    content: str


class EnrollStudentRequest(BaseModel):
    course_id: str
    student_id: str


class UpdateProgressRequest(BaseModel):
    student_id: str
    course_id: str
    progress_percentage: float
    time_spent_minutes: int = 15


class GenerateCertificateRequest(BaseModel):
    course_id: str
    student_id: str


class CreateOfflineManifestRequest(BaseModel):
    student_id: str
    course_id: str


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

# 1. COURSES, SUBJECTS, LESSONS & MATERIALS

@router.post("/courses", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CreateCourseRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher"]))
):
    svc = CourseService(uow)
    return svc.create_course(payload.title, payload.teacher_id, payload.description, payload.category_id)


@router.post("/courses/{id}/publish", response_model=dict)
def publish_course(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher"]))
):
    svc = CourseService(uow)
    try:
        return svc.publish_course(id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/courses", response_model=List[dict])
def list_courses(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = CourseService(uow)
    return svc.list_courses()


@router.post("/subjects", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_subject(
    payload: CreateSubjectRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher"]))
):
    svc = SubjectService(uow)
    return svc.create_subject(payload.course_id, payload.name, payload.code)


@router.post("/lessons", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_lesson(
    payload: CreateLessonRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher"]))
):
    svc = LessonService(uow)
    return svc.create_lesson(payload.chapter_id, payload.title, payload.lesson_number, payload.content_body)


@router.post("/materials", response_model=dict, status_code=status.HTTP_201_CREATED)
def upload_material(
    payload: UploadMaterialRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher"]))
):
    svc = StudyMaterialService(uow)
    return svc.upload_material(payload.lesson_id, payload.title, payload.file_type, payload.storage_key, payload.provider)


# 2. LIVE CLASSES & RECORDINGS

@router.post("/live-classes", response_model=dict, status_code=status.HTTP_201_CREATED)
def schedule_live_class(
    payload: ScheduleLiveClassRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher"]))
):
    svc = LiveClassService(uow)
    return svc.schedule_live_class(payload.course_id, payload.title, payload.scheduled_start, payload.scheduled_end, payload.provider)


@router.post("/live-classes/{id}/end", response_model=dict)
def end_live_class(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher"]))
):
    svc = LiveClassService(uow)
    try:
        return svc.end_live_class(id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 3. ASSIGNMENTS & EVALUATIONS

@router.post("/assignments", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_assignment(
    payload: CreateAssignmentRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher"]))
):
    svc = AssignmentService(uow)
    return svc.create_assignment(payload.course_id, payload.title, payload.due_date, payload.total_marks)


@router.post("/assignments/{id}/submit", response_model=dict)
def submit_assignment(
    id: str,
    payload: SubmitAssignmentRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = AssignmentService(uow)
    return svc.submit_assignment(id, payload.student_id, payload.submission_text)


@router.post("/submissions/{id}/evaluate", response_model=dict)
def evaluate_submission(
    id: str,
    payload: EvaluateSubmissionRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher"]))
):
    svc = EvaluationService(uow)
    try:
        return svc.evaluate_submission(id, payload.marks_obtained, payload.feedback)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 4. QUIZZES & ATTEMPTS

@router.post("/quizzes", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_quiz(
    payload: CreateQuizRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher"]))
):
    svc = QuizService(uow)
    return svc.create_quiz(payload.course_id, payload.title, payload.time_limit_minutes)


@router.post("/quizzes/{id}/attempt", response_model=dict)
def submit_quiz_attempt(
    id: str,
    payload: SubmitQuizAttemptRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = QuizService(uow)
    return svc.submit_quiz_attempt(id, payload.student_id, payload.answers)


# 5. DISCUSSIONS & ANNOUNCEMENTS

@router.post("/discussions/threads", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_discussion_thread(
    payload: CreateDiscussionThreadRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = DiscussionService(uow)
    return svc.create_thread(payload.course_id, payload.title, payload.body)


@router.post("/announcements", response_model=dict, status_code=status.HTTP_201_CREATED)
def post_announcement(
    payload: PostAnnouncementRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher"]))
):
    svc = AnnouncementService(uow)
    return svc.post_announcement(payload.course_id, payload.title, payload.content)


# 6. ENROLLMENTS, PROGRESS & CERTIFICATES

@router.post("/enrollments", response_model=dict, status_code=status.HTTP_201_CREATED)
def enroll_student(
    payload: EnrollStudentRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = EnrollmentService(uow)
    return svc.enroll_student(payload.course_id, payload.student_id)


@router.post("/progress/update", response_model=dict)
def update_progress(
    payload: UpdateProgressRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ProgressService(uow)
    return svc.update_progress(payload.student_id, payload.course_id, payload.progress_percentage, payload.time_spent_minutes)


@router.post("/certificates/generate", response_model=dict, status_code=status.HTTP_201_CREATED)
def generate_certificate(
    payload: GenerateCertificateRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher", "Principal"]))
):
    svc = CertificateService(uow)
    return svc.generate_certificate(payload.course_id, payload.student_id)


@router.get("/certificates/verify/{certificate_number}", response_model=dict)
def verify_certificate(
    certificate_number: str,
    uow: UnitOfWork = Depends(get_uow)
):
    svc = CertificateService(uow)
    return svc.verify_certificate(certificate_number)


# 7. SEARCH, ABSTRACTIONS & OFFLINE SYNC

@router.get("/search", response_model=dict)
def search_lms(
    q: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = LMSSearchService(uow)
    return svc.search_lms(q)


@router.get("/abstractions/storage-metadata", response_model=dict)
def get_storage_metadata(provider: str = "S3", key: str = "doc.pdf"):
    return StorageAbstractionService.get_metadata(provider, key)


@router.get("/abstractions/video-metadata", response_model=dict)
def get_video_metadata(provider: str = "YOUTUBE", url: str = "https://youtube.com/watch?v=123"):
    return VideoProviderService.get_video_metadata(provider, url)


@router.post("/offline/download-manifest", response_model=dict)
def create_download_manifest(
    payload: CreateOfflineManifestRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = OfflineSyncService(uow)
    return svc.create_download_manifest(payload.student_id, payload.course_id)


# 8. PORTALS, ANALYTICS & AUDIT

@router.get("/portal/parent/progress", response_model=dict)
def get_parent_progress(
    student_id: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ParentDashboardService(uow)
    return svc.get_parent_progress(student_id)


@router.get("/portal/student/dashboard", response_model=dict)
def get_student_dashboard(
    student_id: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = StudentDashboardService(uow)
    return svc.get_dashboard(student_id)


@router.get("/portal/teacher/dashboard", response_model=dict)
def get_teacher_dashboard(
    teacher_id: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher"]))
):
    svc = TeacherDashboardService(uow)
    return svc.get_dashboard(teacher_id)


@router.get("/analytics/dashboard", response_model=dict)
def get_analytics_dashboard(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher", "Principal"]))
):
    svc = AnalyticsService(uow)
    return svc.get_lms_analytics()


@router.get("/audit/reconciliation", response_model=dict)
def reconcile_lms_audit(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Teacher", "Admissions Officer"]))
):
    svc = AuditReconciliationService(uow)
    return svc.reconcile_lms_audit()
