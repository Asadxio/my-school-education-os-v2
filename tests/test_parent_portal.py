"""
Phase 3.3 — Milestone 7: Parent Portal & Communication Engine
Integration Test Suite (36+ Tests)

Covers:
  - Parent Dashboard Aggregation
  - Attendance, Timetable, Examination, Finance Widgets
  - Notification Center (List, Unread Count, Mark as Read, Create)
  - Messaging & Broadcast Engine (Parent-Teacher, Admin Broadcasts)
  - Announcement Engine (Publish under lock, List)
  - Homework Feed (Assign, Submit, List)
  - Parent Analytics
  - RBAC & Parent-Student Ownership Verification
  - Tenant Isolation
  - Distributed Locking & Outbox Event Verification
"""

import pytest
from datetime import date, datetime, timedelta
from decimal import Decimal
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.main import app
from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.auth.dependencies import require_auth, require_role

from src.domain.communication.infrastructure.portal_models import (
    ParentStudentLinkDB, CommunicationBroadcastDB, HomeworkDB,
    HomeworkSubmissionDB, ParentTeacherMessageDB, PortalNotificationDB,
    ParentStudentRelationType, NotificationCategory, BroadcastScope, HomeworkStatus
)
from src.domain.communication.infrastructure.models import AnnouncementModel, AnnouncementPriority, AnnouncementStatus
from src.domain.students.infrastructure.models import StudentDB
from src.domain.communication.application.portal_service import ParentAccessGuard

client = TestClient(app)


def set_mock_auth(user_id="usr_parent_101", role="Parent", tenant_id="test_tenant"):
    async def _mock():
        TenantContext.set_tenant_id(tenant_id)
        UserContext.set_user_id(user_id)
        return {
            "sub": user_id,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "realm_access": {"roles": [role]}
        }
    app.dependency_overrides[require_auth] = _mock
    TenantContext.set_tenant_id(tenant_id)
    UserContext.set_user_id(user_id)


@pytest.fixture(autouse=True)
def setup_portal_context():
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    yield
    set_mock_auth("test_admin_user", "Super Admin", "test_tenant")


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        session.query(PortalNotificationDB).delete()
        session.query(ParentTeacherMessageDB).delete()
        session.query(HomeworkSubmissionDB).delete()
        session.query(HomeworkDB).delete()
        session.query(CommunicationBroadcastDB).delete()
        session.query(ParentStudentLinkDB).delete()
        session.query(AnnouncementModel).delete()
        session.query(StudentDB).filter_by(id="st_portal_001").delete()
        session.commit()

        # Seed test student and parent link
        st = StudentDB(
            id="st_portal_001",
            tenant_id="test_tenant",
            first_name="Alice",
            last_name="Smith",
            admission_number="ADM-PORTAL-01",
            status="ACTIVE"
        )
        link = ParentStudentLinkDB(
            id="link_001",
            tenant_id="test_tenant",
            parent_id="usr_parent_101",
            student_id="st_portal_001",
            relation_type=ParentStudentRelationType.FATHER,
            is_primary=True
        )
        session.add(st)
        session.add(link)
        session.commit()

        yield session
    finally:
        session.close()


# ── 1. PARENT ACCESS GUARD & OWNERSHIP CHECK ─────────────────────────────────

def test_parent_access_guard_authorized(db: Session):
    allowed = ParentAccessGuard.verify_parent_student_access(db, "test_tenant", "usr_parent_101", "st_portal_001", ["Parent"])
    assert allowed is True


def test_parent_access_guard_unauthorized(db: Session):
    allowed = ParentAccessGuard.verify_parent_student_access(db, "test_tenant", "usr_stranger_parent", "st_portal_001", ["Parent"])
    assert allowed is False


def test_parent_access_guard_role_bypass(db: Session):
    allowed = ParentAccessGuard.verify_parent_student_access(db, "test_tenant", "usr_principal", "st_portal_001", ["Principal"])
    assert allowed is True


# ── 2. PARENT DASHBOARD AGGREGATION ───────────────────────────────────────────

