import uuid
from datetime import datetime, date
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    Date, DateTime, Time, Enum as SQLEnum, ForeignKey, JSON, Text,
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base
from src.shared.domain.enums import (
    AnnouncementTargetType, AnnouncementPriority, AnnouncementStatus,
    NotificationChannel, NotificationStatus, NotificationEventType,
    ConversationType, OfficeHoursPolicy, PTMMode, PTMSlotStatus,
    PTMBookingStatus, WidgetType,
)


# ─────────────────────────────────────────────────────────────
# 1. AnnouncementModel & 2. AnnouncementVersionModel (CTO #9)
# ─────────────────────────────────────────────────────────────
class AnnouncementModel(Base):
    """Targeted announcements spanning School, Campus, Grade, Section, Group, or Individual targets."""
    __tablename__ = "announcements"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=False, index=True)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    target_type = Column(SQLEnum(AnnouncementTargetType), nullable=False, default=AnnouncementTargetType.SCHOOL)
    target_id = Column(String, nullable=True)     # e.g. "CLS-10", "SEC-10A"
    priority = Column(SQLEnum(AnnouncementPriority), nullable=False, default=AnnouncementPriority.NORMAL)
    status = Column(SQLEnum(AnnouncementStatus), nullable=False, default=AnnouncementStatus.DRAFT)
    version = Column(Integer, nullable=False, default=1)
    scheduled_at = Column(DateTime, nullable=True)
    published_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    author_id = Column(String, nullable=False)

    versions = relationship("AnnouncementVersionModel", back_populates="announcement",
                            cascade="all, delete-orphan", lazy="select")
    read_receipts = relationship("AnnouncementReadReceiptModel", back_populates="announcement",
                                 cascade="all, delete-orphan", lazy="select")
    attachments = relationship("CommunicationAttachmentModel",
                               primaryjoin="and_(CommunicationAttachmentModel.announcement_id==AnnouncementModel.id, "
                                           "CommunicationAttachmentModel.deleted_at.is_(None))",
                               lazy="select")


class AnnouncementVersionModel(Base):
    """Historical versions of announcements whenever edited (CTO #9 compliance)."""
    __tablename__ = "announcement_versions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    announcement_id = Column(String, ForeignKey("announcements.id"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    edited_by = Column(String, nullable=False)
    edited_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    announcement = relationship("AnnouncementModel", back_populates="versions")


class AnnouncementReadReceiptModel(Base):
    """Tracks individual student/parent read status for announcements."""
    __tablename__ = "announcement_read_receipts"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    announcement_id = Column(String, ForeignKey("announcements.id"), nullable=False, index=True)
    recipient_id = Column(String, nullable=False, index=True)
    recipient_type = Column(String, nullable=False)   # PARENT, STUDENT, TEACHER
    read_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    announcement = relationship("AnnouncementModel", back_populates="read_receipts")


# ─────────────────────────────────────────────────────────────
# 3. NotificationTemplateModel (CTO #3)
# ─────────────────────────────────────────────────────────────
class NotificationTemplateModel(Base):
    """Reusable notification content template with variable placeholders (CTO #3)."""
    __tablename__ = "notification_templates"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    event_type = Column(SQLEnum(NotificationEventType), nullable=False, index=True)
    name = Column(String, nullable=False)
    title_template = Column(String, nullable=False)    # e.g. "Absent Alert: {student_name}"
    body_template = Column(Text, nullable=False)       # e.g. "{student_name} was marked absent on {date}"
    channel = Column(SQLEnum(NotificationChannel), nullable=False, default=NotificationChannel.IN_APP)
    is_active = Column(Boolean, nullable=False, default=True)


# ─────────────────────────────────────────────────────────────
# 4. NotificationModel & 5. NotificationDeliveryAttemptModel (CTO #4, #5)
# ─────────────────────────────────────────────────────────────
class NotificationModel(Base):
    """Multi-channel notification queue with full delivery tracking."""
    __tablename__ = "notifications"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    template_id = Column(String, ForeignKey("notification_templates.id"), nullable=True)
    event_type = Column(SQLEnum(NotificationEventType), nullable=True)
    recipient_id = Column(String, nullable=False, index=True)
    recipient_role = Column(String, nullable=False)
    channel = Column(SQLEnum(NotificationChannel), nullable=False, default=NotificationChannel.IN_APP)
    title = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    payload = Column(JSON, nullable=True)
    status = Column(SQLEnum(NotificationStatus), nullable=False, default=NotificationStatus.QUEUED)
    queued_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    scheduled_at = Column(DateTime, nullable=True)    # CTO #5 scheduled notifications
    delivered_at = Column(DateTime, nullable=True)
    read_at = Column(DateTime, nullable=True)
    failed_reason = Column(Text, nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)

    attempts = relationship("NotificationDeliveryAttemptModel", back_populates="notification",
                            cascade="all, delete-orphan", lazy="select")


class NotificationDeliveryAttemptModel(Base):
    """Logs every retry/dispatch attempt with provider, latency, status (CTO #4)."""
    __tablename__ = "notification_delivery_attempts"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    notification_id = Column(String, ForeignKey("notifications.id"), nullable=False, index=True)
    attempt_number = Column(Integer, nullable=False, default=1)
    provider = Column(String, nullable=False)        # TWILIO, SENDGRID, FCM, MOCK_IN_APP
    status = Column(String, nullable=False)          # SUCCESS, FAILED, RETRYING
    provider_response = Column(Text, nullable=True)
    latency_ms = Column(Integer, nullable=True)
    attempted_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    notification = relationship("NotificationModel", back_populates="attempts")


