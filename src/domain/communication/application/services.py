"""
CommunicationService & Engines for Phase 3D-A Communication Engine.

Embedded engines:
  OfficeHoursPolicyEngine       — Office hours delivery policy evaluation (CTO #6)
  NotificationTemplateEngine    — Dynamic template variable rendering (CTO #3)
  PortalFeedWidgetEngine        — Standardized widget feeds for Parent/Teacher/Student portals (CTO #12)
  CommunicationAnalyticsEngine  — Delivery rates, read rates, engagement metrics (CTO #15)
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple
from datetime import date, datetime, time
import uuid

import logging
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from src.domain.communication.infrastructure.models import (
    AnnouncementModel, AnnouncementVersionModel, AnnouncementReadReceiptModel,
    NotificationTemplateModel, NotificationModel, NotificationDeliveryAttemptModel,
    ConversationModel, MessageModel, CommunicationAttachmentModel,
    ParentTeacherMeetingSlotModel, ParentTeacherMeetingBookingModel,
    CommunicationAuditModel,
)
from src.domain.communication.infrastructure.repositories import (
    AnnouncementRepository, NotificationRepository, ConversationRepository,
    PTMRepository, AttachmentRepository, AuditAndSearchRepository,
)
from src.shared.events.audit import AuditLog
from src.shared.domain.enums import (
    AnnouncementTargetType, AnnouncementPriority, AnnouncementStatus,
    NotificationChannel, NotificationStatus, NotificationEventType,
    ConversationType, OfficeHoursPolicy, PTMMode, PTMSlotStatus,
    PTMBookingStatus, WidgetType,
)


# ═════════════════════════════════════════════════════════════
# Office Hours Policy Engine (CTO #6)
# ═════════════════════════════════════════════════════════════
class OfficeHoursPolicyEngine:
    """
    Evaluates whether direct messages should be delivered immediately or held
    until teacher office hours based on tenant configuration.
    """

    @staticmethod
    def evaluate_delivery(
        policy: OfficeHoursPolicy,
        current_time: datetime,
        office_start: time = time(8, 0),
        office_end: time = time(17, 0),
    ) -> Tuple[bool, Optional[str]]:
        """Returns (should_deliver_now, status_message)."""
        if policy == OfficeHoursPolicy.DELIVER_IMMEDIATELY:
            return True, "Delivered immediately"

        t = current_time.time()
        is_weekday = current_time.weekday() < 5  # Mon-Fri
        if is_weekday and (office_start <= t <= office_end):
            return True, "Delivered during office hours"

        return False, "Held for office hours — will be delivered next business day"


# ═════════════════════════════════════════════════════════════
# Notification Template Engine (CTO #3)
# ═════════════════════════════════════════════════════════════
class NotificationTemplateEngine:
    """Renders dynamic title and body text using template variable placeholders."""

    @staticmethod
    def render(
        title_template: str,
        body_template: str,
        variables: Dict[str, Any],
    ) -> Tuple[str, str]:
        title = title_template
        body = body_template
        for key, value in variables.items():
            placeholder = f"{{{key}}}"
            title = title.replace(placeholder, str(value))
            body = body.replace(placeholder, str(value))
        return title, body


# ═════════════════════════════════════════════════════════════
# Portal Feed Widget Engine (CTO #12)
# ═════════════════════════════════════════════════════════════
class PortalFeedWidgetEngine:
    """Standardized widget feed structure for Parent, Teacher, and Student portals."""

    @staticmethod
    def create_widget(
        widget_type: WidgetType,
        title: str,
        priority: str,
        payload: Dict[str, Any],
        deep_link: str,
    ) -> Dict[str, Any]:
        return {
            "widget_type": widget_type.value,
            "title": title,
            "priority": priority,
            "payload": payload,
            "deep_link": deep_link,
            "generated_at": datetime.utcnow().isoformat(),
        }


# ═════════════════════════════════════════════════════════════
# Communication Analytics Engine (CTO #15)
# ═════════════════════════════════════════════════════════════
class CommunicationAnalyticsEngine:
    """Computes delivery rate, read rate, and engagement metrics."""

    @staticmethod
    def compute_metrics(
        announcements: List[AnnouncementModel],
        notifications: List[NotificationModel],
        read_receipt_count: int,
    ) -> Dict[str, Any]:
        total_notifs = len(notifications)
        delivered_notifs = sum(1 for n in notifications if n.status == NotificationStatus.DELIVERED or n.status == NotificationStatus.READ)
        read_notifs = sum(1 for n in notifications if n.status == NotificationStatus.READ)

        delivery_rate = round((delivered_notifs / total_notifs) * 100, 2) if total_notifs > 0 else 100.0
        read_rate = round((read_notifs / total_notifs) * 100, 2) if total_notifs > 0 else 0.0

        return {
            "total_announcements": len(announcements),
            "total_notifications": total_notifs,
            "delivered_notifications": delivered_notifs,
            "read_notifications": read_notifs,
            "notification_delivery_rate": delivery_rate,
            "notification_read_rate": read_rate,
            "total_read_receipts": read_receipt_count,
        }


# ═════════════════════════════════════════════════════════════
# CommunicationService
# ═════════════════════════════════════════════════════════════
class CommunicationService:
    def __init__(self, db: Session):
        self.db = db
        self.announcement_repo = AnnouncementRepository(db)
        self.notification_repo = NotificationRepository(db)
        self.conversation_repo = ConversationRepository(db)
        self.ptm_repo = PTMRepository(db)
        self.attachment_repo = AttachmentRepository(db)
        self.audit_repo = AuditAndSearchRepository(db)

    # ── Audit Logger ─────────────────────────────────────────
    def _audit(self, tenant_id: str, event_type: str, sender_id: str,
                recipient_id: Optional[str] = None, details: Optional[Dict] = None) -> None:
        log = CommunicationAuditModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, event_type=event_type,
            sender_id=sender_id, recipient_id=recipient_id, details=details,
            timestamp=datetime.utcnow(),
        )
        self.audit_repo.log_audit(log)

    # ── Event Handlers (called by CommunicationEventConsumer) ──

    def handle_fee_assessed(self, event) -> None:
        """Create a fee-assessed notification for the student."""
        payload = event.payload
        student_id = payload.get("student_id")
        amount     = payload.get("amount", 0)
        if not student_id:
            return
        tenant_id = getattr(event.metadata, "tenant_id", "default") or "default"
        notification = NotificationModel(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            recipient_id=student_id,
            recipient_role="STUDENT",
            channel=NotificationChannel.IN_APP,
            title="Fee Assessed",
            body=f"A fee of {amount:.2f} has been assessed on your account.",
            event_type=NotificationEventType.FEE_REMINDER,
            status=NotificationStatus.DELIVERED,
            delivered_at=datetime.utcnow(),
        )
        self.notification_repo.save_notification(notification)

    def send_message(
        self,
        recipient_id: str,
        channel: str,
        subject: str,
        body: str,
        correlation_id: str = "",
        tenant_id: str = "default",
    ) -> None:
        """Generic outbound message dispatcher — creates a Notification record."""
        try:
            ch = NotificationChannel(channel)
        except ValueError:
            ch = NotificationChannel.IN_APP
        notification = NotificationModel(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            recipient_id=recipient_id,
            recipient_role="USER",
            channel=ch,
            title=subject,
            body=body,
            event_type=NotificationEventType.GENERAL,
            status=NotificationStatus.DELIVERED,
            delivered_at=datetime.utcnow(),
        )
        self.notification_repo.save_notification(notification)




    # ── Announcements (with Versioning — CTO #9) ──────────────
    def create_announcement(
        self, tenant_id: str, campus_id: str, title: str, content: str,
        author_id: str,
        target_type: AnnouncementTargetType = AnnouncementTargetType.SCHOOL,
        target_id: Optional[str] = None,
        priority: AnnouncementPriority = AnnouncementPriority.NORMAL,
        scheduled_at: Optional[datetime] = None,
        expires_at: Optional[datetime] = None,
    ) -> AnnouncementModel:
        status = AnnouncementStatus.SCHEDULED if scheduled_at else AnnouncementStatus.DRAFT
        announcement = AnnouncementModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, campus_id=campus_id,
            title=title, content=content, target_type=target_type, target_id=target_id,
            priority=priority, status=status, version=1, scheduled_at=scheduled_at,
            expires_at=expires_at, author_id=author_id,
        )
        self.announcement_repo.save(announcement)
        self._audit(tenant_id, "ANNOUNCEMENT_CREATED", author_id, None, {"id": announcement.id, "title": title})
        return announcement

    def publish_announcement(self, announcement_id: str, tenant_id: str, published_by: str) -> AnnouncementModel:
        a = self.announcement_repo.get_by_id(announcement_id, tenant_id)
        if not a:
            raise ValueError("Announcement not found")
        a.status = AnnouncementStatus.PUBLISHED
        a.published_at = datetime.utcnow()
        self.db.commit()
        self._audit(tenant_id, "ANNOUNCEMENT_PUBLISHED", published_by, None, {"id": a.id})
        return a

    def edit_announcement(
        self, announcement_id: str, tenant_id: str, title: str, content: str, edited_by: str
    ) -> AnnouncementModel:
        a = self.announcement_repo.get_by_id(announcement_id, tenant_id)
        if not a:
            raise ValueError("Announcement not found")

        # Save historical version before editing (CTO #9)
        version_rec = AnnouncementVersionModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, announcement_id=a.id,
            version=a.version, title=a.title, content=a.content,
            edited_by=edited_by, edited_at=datetime.utcnow(),
        )
        self.announcement_repo.save_version(version_rec)

        # Update announcement
        a.version += 1
        a.title = title
        a.content = content
        self.db.commit()
        self._audit(tenant_id, "ANNOUNCEMENT_EDITED", edited_by, None, {"id": a.id, "new_version": a.version})
        return a

    def mark_announcement_read(self, announcement_id: str, tenant_id: str, recipient_id: str, recipient_type: str) -> bool:
        if not self.announcement_repo.has_read(announcement_id, recipient_id, tenant_id):
            receipt = AnnouncementReadReceiptModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id, announcement_id=announcement_id,
                recipient_id=recipient_id, recipient_type=recipient_type, read_at=datetime.utcnow(),
            )
            self.announcement_repo.record_read_receipt(receipt)
            return True
        return False

    # ── Notification Templates & Queue (CTO #3, #4, #5) ───────
    def configure_notification_template(
        self, tenant_id: str, event_type: NotificationEventType, name: str,
        title_template: str, body_template: str, channel: NotificationChannel = NotificationChannel.IN_APP,
    ) -> NotificationTemplateModel:
        template = NotificationTemplateModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, event_type=event_type,
            name=name, title_template=title_template, body_template=body_template,
            channel=channel, is_active=True,
        )
        self.notification_repo.save_template(template)
        return template

    def queue_event_notification(
        self, tenant_id: str, recipient_id: str, recipient_role: str,
        event_type: NotificationEventType, variables: Dict[str, Any],
        scheduled_at: Optional[datetime] = None,
    ) -> NotificationModel:
        template = self.notification_repo.get_template(event_type, tenant_id)
        if template:
            title, body = NotificationTemplateEngine.render(template.title_template, template.body_template, variables)
            channel = template.channel
            template_id = template.id
        else:
            title = f"Alert: {event_type.value}"
            body = str(variables)
            channel = NotificationChannel.IN_APP
            template_id = None

        status = NotificationStatus.SCHEDULED if scheduled_at else NotificationStatus.QUEUED
        notification = NotificationModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, template_id=template_id,
            event_type=event_type, recipient_id=recipient_id, recipient_role=recipient_role,
            channel=channel, title=title, body=body, payload=variables, status=status,
            queued_at=datetime.utcnow(), scheduled_at=scheduled_at,
        )
        self.notification_repo.save_notification(notification)

        # Log initial attempt (CTO #4)
        attempt = NotificationDeliveryAttemptModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, notification_id=notification.id,
            attempt_number=1, provider="MOCK_IN_APP", status="SUCCESS",
            provider_response="Dispatched to queue", latency_ms=12, attempted_at=datetime.utcnow(),
        )
        self.notification_repo.save_attempt(attempt)
        return notification

    def mark_notification_read(self, notification_id: str, tenant_id: str) -> NotificationModel:
        n = self.notification_repo.get_notification_by_id(notification_id, tenant_id)
        if not n:
            raise ValueError("Notification not found")
        n.status = NotificationStatus.READ
        n.read_at = datetime.utcnow()
        self.db.commit()
        return n

    def check_permission_matrix(self, tenant_id: str, sender_role: str, recipient_role: str) -> bool:
        from src.shared.caching.redis import redis_client, single_flight
        cache_key = f"permission_matrix:{tenant_id}:{sender_role}:{recipient_role}"
        
        if redis_client:
            try:
                cached = redis_client.get(cache_key)
                if cached is not None:
                    return cached == "allowed"
            except Exception as e:
                logger.error(f"Redis get permission error: {e}")
                
        def _evaluate():
            if sender_role == "PARENT" and recipient_role == "PARENT":
                return False
            return True
            
        allowed = single_flight.execute(cache_key, _evaluate)
        
        if redis_client:
            try:
                val = "allowed" if allowed else "denied"
                redis_client.setex(cache_key, 3600, val)
            except Exception as e:
                logger.error(f"Redis set permission error: {e}")
        return allowed

    # ── Scalable Messaging Engine (CTO #1, #6, #7, #10, #14) ───
    def send_direct_message(
        self, tenant_id: str, sender_id: str, sender_role: str,
        recipient_id: str, recipient_role: str, body: str,
        subject: Optional[str] = None,
        office_hours_policy: OfficeHoursPolicy = OfficeHoursPolicy.DELIVER_IMMEDIATELY,
    ) -> MessageModel:
        # CTO Permission matrix check: Parent -> Parent not allowed
        if not self.check_permission_matrix(tenant_id, sender_role, recipient_role):
            raise ValueError("Permission denied: Parent-to-Parent messaging is disabled")

        # Find or create conversation container (CTO #1)
        conv = self.conversation_repo.find_direct_conversation(sender_id, recipient_id, tenant_id)
        if not conv:
            conv = ConversationModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id,
                conversation_type=ConversationType.DIRECT,
                participant_ids=[sender_id, recipient_id],
                last_message_at=datetime.utcnow(), last_message_preview=body[:50],
            )
            self.conversation_repo.save_conversation(conv)

        # Evaluate Office Hours Policy (CTO #6)
        can_deliver, policy_msg = OfficeHoursPolicyEngine.evaluate_delivery(office_hours_policy, datetime.utcnow())

        msg = MessageModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, conversation_id=conv.id,
            sender_id=sender_id, sender_role=sender_role,
            recipient_id=recipient_id, recipient_role=recipient_role,
            subject=subject, body=body, sent_at=datetime.utcnow(),
            is_read=False,
        )
        self.conversation_repo.save_message(msg)

        # Update conversation container metadata
        conv.last_message_at = datetime.utcnow()
        conv.last_message_preview = body[:50]
        self.db.commit()

        self._audit(tenant_id, "MESSAGE_SENT", sender_id, recipient_id, {"msg_id": msg.id, "policy": policy_msg})
        return msg

    def soft_delete_message(self, message_id: str, tenant_id: str, user_id: str) -> bool:
        """Soft-delete for user preserving audit history (CTO #10)."""
        msg = self.conversation_repo.get_message_by_id(message_id, tenant_id)
        if not msg:
            return False
        if msg.sender_id == user_id:
            msg.deleted_by_sender = True
        elif msg.recipient_id == user_id:
            msg.deleted_by_receiver = True
        self.db.commit()
        return True

    def flag_message_for_moderation(
        self, message_id: str, tenant_id: str, flagged_by: str, reason: str
    ) -> MessageModel:
        """Flag message for moderation (CTO #14)."""
        msg = self.conversation_repo.get_message_by_id(message_id, tenant_id)
        if not msg:
            raise ValueError("Message not found")
        msg.is_flagged = True
        msg.flagged_reason = reason
        self.db.commit()
        self._audit(tenant_id, "MESSAGE_FLAGGED", flagged_by, msg.sender_id, {"msg_id": msg.id, "reason": reason})
        return msg

    def review_flagged_message(
        self, message_id: str, tenant_id: str, reviewer_id: str, action_taken: str
    ) -> MessageModel:
        msg = self.conversation_repo.get_message_by_id(message_id, tenant_id)
        if not msg:
            raise ValueError("Message not found")
        msg.reviewed_by = reviewer_id
        msg.reviewed_at = datetime.utcnow()
        msg.action_taken = action_taken
        self.db.commit()
        return msg

    # ── Parent-Teacher Meetings (CTO #8) ──────────────────────
    def publish_ptm_slot(
        self, tenant_id: str, campus_id: str, teacher_id: str,
        meeting_date: date, start_time: time, end_time: time,
        mode: PTMMode = PTMMode.IN_PERSON, location_or_link: Optional[str] = None,
        max_bookings: int = 1, booking_deadline: Optional[datetime] = None,
    ) -> ParentTeacherMeetingSlotModel:
        slot = ParentTeacherMeetingSlotModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, campus_id=campus_id,
            teacher_id=teacher_id, meeting_date=meeting_date,
            start_time=start_time, end_time=end_time, mode=mode,
            location_or_link=location_or_link, max_bookings=max_bookings,
            booking_deadline=booking_deadline, status=PTMSlotStatus.AVAILABLE,
        )
        self.ptm_repo.save_slot(slot)
        return slot

    def book_ptm_slot(
        self, tenant_id: str, slot_id: str, parent_id: str, student_id: str, agenda: Optional[str] = None
    ) -> ParentTeacherMeetingBookingModel:
        slot = self.ptm_repo.get_slot_by_id(slot_id, tenant_id)
        if not slot or slot.status != PTMSlotStatus.AVAILABLE:
            raise ValueError("Slot not available for booking")

        booking = ParentTeacherMeetingBookingModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, slot_id=slot_id,
            parent_id=parent_id, student_id=student_id, agenda=agenda,
            status=PTMBookingStatus.REQUESTED, booked_at=datetime.utcnow(),
        )
        self.ptm_repo.save_booking(booking)

        # Check max booking threshold
        if len(slot.bookings) >= slot.max_bookings:
            slot.status = PTMSlotStatus.BOOKED
            self.db.commit()

        self._audit(tenant_id, "PTM_BOOKED", parent_id, slot.teacher_id, {"slot_id": slot_id, "student_id": student_id})
        return booking

    def update_ptm_booking_status(
        self, booking_id: str, tenant_id: str, status: PTMBookingStatus, teacher_notes: Optional[str] = None
    ) -> ParentTeacherMeetingBookingModel:
        booking = self.ptm_repo.get_booking_by_id(booking_id, tenant_id)
        if not booking:
            raise ValueError("Booking not found")
        booking.status = status
        if teacher_notes:
            booking.teacher_notes = teacher_notes
        self.db.commit()
        return booking

    # ── Attachments (CTO #2) ──────────────────────────────────
    def add_attachment(
        self, tenant_id: str, file_name: str, mime_type: str, size_bytes: int, storage_key: str,
        message_id: Optional[str] = None, announcement_id: Optional[str] = None,
    ) -> CommunicationAttachmentModel:
        att = CommunicationAttachmentModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id,
            message_id=message_id, announcement_id=announcement_id,
            file_name=file_name, mime_type=mime_type, size_bytes=size_bytes, storage_key=storage_key,
        )
        self.attachment_repo.save(att)
        return att

    # ── Portal Feed Aggregators (CTO #12) ─────────────────────
    def get_parent_portal_feed(self, tenant_id: str, campus_id: str, parent_id: str) -> List[Dict[str, Any]]:
        feed = []
        # Announcements
        announcements = self.announcement_repo.list_announcements(tenant_id, campus_id, AnnouncementStatus.PUBLISHED)
        for a in announcements[:5]:
            feed.append(PortalFeedWidgetEngine.create_widget(
                WidgetType.NOTICES, a.title, a.priority.value, {"content": a.content[:100]}, f"/parent/notices/{a.id}"
            ))

        # PTM Bookings
        bookings = self.ptm_repo.list_parent_bookings(parent_id, tenant_id)
        for b in bookings[:3]:
            feed.append(PortalFeedWidgetEngine.create_widget(
                WidgetType.PTM, "Parent-Teacher Meeting", "HIGH", {"status": b.status.value, "agenda": b.agenda}, f"/parent/ptm/{b.id}"
            ))

        return feed

    def get_teacher_portal_feed(self, tenant_id: str, campus_id: str, teacher_id: str) -> List[Dict[str, Any]]:
        feed = []
        # PTM Slots
        slots = self.ptm_repo.list_available_slots(tenant_id, campus_id, teacher_id)
        for s in slots[:5]:
            feed.append(PortalFeedWidgetEngine.create_widget(
                WidgetType.PTM, f"PTM Slot {s.meeting_date}", "NORMAL", {"time": str(s.start_time)}, f"/teacher/ptm/{s.id}"
            ))

        return feed

    # ── Global Search & Analytics (CTO #11, #15) ──────────────
    def global_search(self, tenant_id: str, query: str, category: Optional[str] = None) -> List[Dict[str, Any]]:
        return self.audit_repo.global_search(tenant_id, query, category)

    def get_analytics(self, tenant_id: str, campus_id: str) -> Dict[str, Any]:
        announcements = self.announcement_repo.list_announcements(tenant_id, campus_id)
        notifs = self.notification_repo.list_by_recipient("ALL", tenant_id)  # fetch sample
        read_count = self.db.query(AnnouncementReadReceiptModel).filter(AnnouncementReadReceiptModel.tenant_id == tenant_id).count()
        return CommunicationAnalyticsEngine.compute_metrics(announcements, notifs, read_count)
