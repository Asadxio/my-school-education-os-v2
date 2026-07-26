from typing import List, Optional
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from src.domain.communication.infrastructure.models import (
    AnnouncementModel, AnnouncementVersionModel, AnnouncementReadReceiptModel,
    NotificationTemplateModel, NotificationModel, NotificationDeliveryAttemptModel,
    ConversationModel, MessageModel, CommunicationAttachmentModel,
    ParentTeacherMeetingSlotModel, ParentTeacherMeetingBookingModel,
    CommunicationAuditModel,
)
from src.shared.domain.enums import (
    AnnouncementStatus, NotificationStatus, ConversationType,
    PTMSlotStatus, PTMBookingStatus, NotificationEventType,
)


class AnnouncementRepository:
    def __init__(self, db: Session):
        self.db = db

    def save(self, announcement: AnnouncementModel) -> AnnouncementModel:
        self.db.add(announcement)
        self.db.commit()
        return announcement

    def save_version(self, version: AnnouncementVersionModel) -> AnnouncementVersionModel:
        self.db.add(version)
        self.db.commit()
        return version

    def get_by_id(self, announcement_id: str, tenant_id: str) -> Optional[AnnouncementModel]:
        return (
            self.db.query(AnnouncementModel)
            .filter(AnnouncementModel.id == announcement_id,
                    AnnouncementModel.tenant_id == tenant_id,
                    AnnouncementModel.deleted_at.is_(None))
            .first()
        )

    def list_announcements(
        self, tenant_id: str, campus_id: str,
        status: Optional[AnnouncementStatus] = None,
        target_type: Optional[str] = None,
        target_id: Optional[str] = None,
    ) -> List[AnnouncementModel]:
        q = self.db.query(AnnouncementModel).filter(
            AnnouncementModel.tenant_id == tenant_id,
            AnnouncementModel.campus_id == campus_id,
            AnnouncementModel.deleted_at.is_(None),
        )
        if status:
            q = q.filter(AnnouncementModel.status == status)
        if target_type:
            q = q.filter(AnnouncementModel.target_type == target_type)
        if target_id:
            q = q.filter(AnnouncementModel.target_id == target_id)
        return q.order_by(AnnouncementModel.created_at.desc()).all()

    def record_read_receipt(self, receipt: AnnouncementReadReceiptModel) -> AnnouncementReadReceiptModel:
        self.db.add(receipt)
        self.db.commit()
        return receipt

    def has_read(self, announcement_id: str, recipient_id: str, tenant_id: str) -> bool:
        r = self.db.query(AnnouncementReadReceiptModel).filter(
            AnnouncementReadReceiptModel.announcement_id == announcement_id,
            AnnouncementReadReceiptModel.recipient_id == recipient_id,
            AnnouncementReadReceiptModel.tenant_id == tenant_id,
        ).first()
        return r is not None


class NotificationRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_template(self, template: NotificationTemplateModel) -> NotificationTemplateModel:
        self.db.add(template)
        self.db.commit()
        return template

    def get_template(self, event_type: NotificationEventType, tenant_id: str) -> Optional[NotificationTemplateModel]:
        return (
            self.db.query(NotificationTemplateModel)
            .filter(NotificationTemplateModel.event_type == event_type,
                    NotificationTemplateModel.tenant_id == tenant_id,
                    NotificationTemplateModel.is_active.is_(True),
                    NotificationTemplateModel.deleted_at.is_(None))
            .first()
        )

    def save_notification(self, notification: NotificationModel) -> NotificationModel:
        self.db.add(notification)
        self.db.commit()
        return notification

    def save_attempt(self, attempt: NotificationDeliveryAttemptModel) -> NotificationDeliveryAttemptModel:
        self.db.add(attempt)
        self.db.commit()
        return attempt

    def list_by_recipient(
        self, recipient_id: str, tenant_id: str,
        status: Optional[NotificationStatus] = None,
    ) -> List[NotificationModel]:
        q = self.db.query(NotificationModel).filter(
            NotificationModel.recipient_id == recipient_id,
            NotificationModel.tenant_id == tenant_id,
            NotificationModel.deleted_at.is_(None),
        )
        if status:
            q = q.filter(NotificationModel.status == status)
        return q.order_by(NotificationModel.queued_at.desc()).all()

    def get_notification_by_id(self, notification_id: str, tenant_id: str) -> Optional[NotificationModel]:
        return (
            self.db.query(NotificationModel)
            .filter(NotificationModel.id == notification_id,
                    NotificationModel.tenant_id == tenant_id,
                    NotificationModel.deleted_at.is_(None))
            .first()
        )


class ConversationRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_conversation(self, conv: ConversationModel) -> ConversationModel:
        self.db.add(conv)
        self.db.commit()
        return conv

    def save_message(self, msg: MessageModel) -> MessageModel:
        self.db.add(msg)
        self.db.commit()
        return msg

    def get_conversation_by_id(self, conv_id: str, tenant_id: str) -> Optional[ConversationModel]:
        return (
            self.db.query(ConversationModel)
            .filter(ConversationModel.id == conv_id,
                    ConversationModel.tenant_id == tenant_id,
                    ConversationModel.deleted_at.is_(None))
            .first()
        )

    def find_direct_conversation(self, user1: str, user2: str, tenant_id: str) -> Optional[ConversationModel]:
        convs = self.db.query(ConversationModel).filter(
            ConversationModel.tenant_id == tenant_id,
            ConversationModel.conversation_type == ConversationType.DIRECT,
            ConversationModel.deleted_at.is_(None),
        ).all()
        for c in convs:
            parts = c.participant_ids or []
            if user1 in parts and user2 in parts:
                return c
        return None

    def list_user_conversations(self, user_id: str, tenant_id: str) -> List[ConversationModel]:
        convs = self.db.query(ConversationModel).filter(
            ConversationModel.tenant_id == tenant_id,
            ConversationModel.deleted_at.is_(None),
        ).order_by(ConversationModel.last_message_at.desc()).all()
        return [c for c in convs if user_id in (c.participant_ids or [])]

    def list_thread_messages(self, conv_id: str, tenant_id: str, for_user_id: str) -> List[MessageModel]:
        messages = self.db.query(MessageModel).filter(
            MessageModel.conversation_id == conv_id,
            MessageModel.tenant_id == tenant_id,
            MessageModel.deleted_at.is_(None),
        ).order_by(MessageModel.sent_at.asc()).all()

        # Respect soft-delete flags for sender / receiver
        filtered = []
        for m in messages:
            if m.sender_id == for_user_id and m.deleted_by_sender:
                continue
            if m.recipient_id == for_user_id and m.deleted_by_receiver:
                continue
            filtered.append(m)
        return filtered

    def get_message_by_id(self, msg_id: str, tenant_id: str) -> Optional[MessageModel]:
        return (
            self.db.query(MessageModel)
            .filter(MessageModel.id == msg_id,
                    MessageModel.tenant_id == tenant_id,
                    MessageModel.deleted_at.is_(None))
            .first()
        )


class PTMRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_slot(self, slot: ParentTeacherMeetingSlotModel) -> ParentTeacherMeetingSlotModel:
        self.db.add(slot)
        self.db.commit()
        return slot

    def save_booking(self, booking: ParentTeacherMeetingBookingModel) -> ParentTeacherMeetingBookingModel:
        self.db.add(booking)
        self.db.commit()
        return booking

    def get_slot_by_id(self, slot_id: str, tenant_id: str) -> Optional[ParentTeacherMeetingSlotModel]:
        return (
            self.db.query(ParentTeacherMeetingSlotModel)
            .filter(ParentTeacherMeetingSlotModel.id == slot_id,
                    ParentTeacherMeetingSlotModel.tenant_id == tenant_id,
                    ParentTeacherMeetingSlotModel.deleted_at.is_(None))
            .first()
        )

    def list_available_slots(
        self, tenant_id: str, campus_id: str,
        teacher_id: Optional[str] = None,
        meeting_date: Optional[date] = None,
    ) -> List[ParentTeacherMeetingSlotModel]:
        q = self.db.query(ParentTeacherMeetingSlotModel).filter(
            ParentTeacherMeetingSlotModel.tenant_id == tenant_id,
            ParentTeacherMeetingSlotModel.campus_id == campus_id,
            ParentTeacherMeetingSlotModel.status == PTMSlotStatus.AVAILABLE,
            ParentTeacherMeetingSlotModel.deleted_at.is_(None),
        )
        if teacher_id:
            q = q.filter(ParentTeacherMeetingSlotModel.teacher_id == teacher_id)
        if meeting_date:
            q = q.filter(ParentTeacherMeetingSlotModel.meeting_date == meeting_date)
        return q.order_by(ParentTeacherMeetingSlotModel.meeting_date,
                          ParentTeacherMeetingSlotModel.start_time).all()

    def get_booking_by_id(self, booking_id: str, tenant_id: str) -> Optional[ParentTeacherMeetingBookingModel]:
        return (
            self.db.query(ParentTeacherMeetingBookingModel)
            .filter(ParentTeacherMeetingBookingModel.id == booking_id,
                    ParentTeacherMeetingBookingModel.tenant_id == tenant_id,
                    ParentTeacherMeetingBookingModel.deleted_at.is_(None))
            .first()
        )

    def list_parent_bookings(self, parent_id: str, tenant_id: str) -> List[ParentTeacherMeetingBookingModel]:
        return (
            self.db.query(ParentTeacherMeetingBookingModel)
            .filter(ParentTeacherMeetingBookingModel.parent_id == parent_id,
                    ParentTeacherMeetingBookingModel.tenant_id == tenant_id,
                    ParentTeacherMeetingBookingModel.deleted_at.is_(None))
            .order_by(ParentTeacherMeetingBookingModel.booked_at.desc())
            .all()
        )


class AttachmentRepository:
    def __init__(self, db: Session):
        self.db = db

    def save(self, att: CommunicationAttachmentModel) -> CommunicationAttachmentModel:
        self.db.add(att)
        self.db.commit()
        return att

    def list_by_message(self, message_id: str, tenant_id: str) -> List[CommunicationAttachmentModel]:
        return (
            self.db.query(CommunicationAttachmentModel)
            .filter(CommunicationAttachmentModel.message_id == message_id,
                    CommunicationAttachmentModel.tenant_id == tenant_id,
                    CommunicationAttachmentModel.deleted_at.is_(None))
            .all()
        )

    def list_by_announcement(self, announcement_id: str, tenant_id: str) -> List[CommunicationAttachmentModel]:
        return (
            self.db.query(CommunicationAttachmentModel)
            .filter(CommunicationAttachmentModel.announcement_id == announcement_id,
                    CommunicationAttachmentModel.tenant_id == tenant_id,
                    CommunicationAttachmentModel.deleted_at.is_(None))
            .all()
        )


class AuditAndSearchRepository:
    def __init__(self, db: Session):
        self.db = db

    def log_audit(self, audit: CommunicationAuditModel) -> CommunicationAuditModel:
        self.db.add(audit)
        self.db.commit()
        return audit

    def global_search(
        self, tenant_id: str, query: str,
        category: Optional[str] = None,  # announcement, notification, message, ptm
    ) -> List[dict]:
        results = []
        pattern = f"%{query}%"

        # Search announcements
        if not category or category == "announcement":
            announcements = self.db.query(AnnouncementModel).filter(
                AnnouncementModel.tenant_id == tenant_id,
                AnnouncementModel.deleted_at.is_(None),
                or_(AnnouncementModel.title.ilike(pattern), AnnouncementModel.content.ilike(pattern)),
            ).limit(20).all()
            for a in announcements:
                results.append({
                    "category": "announcement",
                    "id": a.id, "title": a.title, "preview": a.content[:100],
                    "created_at": str(a.created_at), "priority": a.priority.value,
                })

        # Search messages
        if not category or category == "message":
            messages = self.db.query(MessageModel).filter(
                MessageModel.tenant_id == tenant_id,
                MessageModel.deleted_at.is_(None),
                or_(MessageModel.subject.ilike(pattern), MessageModel.body.ilike(pattern)),
            ).limit(20).all()
            for m in messages:
                results.append({
                    "category": "message",
                    "id": m.id, "title": m.subject or "Direct Message", "preview": m.body[:100],
                    "created_at": str(m.sent_at), "sender_id": m.sender_id,
                })

        return results
