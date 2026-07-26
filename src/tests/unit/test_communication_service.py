import pytest
from datetime import date, datetime, time
from src.domain.communication.application.services import CommunicationService
from src.shared.domain.enums import (
    AnnouncementTargetType, AnnouncementPriority, AnnouncementStatus,
    NotificationChannel, NotificationStatus, NotificationEventType,
    ConversationType, OfficeHoursPolicy, PTMMode, PTMSlotStatus,
    PTMBookingStatus, WidgetType,
)
from src.shared.auth.tenant import TenantContext


TENANT_ID = "tenant_test"
CAMPUS_ID = "campus_01"


@pytest.fixture(autouse=True)
def set_tenant_context():
    """Set TenantContext for unit tests so global ORM event filter scopes queries correctly."""
    token = TenantContext.set_tenant_id(TENANT_ID)
    yield
    TenantContext.reset_tenant_id(token)


def test_announcement_lifecycle_editing_and_read_receipts(db_session):
    service = CommunicationService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    # 1. Create Announcement (DRAFT v1)
    a = service.create_announcement(
        tenant_id=tenant_id, campus_id=campus_id,
        title="Annual Sports Day 2026", content="Sports day will be held on Nov 15.",
        author_id="PRINCIPAL-01", target_type=AnnouncementTargetType.SCHOOL,
        priority=AnnouncementPriority.URGENT,
    )
    assert a.id is not None
    assert a.status == AnnouncementStatus.DRAFT
    assert a.version == 1

    # 2. Edit Announcement -> Version increment & history preserved (CTO #9)
    edited = service.edit_announcement(
        announcement_id=a.id, tenant_id=tenant_id,
        title="Annual Sports Day 2026 — Venue Update",
        content="Sports day will be held at Main Stadium on Nov 15.",
        edited_by="PRINCIPAL-01",
    )
    assert edited.version == 2
    assert len(edited.versions) == 1
    assert edited.versions[0].version == 1
    assert edited.versions[0].title == "Annual Sports Day 2026"

    # 3. Publish Announcement
    published = service.publish_announcement(a.id, tenant_id, "PRINCIPAL-01")
    assert published.status == AnnouncementStatus.PUBLISHED
    assert published.published_at is not None

    # 4. Record Read Receipts
    is_new = service.mark_announcement_read(a.id, tenant_id, "PARENT-101", "PARENT")
    assert is_new is True

    # Duplicate read receipt returns False
    is_new_dup = service.mark_announcement_read(a.id, tenant_id, "PARENT-101", "PARENT")
    assert is_new_dup is False


def test_notification_template_and_queue_with_attempts(db_session):
    service = CommunicationService(db_session)
    tenant_id = TENANT_ID

    # 1. Configure Template (CTO #3)
    tmpl = service.configure_notification_template(
        tenant_id=tenant_id, event_type=NotificationEventType.ATTENDANCE_ABSENT,
        name="Absent Alert Template",
        title_template="Absent Alert: {student_name}",
        body_template="Dear Parent, {student_name} was marked absent on {date}.",
        channel=NotificationChannel.IN_APP,
    )
    assert tmpl.id is not None

    # 2. Queue Notification using Template
    notif = service.queue_event_notification(
        tenant_id=tenant_id, recipient_id="PARENT-202", recipient_role="PARENT",
        event_type=NotificationEventType.ATTENDANCE_ABSENT,
        variables={"student_name": "Alexander", "date": "2026-09-01"},
    )
    assert notif.id is not None
    assert notif.title == "Absent Alert: Alexander"
    assert "Alexander was marked absent on 2026-09-01" in notif.body
    assert len(notif.attempts) == 1
    assert notif.attempts[0].provider == "MOCK_IN_APP"

    # 3. Mark Notification Read
    read_notif = service.mark_notification_read(notif.id, tenant_id)
    assert read_notif.status == NotificationStatus.READ
    assert read_notif.read_at is not None


def test_scalable_messaging_ptm_and_attachments(db_session):
    service = CommunicationService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    # 1. Permission Matrix: Parent to Parent is denied (CTO #7)
    with pytest.raises(ValueError, match="Permission denied: Parent-to-Parent messaging is disabled"):
        service.send_direct_message(
            tenant_id=tenant_id, sender_id="PARENT-A", sender_role="PARENT",
            recipient_id="PARENT-B", recipient_role="PARENT", body="Hello",
        )

    # 2. Parent to Teacher Message
    msg = service.send_direct_message(
        tenant_id=tenant_id, sender_id="PARENT-A", sender_role="PARENT",
        recipient_id="TEACHER-X", recipient_role="TEACHER",
        subject="Math Progress", body="How is Alexander doing in Math?",
        office_hours_policy=OfficeHoursPolicy.DELIVER_IMMEDIATELY,
    )
    assert msg.id is not None
    assert msg.conversation_id is not None

    # 3. Add Attachment (CTO #2)
    att = service.add_attachment(
        tenant_id=tenant_id, file_name="homework_proof.pdf", mime_type="application/pdf",
        size_bytes=204800, storage_key="s3://buckets/homework_proof.pdf",
        message_id=msg.id,
    )
    assert att.id is not None

    # 4. Flag Message for Moderation & Review (CTO #14)
    flagged = service.flag_message_for_moderation(msg.id, tenant_id, "ADMIN-01", "Inappropriate subject keyword")
    assert flagged.is_flagged is True

    reviewed = service.review_flagged_message(msg.id, tenant_id, "PRINCIPAL-01", "DISMISSED_SAFE")
    assert reviewed.reviewed_by == "PRINCIPAL-01"

    # 5. Soft-Delete Message (CTO #10)
    ok = service.soft_delete_message(msg.id, tenant_id, "PARENT-A")
    assert ok is True

    # 6. PTM Slot Publishing & Booking (CTO #8)
    slot = service.publish_ptm_slot(
        tenant_id=tenant_id, campus_id=campus_id, teacher_id="TEACHER-X",
        meeting_date=date(2026, 10, 20), start_time=time(14, 0), end_time=time(14, 30),
        mode=PTMMode.IN_PERSON, location_or_link="Room 102", max_bookings=1,
    )
    assert slot.id is not None

    booking = service.book_ptm_slot(
        tenant_id=tenant_id, slot_id=slot.id, parent_id="PARENT-A",
        student_id="STU-01", agenda="Discuss Q3 Math progress",
    )
    assert booking.id is not None
    assert booking.status == PTMBookingStatus.REQUESTED

    # Slot updates to BOOKED after max_bookings reached
    slot_refreshed = service.ptm_repo.get_slot_by_id(slot.id, tenant_id)
    assert slot_refreshed.status == PTMSlotStatus.BOOKED

    # 7. Global Search & Portal Feed Verification
    search_res = service.global_search(tenant_id, "Math")
    assert len(search_res) >= 1

    parent_feed = service.get_parent_portal_feed(tenant_id, campus_id, "PARENT-A")
    assert len(parent_feed) >= 1