# ─────────────────────────────────────────────────────────────
# 6. ConversationModel & 7. MessageModel (CTO #1, #7, #10, #14)
# ─────────────────────────────────────────────────────────────
class ConversationModel(Base):
    """Conversation container grouping messages with thread metadata (CTO #1)."""
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    conversation_type = Column(SQLEnum(ConversationType), nullable=False, default=ConversationType.DIRECT)
    title = Column(String, nullable=True)
    participant_ids = Column(JSON, nullable=False)     # ["USER-1", "USER-2"]
    last_message_at = Column(DateTime, nullable=True)
    last_message_preview = Column(String, nullable=True)
    is_archived = Column(Boolean, nullable=False, default=False)
    is_muted = Column(Boolean, nullable=False, default=False)
    is_pinned = Column(Boolean, nullable=False, default=False)

    messages = relationship("MessageModel", back_populates="conversation",
                            cascade="all, delete-orphan", lazy="select")


class MessageModel(Base):
    """Chat message within a conversation thread with soft-delete & moderation (CTO #1, #7, #10, #14)."""
    __tablename__ = "communication_messages"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    conversation_id = Column(String, ForeignKey("conversations.id"), nullable=False, index=True)
    sender_id = Column(String, nullable=False, index=True)
    sender_role = Column(String, nullable=False)
    recipient_id = Column(String, nullable=True, index=True)
    recipient_role = Column(String, nullable=True)
    channel = Column(String, nullable=False, default="IN_APP")
    subject = Column(String, nullable=True)
    body = Column(Text, nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    is_read = Column(Boolean, nullable=False, default=False)
    read_at = Column(DateTime, nullable=True)
    deleted_by_sender = Column(Boolean, nullable=False, default=False)
    deleted_by_receiver = Column(Boolean, nullable=False, default=False)
    is_flagged = Column(Boolean, nullable=False, default=False)
    flagged_reason = Column(String, nullable=True)
    reviewed_by = Column(String, nullable=True)
    reviewed_at = Column(DateTime, nullable=True)
    action_taken = Column(String, nullable=True)

    conversation = relationship("ConversationModel", back_populates="messages")
    attachments = relationship("CommunicationAttachmentModel",
                               primaryjoin="and_(CommunicationAttachmentModel.message_id==MessageModel.id, "
                                           "CommunicationAttachmentModel.deleted_at.is_(None))",
                               lazy="select")


# ─────────────────────────────────────────────────────────────
# 8. CommunicationAttachmentModel (CTO #2)
# ─────────────────────────────────────────────────────────────
class CommunicationAttachmentModel(Base):
    """Normalized file attachment for announcements and messages (CTO #2)."""
    __tablename__ = "communication_attachments"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    message_id = Column(String, ForeignKey("communication_messages.id"), nullable=True, index=True)
    announcement_id = Column(String, ForeignKey("announcements.id"), nullable=True, index=True)
    file_name = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    size_bytes = Column(Integer, nullable=False)
    storage_key = Column(String, nullable=False)      # S3/Blob storage key or local path


# ─────────────────────────────────────────────────────────────
# 9. ParentTeacherMeetingSlotModel & 10. BookingModel (CTO #8)
# ─────────────────────────────────────────────────────────────
class ParentTeacherMeetingSlotModel(Base):
    """Time slots published by teachers for parent meetings (CTO #8)."""
    __tablename__ = "ptm_slots"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=False, index=True)
    teacher_id = Column(String, nullable=False, index=True)
    meeting_date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    mode = Column(SQLEnum(PTMMode), nullable=False, default=PTMMode.IN_PERSON)
    location_or_link = Column(String, nullable=True)
    max_bookings = Column(Integer, nullable=False, default=1)
    booking_deadline = Column(DateTime, nullable=True)
    cancellation_deadline = Column(DateTime, nullable=True)
    status = Column(SQLEnum(PTMSlotStatus), nullable=False, default=PTMSlotStatus.AVAILABLE)

    bookings = relationship("ParentTeacherMeetingBookingModel", back_populates="slot",
                            cascade="all, delete-orphan", lazy="select")


class ParentTeacherMeetingBookingModel(Base):
    """Parent booking details for a teacher's PTM slot."""
    __tablename__ = "ptm_bookings"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    slot_id = Column(String, ForeignKey("ptm_slots.id"), nullable=False, index=True)
    parent_id = Column(String, nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    agenda = Column(Text, nullable=True)
    status = Column(SQLEnum(PTMBookingStatus), nullable=False, default=PTMBookingStatus.REQUESTED)
    teacher_notes = Column(Text, nullable=True)
    parent_feedback = Column(Text, nullable=True)
    booked_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    slot = relationship("ParentTeacherMeetingSlotModel", back_populates="bookings")


# ─────────────────────────────────────────────────────────────
# 11. CommunicationAuditModel (CTO #10)
# ─────────────────────────────────────────────────────────────
class CommunicationAuditModel(Base):
    """Immutable audit log for all communication events."""
    __tablename__ = "communication_audits"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    event_type = Column(String, nullable=False)        # ANNOUNCEMENT_PUBLISHED, NOTIFICATION_DELIVERED, MESSAGE_SENT, PTM_BOOKED
    sender_id = Column(String, nullable=False)
    recipient_id = Column(String, nullable=True)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
