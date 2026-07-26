import pytest
from datetime import date
from fastapi.testclient import TestClient
from src.main import app

from src.domain.communication.presentation.api import get_db
from src.shared.auth.tenant import TenantContext

client = TestClient(app)
TENANT_ID = "tenant_test"


def test_api_communication_full_workflow(db_session):
    token = TenantContext.set_tenant_id(TENANT_ID)

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        tenant_qs = f"?tenant_id={TENANT_ID}"

        # 1. Create Announcement
        ann_payload = {
            "campus_id": "campus_01",
            "title": "API Announcement Title",
            "content": "API announcement content body.",
            "author_id": "PRINCIPAL-01",
            "target_type": "SCHOOL",
            "priority": "URGENT",
        }
        r = client.post(f"/api/v1/communication/announcements{tenant_qs}", json=ann_payload)
        assert r.status_code == 201
        ann = r.json()
        ann_id = ann["id"]
        assert ann["status"] == "DRAFT"
        assert ann["version"] == 1

        # Edit Announcement (CTO #9 versioning)
        edit_payload = {
            "title": "API Announcement Title Updated",
            "content": "API announcement content updated body.",
            "edited_by": "PRINCIPAL-01",
        }
        r = client.put(f"/api/v1/communication/announcements/{ann_id}{tenant_qs}", json=edit_payload)
        assert r.status_code == 200
        assert r.json()["version"] == 2

        # Publish Announcement
        r = client.patch(f"/api/v1/communication/announcements/{ann_id}/publish{tenant_qs}&published_by=PRINCIPAL-01")
        assert r.status_code == 200
        assert r.json()["status"] == "PUBLISHED"

        # Record Read Receipt
        r = client.post(f"/api/v1/communication/announcements/{ann_id}/read{tenant_qs}&recipient_id=PARENT-API-1&recipient_type=PARENT")
        assert r.status_code == 200
        assert r.json()["recorded"] is True

        # 2. Configure Notification Template & Queue Notification
        tmpl_payload = {
            "event_type": "ATTENDANCE_ABSENT",
            "name": "Absent API Template",
            "title_template": "Absent: {student_name}",
            "body_template": "{student_name} is absent on {date}",
            "channel": "IN_APP",
        }
        r = client.post(f"/api/v1/communication/templates{tenant_qs}", json=tmpl_payload)
        assert r.status_code == 201

        queue_payload = {
            "recipient_id": "PARENT-API-1",
            "recipient_role": "PARENT",
            "event_type": "ATTENDANCE_ABSENT",
            "variables": {"student_name": "Oliver", "date": "2026-09-01"},
        }
        r = client.post(f"/api/v1/communication/notifications/queue{tenant_qs}", json=queue_payload)
        assert r.status_code == 201
        notif_id = r.json()["id"]

        # Fetch Notifications
        r = client.get(f"/api/v1/communication/notifications/PARENT-API-1{tenant_qs}")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        # Mark Notification Read
        r = client.patch(f"/api/v1/communication/notifications/{notif_id}/read{tenant_qs}")
        assert r.status_code == 200
        assert r.json()["status"] == "READ"

        # 3. Direct Message Workflow (Parent -> Teacher)
        msg_payload = {
            "sender_id": "PARENT-API-1",
            "sender_role": "PARENT",
            "recipient_id": "TEACHER-API-1",
            "recipient_role": "TEACHER",
            "body": "Hello Teacher, how is Oliver doing?",
            "subject": "Inquiry",
            "office_hours_policy": "DELIVER_IMMEDIATELY",
        }
        r = client.post(f"/api/v1/communication/messages{tenant_qs}", json=msg_payload)
        assert r.status_code == 201
        msg_id = r.json()["id"]
        conv_id = r.json()["conversation_id"]

        # Fetch conversations
        r = client.get(f"/api/v1/communication/messages/conversations/PARENT-API-1{tenant_qs}")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        # Fetch thread messages
        r = client.get(f"/api/v1/communication/messages/thread/{conv_id}{tenant_qs}&user_id=PARENT-API-1")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        # Flag message
        r = client.patch(f"/api/v1/communication/messages/{msg_id}/flag{tenant_qs}",
                         json={"flagged_by": "ADMIN-01", "reason": "Keyword check"})
        assert r.status_code == 200
        assert r.json()["is_flagged"] is True

        # Review flagged message
        r = client.patch(f"/api/v1/communication/messages/{msg_id}/review{tenant_qs}",
                         json={"reviewer_id": "PRINCIPAL-01", "action_taken": "APPROVED_SAFE"})
        assert r.status_code == 200

        # 4. PTM Workflow
        slot_payload = {
            "campus_id": "campus_01",
            "teacher_id": "TEACHER-API-1",
            "meeting_date": "2026-10-25",
            "start_time": "10:00:00",
            "end_time": "10:30:00",
            "mode": "IN_PERSON",
            "location_or_link": "Room 101",
            "max_bookings": 1,
        }
        r = client.post(f"/api/v1/communication/ptm/slots{tenant_qs}", json=slot_payload)
        assert r.status_code == 201
        slot_id = r.json()["id"]

        # List available slots
        r = client.get(f"/api/v1/communication/ptm/slots{tenant_qs}&campus_id=campus_01")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        # Book slot
        book_payload = {
            "parent_id": "PARENT-API-1",
            "student_id": "STU-API-1",
            "agenda": "Math performance review",
        }
        r = client.post(f"/api/v1/communication/ptm/slots/{slot_id}/book{tenant_qs}", json=book_payload)
        assert r.status_code == 201
        booking_id = r.json()["id"]

        # Approve booking
        r = client.patch(f"/api/v1/communication/ptm/bookings/{booking_id}/status{tenant_qs}",
                         json={"status": "APPROVED", "teacher_notes": "Confirmed for 10:00 AM"})
        assert r.status_code == 200
        assert r.json()["status"] == "APPROVED"

        # 5. Attachment Creation
        att_payload = {
            "file_name": "report.pdf",
            "mime_type": "application/pdf",
            "size_bytes": 102400,
            "storage_key": "s3://key/report.pdf",
            "message_id": msg_id,
        }
        r = client.post(f"/api/v1/communication/attachments{tenant_qs}", json=att_payload)
        assert r.status_code == 201

        # 6. Global Search, Portal Aggregators & Analytics
        r = client.get(f"/api/v1/communication/search{tenant_qs}&q=API")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        r = client.get(f"/api/v1/communication/portals/parent/PARENT-API-1{tenant_qs}&campus_id=campus_01")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        r = client.get(f"/api/v1/communication/analytics{tenant_qs}&campus_id=campus_01")
        assert r.status_code == 200
        assert r.json()["total_announcements"] >= 1
    finally:
        app.dependency_overrides.clear()
        TenantContext.reset_tenant_id(token)
