from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from src.domain.communication.application.services import CommunicationService
from src.domain.communication.presentation.schemas import (
    AnnouncementCreateSchema, AnnouncementEditSchema, AnnouncementResponseSchema,
    NotificationTemplateCreateSchema, QueueNotificationSchema, NotificationResponseSchema,
    DirectMessageCreateSchema, MessageResponseSchema, ConversationResponseSchema,
    ModerationFlagSchema, ModerationReviewSchema,
    PTMSlotCreateSchema, PTMBookSlotSchema, PTMUpdateBookingStatusSchema,
    PTMSlotResponseSchema, PTMBookingResponseSchema,
    AttachmentCreateSchema, AttachmentResponseSchema,
)
from src.shared.domain.enums import AnnouncementStatus, NotificationStatus, PTMBookingStatus
from src.shared.events.outbox import SessionLocal

router = APIRouter(prefix="/api/v1/communication", tags=["Communication & Messaging Engine"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ════════════════════════════════════════════════════════════
# 1. Announcements
# ════════════════════════════════════════════════════════════

@router.post("/announcements", response_model=AnnouncementResponseSchema, status_code=status.HTTP_201_CREATED)
def create_announcement(
    req: AnnouncementCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.create_announcement(
        tenant_id=tenant_id, campus_id=req.campus_id, title=req.title,
        content=req.content, author_id=req.author_id, target_type=req.target_type,
        target_id=req.target_id, priority=req.priority, scheduled_at=req.scheduled_at,
        expires_at=req.expires_at,
    )


@router.get("/announcements", response_model=List[AnnouncementResponseSchema])
def list_announcements(
    campus_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    status: Optional[AnnouncementStatus] = Query(default=None),
    target_type: Optional[str] = Query(default=None),
    target_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.announcement_repo.list_announcements(tenant_id, campus_id, status, target_type, target_id)


@router.patch("/announcements/{announcement_id}/publish", response_model=AnnouncementResponseSchema)
def publish_announcement(
    announcement_id: str,
    published_by: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    try:
        return svc.publish_announcement(announcement_id, tenant_id, published_by)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/announcements/{announcement_id}", response_model=AnnouncementResponseSchema)
def edit_announcement(
    announcement_id: str,
    req: AnnouncementEditSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    try:
        return svc.edit_announcement(announcement_id, tenant_id, req.title, req.content, req.edited_by)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/announcements/{announcement_id}/read")
def record_read_receipt(
    announcement_id: str,
    recipient_id: str = Query(...),
    recipient_type: str = Query(default="PARENT"),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    is_new = svc.mark_announcement_read(announcement_id, tenant_id, recipient_id, recipient_type)
    return {"recorded": is_new}


# ════════════════════════════════════════════════════════════
# 2. Notifications & Templates (CTO #3, #4, #5)
# ════════════════════════════════════════════════════════════

@router.post("/templates", status_code=status.HTTP_201_CREATED)
def configure_template(
    req: NotificationTemplateCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    t = svc.configure_notification_template(
        tenant_id=tenant_id, event_type=req.event_type, name=req.name,
        title_template=req.title_template, body_template=req.body_template, channel=req.channel,
    )
    return {"id": t.id, "name": t.name, "event_type": t.event_type.value}


@router.post("/notifications/queue", response_model=NotificationResponseSchema, status_code=status.HTTP_201_CREATED)
def queue_notification(
    req: QueueNotificationSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.queue_event_notification(
        tenant_id=tenant_id, recipient_id=req.recipient_id, recipient_role=req.recipient_role,
        event_type=req.event_type, variables=req.variables, scheduled_at=req.scheduled_at,
    )


@router.get("/notifications/{recipient_id}", response_model=List[NotificationResponseSchema])
def list_user_notifications(
    recipient_id: str,
    tenant_id: str = Query(default="default"),
    status: Optional[NotificationStatus] = Query(default=None),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.notification_repo.list_by_recipient(recipient_id, tenant_id, status)


@router.patch("/notifications/{notification_id}/read", response_model=NotificationResponseSchema)
def mark_notification_read(
    notification_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    try:
        return svc.mark_notification_read(notification_id, tenant_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ════════════════════════════════════════════════════════════
# 3. Scalable Direct Messaging & Conversations (CTO #1, #6, #7, #10, #14)
# ════════════════════════════════════════════════════════════

@router.post("/messages", response_model=MessageResponseSchema, status_code=status.HTTP_201_CREATED)
def send_message(
    req: DirectMessageCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    try:
        return svc.send_direct_message(
            tenant_id=tenant_id, sender_id=req.sender_id, sender_role=req.sender_role,
            recipient_id=req.recipient_id, recipient_role=req.recipient_role, body=req.body,
            subject=req.subject, office_hours_policy=req.office_hours_policy,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/messages/conversations/{user_id}", response_model=List[ConversationResponseSchema])
def list_conversations(
    user_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.conversation_repo.list_user_conversations(user_id, tenant_id)


@router.get("/messages/thread/{conversation_id}", response_model=List[MessageResponseSchema])
def get_thread_messages(
    conversation_id: str,
    user_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.conversation_repo.list_thread_messages(conversation_id, tenant_id, user_id)


@router.delete("/messages/{message_id}")
def soft_delete_message(
    message_id: str,
    user_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    ok = svc.soft_delete_message(message_id, tenant_id, user_id)
    return {"deleted": ok}


@router.patch("/messages/{message_id}/flag", response_model=MessageResponseSchema)
def flag_message(
    message_id: str,
    req: ModerationFlagSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    try:
        return svc.flag_message_for_moderation(message_id, tenant_id, req.flagged_by, req.reason)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/messages/{message_id}/review", response_model=MessageResponseSchema)
def review_flagged_message(
    message_id: str,
    req: ModerationReviewSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    try:
        return svc.review_flagged_message(message_id, tenant_id, req.reviewer_id, req.action_taken)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ════════════════════════════════════════════════════════════
# 4. Parent-Teacher Meetings (CTO #8)
# ════════════════════════════════════════════════════════════

@router.post("/ptm/slots", response_model=PTMSlotResponseSchema, status_code=status.HTTP_201_CREATED)
def publish_ptm_slot(
    req: PTMSlotCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.publish_ptm_slot(
        tenant_id=tenant_id, campus_id=req.campus_id, teacher_id=req.teacher_id,
        meeting_date=req.meeting_date, start_time=req.start_time, end_time=req.end_time,
        mode=req.mode, location_or_link=req.location_or_link, max_bookings=req.max_bookings,
        booking_deadline=req.booking_deadline,
    )


@router.get("/ptm/slots", response_model=List[PTMSlotResponseSchema])
def list_available_slots(
    campus_id: str = Query(...),
    teacher_id: Optional[str] = Query(default=None),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.ptm_repo.list_available_slots(tenant_id, campus_id, teacher_id)


@router.post("/ptm/slots/{slot_id}/book", response_model=PTMBookingResponseSchema, status_code=status.HTTP_201_CREATED)
def book_ptm_slot(
    slot_id: str,
    req: PTMBookSlotSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    try:
        return svc.book_ptm_slot(tenant_id, slot_id, req.parent_id, req.student_id, req.agenda)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.patch("/ptm/bookings/{booking_id}/status", response_model=PTMBookingResponseSchema)
def update_booking_status(
    booking_id: str,
    req: PTMUpdateBookingStatusSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    try:
        return svc.update_ptm_booking_status(booking_id, tenant_id, req.status, req.teacher_notes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ════════════════════════════════════════════════════════════
# 5. Attachments (CTO #2)
# ════════════════════════════════════════════════════════════

@router.post("/attachments", response_model=AttachmentResponseSchema, status_code=status.HTTP_201_CREATED)
def create_attachment(
    req: AttachmentCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.add_attachment(
        tenant_id=tenant_id, file_name=req.file_name, mime_type=req.mime_type,
        size_bytes=req.size_bytes, storage_key=req.storage_key,
        message_id=req.message_id, announcement_id=req.announcement_id,
    )


# ════════════════════════════════════════════════════════════
# 6. Global Search, Portal Aggregators & Analytics (CTO #11, #12, #15)
# ════════════════════════════════════════════════════════════

@router.get("/search")
def global_search(
    q: str = Query(...),
    category: Optional[str] = Query(default=None),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.global_search(tenant_id, q, category)


@router.get("/portals/parent/{parent_id}")
def get_parent_portal_feed(
    parent_id: str,
    campus_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.get_parent_portal_feed(tenant_id, campus_id, parent_id)


@router.get("/portals/teacher/{teacher_id}")
def get_teacher_portal_feed(
    teacher_id: str,
    campus_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.get_teacher_portal_feed(tenant_id, campus_id, teacher_id)


@router.get("/analytics")
def get_communication_analytics(
    campus_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = CommunicationService(db)
    return svc.get_analytics(tenant_id, campus_id)


from pydantic import BaseModel
from src.shared.caching.redis import redis_client
import json as _json

class NotificationPreferenceSchema(BaseModel):
    category: str
    channel: str
    enabled: bool

class NotificationPreferencesRequest(BaseModel):
    preferences: List[NotificationPreferenceSchema]

@router.get("/notifications/search/{recipient_id}", response_model=List[NotificationResponseSchema])
def search_user_notifications(
    recipient_id: str,
    tenant_id: str = Query(default="default"),
    category: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    search_query: Optional[str] = Query(default=None),
    db: Session = Depends(get_db)
):
    from src.domain.communication.infrastructure.models import NotificationModel
    query = db.query(NotificationModel).filter(
        NotificationModel.recipient_id == recipient_id,
        NotificationModel.tenant_id == tenant_id
    )
    notifications = query.all()
    results = []
    for n in notifications:
        payload_data = n.payload or {}
        n_category = payload_data.get("category")
        n_priority = payload_data.get("priority")
        
        if category and n_category != category:
            continue
        if priority and n_priority != priority:
            continue
        if search_query:
            sq = search_query.lower()
            if sq not in n.title.lower() and sq not in n.body.lower():
                continue
        results.append(n)
    return results

@router.get("/preferences/{user_id}")
def get_user_notification_preferences(user_id: str):
    pref_key = f"communication:preferences:{user_id}"
    if redis_client:
        try:
            cached = redis_client.get(pref_key)
            if cached:
                return _json.loads(cached)
        except Exception:
            pass
            
    return [
        {"category": "Academic", "channel": "push", "enabled": True},
        {"category": "Finance", "channel": "email", "enabled": True},
        {"category": "Attendance", "channel": "sms", "enabled": True},
        {"category": "Transport", "channel": "push", "enabled": True},
        {"category": "Emergency", "channel": "sms", "enabled": True},
        {"category": "CRM", "channel": "email", "enabled": False},
        {"category": "System", "channel": "push", "enabled": True}
    ]

@router.post("/preferences/{user_id}")
def save_user_notification_preferences(user_id: str, req: NotificationPreferencesRequest):
    pref_key = f"communication:preferences:{user_id}"
    payload = [{"category": p.category, "channel": p.channel, "enabled": p.enabled} for p in req.preferences]
    if redis_client:
        try:
            redis_client.set(pref_key, _json.dumps(payload))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save preferences to cache: {e}")
    return {"status": "success", "message": "Notification preferences updated"}
