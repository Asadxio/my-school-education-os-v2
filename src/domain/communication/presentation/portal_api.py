"""
Phase 3.3 — Milestone 7: Parent Portal & Communication Engine
REST API Router (/api/v1/portal)

Enforces:
  - Authorization via require_auth / require_role
  - Tenant resolution exclusively from JWT / TenantContext
  - Read-Only aggregation for Parent Dashboard, Attendance, Timetable, Exam, Finance
  - Full Pydantic validation & OpenAPI documentation
"""

from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field, ConfigDict
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.unit_of_work import UnitOfWork

from src.domain.communication.application.portal_service import (
    ParentDashboardService, ParentWidgetService, NotificationCenterService,
    CommunicationService, PortalAnnouncementService, PortalHomeworkService,
    ParentAnalyticsService
)

router = APIRouter(prefix="/api/v1/portal", tags=["Parent Portal & Communication V1"])


def get_uow() -> UnitOfWork:
    return UnitOfWork()


def get_current_user_claims(claims: dict = Depends(require_auth)) -> dict:
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    if tenant_id:
        TenantContext.set_tenant_id(tenant_id)
    user_id = claims.get("sub") or claims.get("user_id") or UserContext.get_user_id()
    if user_id:
        UserContext.set_user_id(user_id)
    return claims


# ── PYDANTIC REQUEST SCHEMAS ──────────────────────────────────────────────────

class MarkNotificationReadRequest(BaseModel):
    notification_id: str


class CreateNotificationRequest(BaseModel):
    recipient_id: str
    title: str
    body: str
    category: str = "GENERAL"
    payload: Optional[dict] = None


class SendMessageRequest(BaseModel):
    recipient_id: str
    recipient_role: str
    content: str
    subject: Optional[str] = None
    student_id: Optional[str] = None
    conversation_id: Optional[str] = None


class SendBroadcastRequest(BaseModel):
    title: str
    message: str
    scope: str = "SCHOOL"
    scope_id: Optional[str] = None
    channels: Optional[List[str]] = Field(default_factory=lambda: ["IN_APP"])


class CreateAnnouncementRequest(BaseModel):
    title: str
    content: str
    target_type: str = "SCHOOL"
    target_id: Optional[str] = None
    priority: str = "NORMAL"
    expires_at: Optional[datetime] = None


class AssignHomeworkRequest(BaseModel):
    title: str
    description: str
    subject_id: str
    class_id: str
    section_id: str
    teacher_id: str
    due_date: date
    subject_name: Optional[str] = None


class SubmitHomeworkRequest(BaseModel):
    homework_id: str
    student_id: str
    submission_text: str


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

# 1. DASHBOARD