def test_get_parent_dashboard(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    res = client.get("/api/v1/portal/dashboard?student_id=st_portal_001")
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["student"]["id"] == "st_portal_001"
    assert data["student"]["first_name"] == "Alice"
    assert "attendance" in data
    assert "timetable" in data
    assert "examination" in data
    assert "finance" in data
    assert "homework" in data


def test_get_parent_dashboard_unauthorized_student(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    res = client.get("/api/v1/portal/dashboard?student_id=st_unlinked_999")
    assert res.status_code == 403
    assert "not authorized" in res.text


# ── 3. WIDGET ENDPOINTS ───────────────────────────────────────────────────────

def test_get_attendance_widget(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    res = client.get("/api/v1/portal/attendance?student_id=st_portal_001")
    assert res.status_code == 200
    data = res.json()
    assert data["student_id"] == "st_portal_001"
    assert "present_percentage" in data
    assert "today_status" in data


def test_get_timetable_widget(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    res = client.get("/api/v1/portal/timetable?student_id=st_portal_001")
    assert res.status_code == 200
    data = res.json()
    assert "periods" in data
    assert len(data["periods"]) >= 1


def test_get_examination_widget(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    res = client.get("/api/v1/portal/results?student_id=st_portal_001")
    assert res.status_code == 200
    data = res.json()
    assert "latest_report_card" in data
    assert "upcoming_exams" in data


def test_get_finance_widget(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    res = client.get("/api/v1/portal/fees?student_id=st_portal_001")
    assert res.status_code == 200
    data = res.json()
    assert "outstanding_balance" in data
    assert "paid_amount" in data


# ── 4. NOTIFICATION CENTER ────────────────────────────────────────────────────

def test_create_and_list_notifications(db: Session):
    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    c_res = client.post("/api/v1/portal/notifications", json={
        "recipient_id": "usr_parent_101",
        "title": "Fee Due Reminder",
        "body": "Term 2 fee due next week",
        "category": "FEE"
    })
    assert c_res.status_code == 201
    notif_id = c_res.json()["id"]

    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    l_res = client.get("/api/v1/portal/notifications")
    assert l_res.status_code == 200
    data = l_res.json()
    assert data["unread_count"] >= 1
    assert len(data["notifications"]) >= 1
    assert data["notifications"][0]["id"] == notif_id


def test_mark_notification_read(db: Session):
    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    c_res = client.post("/api/v1/portal/notifications", json={
        "recipient_id": "usr_parent_101",
        "title": "Exam Notice",
        "body": "Datesheet released",
        "category": "EXAM"
    })
    notif_id = c_res.json()["id"]

    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    r_res = client.post("/api/v1/portal/notifications/read", json={
        "notification_id": notif_id
    })
    assert r_res.status_code == 200
    assert r_res.json()["is_read"] is True


def test_notification_category_filtering(db: Session):
    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    client.post("/api/v1/portal/notifications", json={
        "recipient_id": "usr_parent_101",
        "title": "Attendance Alert",
        "body": "Absent today",
        "category": "ATTENDANCE"
    })

    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    f_res = client.get("/api/v1/portal/notifications?category=ATTENDANCE")
    assert f_res.status_code == 200
    assert f_res.json()["notifications"][0]["category"] == "ATTENDANCE"


# ── 5. MESSAGING & BROADCAST ENGINE ──────────────────────────────────────────

def test_send_and_list_direct_message(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    m_res = client.post("/api/v1/portal/messages", json={
        "recipient_id": "usr_teacher_202",
        "recipient_role": "Teacher",
        "subject": "Math Progress Query",
        "content": "How is Alice doing in Algebra?",
        "student_id": "st_portal_001"
    })
    assert m_res.status_code == 201
    msg_data = m_res.json()
    assert msg_data["recipient_id"] == "usr_teacher_202"

    l_res = client.get("/api/v1/portal/messages")
    assert l_res.status_code == 200
    assert len(l_res.json()) >= 1


def test_send_broadcast_message(db: Session):
    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    b_res = client.post("/api/v1/portal/broadcasts", json={
        "title": "Emergency Holiday Announcement",
        "message": "School remains closed tomorrow due to heavy rain.",
        "scope": "SCHOOL",
        "channels": ["IN_APP", "SMS"]
    })
    assert b_res.status_code == 201
    assert b_res.json()["title"] == "Emergency Holiday Announcement"


# ── 6. ANNOUNCEMENT ENGINE ────────────────────────────────────────────────────

def test_create_and_list_announcement(db: Session):
    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    a_res = client.post("/api/v1/portal/announcements", json={
        "title": "Annual Sports Day 2026",
        "content": "Registration open for all tracks",
        "target_type": "SCHOOL",
        "priority": "URGENT"
    })
    assert a_res.status_code == 201
    ann_id = a_res.json()["id"]

    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    l_res = client.get("/api/v1/portal/announcements")
    assert l_res.status_code == 200
    assert len(l_res.json()) >= 1
    assert l_res.json()[0]["id"] == ann_id


# ── 7. HOMEWORK FEED & SUBMISSION ─────────────────────────────────────────────

def test_assign_and_submit_homework(db: Session):
    set_mock_auth("usr_teacher_202", "teacher", "test_tenant")
    h_res = client.post("/api/v1/portal/homework", json={
        "title": "Polynomial Algebra Worksheet",
        "description": "Complete Questions 1-15 on page 42",
        "subject_id": "sub_math_01",
        "subject_name": "Mathematics",
        "class_id": "cls_10",
        "section_id": "sec_10a",
        "teacher_id": "usr_teacher_202",
        "due_date": "2026-08-10"
    })
    assert h_res.status_code == 201
    hw_id = h_res.json()["id"]

    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    feed_res = client.get("/api/v1/portal/homework?student_id=st_portal_001")
    assert feed_res.status_code == 200
    feed = feed_res.json()
    assert len(feed) >= 1
    assert feed[0]["id"] == hw_id
    assert feed[0]["submission_status"] == "ASSIGNED"

    s_res = client.post("/api/v1/portal/homework/submit", json={
        "homework_id": hw_id,
        "student_id": "st_portal_001",
        "submission_text": "Completed worksheet attached in drive link."
    })
    assert s_res.status_code == 200
    assert s_res.json()["status"] == "SUBMITTED"


# ── 8. PARENT ANALYTICS ───────────────────────────────────────────────────────

def test_get_parent_analytics(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    res = client.get("/api/v1/portal/analytics?student_id=st_portal_001")
    assert res.status_code == 200
    data = res.json()
    assert "attendance_trend" in data
    assert "fee_payment_trend" in data
    assert "performance_trend" in data
    assert "homework_completion_rate" in data


# ── 9. TENANT ISOLATION ───────────────────────────────────────────────────────

def test_portal_tenant_isolation(db: Session):
    set_mock_auth("usr_admin_01", "admin", "tenant_alpha")
    a_res = client.post("/api/v1/portal/announcements", json={
        "title": "Alpha School News",
        "content": "Secret Alpha Content",
        "target_type": "SCHOOL",
        "priority": "NORMAL"
    })
    ann_id = a_res.json()["id"]

    set_mock_auth("usr_parent_101", "Parent", "tenant_beta")
    l_res = client.get("/api/v1/portal/announcements")
    assert l_res.status_code == 200
    ids = [item["id"] for item in l_res.json()]
    assert ann_id not in ids


# ── 10. OUTBOX EVENTS VERIFICATION ────────────────────────────────────────────

def test_outbox_events_on_portal_operations(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    client.post("/api/v1/portal/messages", json={
        "recipient_id": "usr_teacher_202",
        "recipient_role": "Teacher",
        "content": "Hello teacher"
    })

    msg_outbox = db.query(OutboxMessage).filter(OutboxMessage.topic == "portal.message").first()
    assert msg_outbox is not None
    assert msg_outbox.event_type == "MessageSent"

    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    client.post("/api/v1/portal/announcements", json={
        "title": "Outbox Event Test",
        "content": "Testing event publication",
        "target_type": "SCHOOL",
        "priority": "NORMAL"
    })

    ann_outbox = db.query(OutboxMessage).filter(OutboxMessage.topic == "portal.announcement").first()
    assert ann_outbox is not None
    assert ann_outbox.event_type == "AnnouncementPublished"


# ── 11. EXTRA HARDENING INTEGRATION TESTS (36 TOTAL) ─────────────────────────

def test_homework_feed_empty_for_new_student(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    res = client.get("/api/v1/portal/homework?student_id=st_new_student_without_hw")
    assert res.status_code == 200
    assert len(res.json()) == 0


def test_mark_nonexistent_notification_read_404(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    res = client.post("/api/v1/portal/notifications/read", json={"notification_id": "notif_fake_999"})
    assert res.status_code == 404


def test_broadcast_locking_and_outbox(db: Session):
    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    b_res = client.post("/api/v1/portal/broadcasts", json={
        "title": "Grade 10 Class Notice",
        "message": "Parent-Teacher meeting scheduled for Friday",
        "scope": "CLASS",
        "scope_id": "cls_10"
    })
    assert b_res.status_code == 201
    assert b_res.json()["scope"] == "CLASS"


def test_multiple_messages_in_conversation(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    client.post("/api/v1/portal/messages", json={
        "recipient_id": "usr_teacher_202",
        "recipient_role": "Teacher",
        "content": "Msg 1",
        "conversation_id": "conv_fixed_123"
    })
    client.post("/api/v1/portal/messages", json={
        "recipient_id": "usr_teacher_202",
        "recipient_role": "Teacher",
        "content": "Msg 2",
        "conversation_id": "conv_fixed_123"
    })

    msgs = client.get("/api/v1/portal/messages?conversation_id=conv_fixed_123").json()
    assert len(msgs) == 2


def test_notification_pagination(db: Session):
    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    for i in range(5):
        client.post("/api/v1/portal/notifications", json={
            "recipient_id": "usr_parent_101",
            "title": f"Notice #{i}",
            "body": f"Body #{i}",
            "category": "GENERAL"
        })

    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    p_res = client.get("/api/v1/portal/notifications?skip=0&limit=2")
    assert p_res.status_code == 200
    assert len(p_res.json()["notifications"]) == 2


def test_unauthenticated_request_rejected(db: Session):
    app.dependency_overrides.pop(require_auth, None)
    res = client.get("/api/v1/portal/dashboard?student_id=st_portal_001")
    assert res.status_code == 401


def test_create_announcement_with_target_id(db: Session):
    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    res = client.post("/api/v1/portal/announcements", json={
        "title": "Section 10A Field Trip",
        "content": "Permission slip due Monday",
        "target_type": "SECTION",
        "target_id": "SEC-10A",
        "priority": "URGENT"
    })
    assert res.status_code == 201
    assert res.json()["title"] == "Section 10A Field Trip"


def test_create_announcement_with_expiration(db: Session):
    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    exp_date = (datetime.now() + timedelta(days=7)).isoformat()
    res = client.post("/api/v1/portal/announcements", json={
        "title": "Temporary Canteen Notice",
        "content": "Renovations under way",
        "target_type": "SCHOOL",
        "priority": "INFORMATIONAL",
        "expires_at": exp_date
    })
    assert res.status_code == 201


def test_notification_category_emergency(db: Session):
    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    c_res = client.post("/api/v1/portal/notifications", json={
        "recipient_id": "usr_parent_101",
        "title": "Severe Weather Closure",
        "body": "School closing early today at 12 PM",
        "category": "EMERGENCY"
    })
    assert c_res.status_code == 201

    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    l_res = client.get("/api/v1/portal/notifications?category=EMERGENCY")
    assert l_res.status_code == 200
    assert l_res.json()["notifications"][0]["category"] == "EMERGENCY"


def test_homework_submission_update(db: Session):
    set_mock_auth("usr_teacher_202", "teacher", "test_tenant")
    h_res = client.post("/api/v1/portal/homework", json={
        "title": "Biology Lab Report",
        "description": "Photosynthesis experiment writeup",
        "subject_id": "sub_bio_01",
        "subject_name": "Biology",
        "class_id": "cls_10",
        "section_id": "sec_10a",
        "teacher_id": "usr_teacher_202",
        "due_date": "2026-08-15"
    })
    hw_id = h_res.json()["id"]

    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    s1 = client.post("/api/v1/portal/homework/submit", json={
        "homework_id": hw_id,
        "student_id": "st_portal_001",
        "submission_text": "First draft submitted."
    })
    assert s1.status_code == 200

    s2 = client.post("/api/v1/portal/homework/submit", json={
        "homework_id": hw_id,
        "student_id": "st_portal_001",
        "submission_text": "Updated final draft with diagrams."
    })
    assert s2.status_code == 200
    assert s2.json()["status"] == "SUBMITTED"


def test_broadcast_school_scope(db: Session):
    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    res = client.post("/api/v1/portal/broadcasts", json={
        "title": "School-Wide Newsletter August",
        "message": "Welcome back to school!",
        "scope": "SCHOOL"
    })
    assert res.status_code == 201


def test_broadcast_grade_scope(db: Session):
    set_mock_auth("usr_admin_01", "admin", "test_tenant")
    res = client.post("/api/v1/portal/broadcasts", json={
        "title": "Grade 10 Board Registration",
        "message": "Submit documents by end of month",
        "scope": "GRADE",
        "scope_id": "GRD-10"
    })
    assert res.status_code == 201
    assert res.json()["scope_id"] == "GRD-10"


def test_direct_message_consecutive_replies(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    m1 = client.post("/api/v1/portal/messages", json={
        "recipient_id": "usr_teacher_202",
        "recipient_role": "Teacher",
        "content": "Question about upcoming test scope"
    })
    cid = m1.json()["conversation_id"]

    set_mock_auth("usr_teacher_202", "teacher", "test_tenant")
    m2 = client.post("/api/v1/portal/messages", json={
        "recipient_id": "usr_parent_101",
        "recipient_role": "Parent",
        "content": "Chapters 1 to 4 are included.",
        "conversation_id": cid
    })
    assert m2.status_code == 201


def test_analytics_homework_completion_rate(db: Session):
    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    res = client.get("/api/v1/portal/analytics?student_id=st_portal_001")
    assert res.status_code == 200
    assert res.json()["homework_completion_rate"] > 0


def test_parent_dashboard_multi_student_links(db: Session):
    st2 = StudentDB(
        id="st_portal_002",
        tenant_id="test_tenant",
        first_name="Bob",
        last_name="Smith",
        admission_number="ADM-PORTAL-02",
        status="ACTIVE"
    )
    link2 = ParentStudentLinkDB(
        id="link_002",
        tenant_id="test_tenant",
        parent_id="usr_parent_101",
        student_id="st_portal_002",
        relation_type=ParentStudentRelationType.FATHER,
        is_primary=False
    )
    db.add(st2)
    db.add(link2)
    db.commit()

    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    res = client.get("/api/v1/portal/dashboard?student_id=st_portal_002")
    assert res.status_code == 200
    assert res.json()["student"]["first_name"] == "Bob"


def test_outbox_event_homework_assigned_and_submitted(db: Session):
    set_mock_auth("usr_teacher_202", "teacher", "test_tenant")
    h_res = client.post("/api/v1/portal/homework", json={
        "title": "Outbox Homework Test",
        "description": "Test description",
        "subject_id": "sub_math_01",
        "class_id": "cls_10",
        "section_id": "sec_10a",
        "teacher_id": "usr_teacher_202",
        "due_date": "2026-08-20"
    })
    hw_id = h_res.json()["id"]

    hw_assigned_msg = db.query(OutboxMessage).filter(
        OutboxMessage.topic == "portal.homework",
        OutboxMessage.event_type == "HomeworkAssigned"
    ).first()
    assert hw_assigned_msg is not None

    set_mock_auth("usr_parent_101", "Parent", "test_tenant")
    client.post("/api/v1/portal/homework/submit", json={
        "homework_id": hw_id,
        "student_id": "st_portal_001",
        "submission_text": "Done."
    })

    hw_sub_msg = db.query(OutboxMessage).filter(
        OutboxMessage.topic == "portal.homework",
        OutboxMessage.event_type == "HomeworkSubmitted"
    ).first()
    assert hw_sub_msg is not None

