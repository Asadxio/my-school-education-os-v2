from typing import List, Optional, Dict, Any
from datetime import date, datetime, time
from pydantic import BaseModel
from src.shared.domain.enums import (
    AnnouncementTargetType, AnnouncementPriority, AnnouncementStatus,
    NotificationChannel, NotificationStatus, NotificationEventType,
    ConversationType, OfficeHoursPolicy, PTMMode, PTMSlotStatus,
    PTMBookingStatus, WidgetType,
)


# ── Request Schemas ───────────────────────────────────────────

class AnnouncementCreateSchema(BaseModel):
    campus_id: str
    title: str
    content: str
    author_id: str
    target_type: AnnouncementTargetType = AnnouncementTargetType.SCHOOL
    target_id: Optional[str] = None
    priority: AnnouncementPriority = AnnouncementPriority.NORMAL
    scheduled_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None

class AnnouncementEditSchema(BaseModel):
    title: str
    content: str
    edited_by: str

class NotificationTemplateCreateSchema(BaseModel):
    event_type: NotificationEventType
    name: str
    title_template: str
    body_template: str
    channel: NotificationChannel = NotificationChannel.IN_APP

class QueueNotificationSchema(BaseModel):
    recipient_id: str
    recipient_role: str
    event_type: NotificationEventType
    variables: Dict[str, Any]
    scheduled_at: Optional[datetime] = None

class DirectMessageCreateSchema(BaseModel):
    sender_id: str
    sender_role: str
    recipient_id: str
    recipient_role: str
    body: str
    subject: Optional[str] = None
    office_hours_policy: OfficeHoursPolicy = OfficeHoursPolicy.DELIVER_IMMEDIATELY

class ModerationFlagSchema(BaseModel):
    flagged_by: str
    reason: str

class ModerationReviewSchema(BaseModel):
    reviewer_id: str
    action_taken: str

class PTMSlotCreateSchema(BaseModel):
    campus_id: str
    teacher_id: str
    meeting_date: date
    start_time: time
    end_time: time
    mode: PTMMode = PTMMode.IN_PERSON
    location_or_link: Optional[str] = None
    max_bookings: int = 1
    booking_deadline: Optional[datetime] = None

class PTMBookSlotSchema(BaseModel):
    parent_id: str
    student_id: str
    agenda: Optional[str] = None

class PTMUpdateBookingStatusSchema(BaseModel):
    status: PTMBookingStatus
    teacher_notes: Optional[str] = None

class AttachmentCreateSchema(BaseModel):
    file_name: str
    mime_type: str
    size_bytes: int
    storage_key: str
    message_id: Optional[str] = None
    announcement_id: Optional[str] = None


# ── Response Schemas ──────────────────────────────────────────

class AnnouncementResponseSchema(BaseModel):
    id: str
    tenant_id: str
    campus_id: str
    title: str
    content: str
    target_type: AnnouncementTargetType
    target_id: Optional[str]
    priority: AnnouncementPriority
    status: AnnouncementStatus
    version: int
    published_at: Optional[datetime]
    author_id: str
    model_config = {"from_attributes": True}

class NotificationResponseSchema(BaseModel):
    id: str
    recipient_id: str
    recipient_role: str
    channel: NotificationChannel
    title: str
    body: str
    status: NotificationStatus
    queued_at: datetime
    delivered_at: Optional[datetime]
    read_at: Optional[datetime]
    model_config = {"from_attributes": True}

class MessageResponseSchema(BaseModel):
    id: str
    conversation_id: str
    sender_id: str
    sender_role: str
    recipient_id: Optional[str]
    body: str
    subject: Optional[str]
    sent_at: datetime
    is_read: bool
    is_flagged: bool
    flagged_reason: Optional[str]
    model_config = {"from_attributes": True}

class ConversationResponseSchema(BaseModel):
    id: str
    conversation_type: ConversationType
    participant_ids: List[str]
    last_message_preview: Optional[str]
    last_message_at: Optional[datetime]
    model_config = {"from_attributes": True}

class PTMSlotResponseSchema(BaseModel):
    id: str
    teacher_id: str
    meeting_date: date
    start_time: time
    end_time: time
    mode: PTMMode
    location_or_link: Optional[str]
    max_bookings: int
    status: PTMSlotStatus
    model_config = {"from_attributes": True}

class PTMBookingResponseSchema(BaseModel):
    id: str
    slot_id: str
    parent_id: str
    student_id: str
    agenda: Optional[str]
    status: PTMBookingStatus
    teacher_notes: Optional[str]
    booked_at: datetime
    model_config = {"from_attributes": True}

class AttachmentResponseSchema(BaseModel):
    id: str
    file_name: str
    mime_type: str
    size_bytes: int
    storage_key: str
    model_config = {"from_attributes": True}