@router.get("/dashboard", response_model=dict)
def get_parent_dashboard(
    student_id: str = Query(..., description="Target Student ID"),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = ParentDashboardService(uow)
    parent_id = claims.get("sub") or claims.get("user_id") or "parent_001"
    roles = claims.get("realm_access", {}).get("roles", ["Parent"])
    try:
        return svc.get_dashboard_summary(student_id=student_id, parent_id=parent_id, roles=roles)
    except ValueError as e:
        raise HTTPException(status_code=403, detail=str(e))


# 2. WIDGETS

@router.get("/attendance", response_model=dict)
def get_attendance_widget(
    student_id: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = ParentWidgetService(uow)
    return svc.get_attendance_widget(student_id)


@router.get("/timetable", response_model=dict)
def get_timetable_widget(
    student_id: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = ParentWidgetService(uow)
    return svc.get_timetable_widget(student_id)


@router.get("/results", response_model=dict)
def get_examination_widget(
    student_id: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = ParentWidgetService(uow)
    return svc.get_examination_widget(student_id)


@router.get("/fees", response_model=dict)
def get_finance_widget(
    student_id: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = ParentWidgetService(uow)
    return svc.get_finance_widget(student_id)


# 3. NOTIFICATION CENTER

@router.get("/notifications", response_model=dict)
def list_notifications(
    category: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = NotificationCenterService(uow)
    user_id = claims.get("sub") or claims.get("user_id") or "parent_001"
    items, unread_count = svc.list_notifications(recipient_id=user_id, category=category, skip=skip, limit=limit)
    return {
        "notifications": items,
        "unread_count": unread_count,
        "skip": skip,
        "limit": limit
    }


@router.post("/notifications/read", response_model=dict)
def mark_notification_read(
    payload: MarkNotificationReadRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = NotificationCenterService(uow)
    user_id = claims.get("sub") or claims.get("user_id") or "parent_001"
    try:
        return svc.mark_as_read(payload.notification_id, recipient_id=user_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/notifications", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_notification(
    payload: CreateNotificationRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Principal", "teacher"]))
):
    svc = NotificationCenterService(uow)
    return svc.create_notification(
        recipient_id=payload.recipient_id,
        title=payload.title,
        body=payload.body,
        category=payload.category,
        payload=payload.payload
    )


# 4. MESSAGING & BROADCASTS

@router.get("/messages", response_model=List[dict])
def list_messages(
    conversation_id: Optional[str] = None,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = CommunicationService(uow)
    user_id = claims.get("sub") or claims.get("user_id") or "parent_001"
    return svc.list_messages(user_id=user_id, conversation_id=conversation_id)


@router.post("/messages", response_model=dict, status_code=status.HTTP_201_CREATED)
def send_message(
    payload: SendMessageRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = CommunicationService(uow)
    sender_id = claims.get("sub") or claims.get("user_id") or "parent_001"
    roles = claims.get("realm_access", {}).get("roles", ["Parent"])
    sender_role = roles[0] if roles else "Parent"
    return svc.send_message(
        sender_id=sender_id,
        sender_role=sender_role,
        recipient_id=payload.recipient_id,
        recipient_role=payload.recipient_role,
        content=payload.content,
        subject=payload.subject,
        student_id=payload.student_id,
        conversation_id=payload.conversation_id
    )


@router.post("/broadcasts", response_model=dict, status_code=status.HTTP_201_CREATED)
def send_broadcast(
    payload: SendBroadcastRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Principal"]))
):
    svc = CommunicationService(uow)
    sender_id = claims.get("sub") or claims.get("user_id") or "admin_001"
    try:
        return svc.send_broadcast(
            sender_id=sender_id,
            title=payload.title,
            message=payload.message,
            scope=payload.scope,
            scope_id=payload.scope_id,
            channels=payload.channels
        )
    except RuntimeError as e:
        if "LOCK_CONTENTION" in str(e):
            raise HTTPException(status_code=409, detail="Concurrent broadcast in progress. Retry shortly.")
        raise HTTPException(status_code=400, detail=str(e))


# 5. ANNOUNCEMENTS

@router.get("/announcements", response_model=List[dict])
def list_announcements(
    skip: int = 0,
    limit: int = 50,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = PortalAnnouncementService(uow)
    return svc.list_announcements(skip=skip, limit=limit)


@router.post("/announcements", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_announcement(
    payload: CreateAnnouncementRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Principal"]))
):
    svc = PortalAnnouncementService(uow)
    author_id = claims.get("sub") or claims.get("user_id") or "admin_001"
    try:
        return svc.create_announcement(
            title=payload.title,
            content=payload.content,
            author_id=author_id,
            target_type=payload.target_type,
            target_id=payload.target_id,
            priority=payload.priority,
            expires_at=payload.expires_at
        )
    except RuntimeError as e:
        if "LOCK_CONTENTION" in str(e):
            raise HTTPException(status_code=409, detail="Concurrent announcement publishing in progress.")
        raise HTTPException(status_code=400, detail=str(e))


# 6. HOMEWORK FEED

@router.get("/homework", response_model=List[dict])
def list_homework_feed(
    student_id: str = Query(...),
    skip: int = 0,
    limit: int = 50,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = PortalHomeworkService(uow)
    return svc.list_homework_feed(student_id=student_id, skip=skip, limit=limit)


@router.post("/homework", response_model=dict, status_code=status.HTTP_201_CREATED)
def assign_homework(
    payload: AssignHomeworkRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "teacher", "Principal"]))
):
    svc = PortalHomeworkService(uow)
    try:
        return svc.assign_homework(
            title=payload.title,
            description=payload.description,
            subject_id=payload.subject_id,
            class_id=payload.class_id,
            section_id=payload.section_id,
            teacher_id=payload.teacher_id,
            due_date=payload.due_date,
            subject_name=payload.subject_name
        )
    except RuntimeError as e:
        if "LOCK_CONTENTION" in str(e):
            raise HTTPException(status_code=409, detail="Concurrent homework assignment in progress.")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/homework/submit", response_model=dict)
def submit_homework(
    payload: SubmitHomeworkRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = PortalHomeworkService(uow)
    return svc.submit_homework(
        homework_id=payload.homework_id,
        student_id=payload.student_id,
        submission_text=payload.submission_text
    )


# 7. PARENT ANALYTICS

@router.get("/analytics", response_model=dict)
def get_parent_analytics(
    student_id: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_user_claims)
):
    svc = ParentAnalyticsService(uow)
    return svc.get_parent_analytics(student_id)
