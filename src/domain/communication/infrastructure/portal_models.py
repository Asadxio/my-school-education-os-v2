"""
Phase 3.3 — Milestone 7: Parent Portal & Communication Engine
SQLAlchemy Models (using BaseEntity for RLS, OCC, Soft Delete, Audit)
"""

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Date, Time,
    Text, Numeric, ForeignKey, Enum as SAEnum, JSON
)
from sqlalchemy.orm import relationship
from datetime import datetime, UTC
from enum import Enum as PyEnum

from src.shared.events.outbox import BaseEntity


# ── M7 Enums ─────────────────────────────────────────────────────────────────

class ParentStudentRelationType(str, PyEnum):
    FATHER = "FATHER"
    MOTHER = "MOTHER"
    GUARDIAN = "GUARDIAN"
    OTHER = "OTHER"


class NotificationCategory(str, PyEnum):
    ANNOUNCEMENT = "ANNOUNCEMENT"
    EMERGENCY = "EMERGENCY"
    FEE = "FEE"
    EXAM = "EXAM"
    ATTENDANCE = "ATTENDANCE"
    HOMEWORK = "HOMEWORK"
    GENERAL = "GENERAL"


class BroadcastScope(str, PyEnum):
    SCHOOL = "SCHOOL"
    CAMPUS = "CAMPUS"
    GRADE = "GRADE"
    CLASS = "CLASS"
    SECTION = "SECTION"


class HomeworkStatus(str, PyEnum):
    ASSIGNED = "ASSIGNED"
    SUBMITTED = "SUBMITTED"
    GRADED = "GRADED"
    LATE = "LATE"
    MISSING = "MISSING"


# ── Parent-Student Relationship Link ──────────────────────────────────────────

class ParentStudentLinkDB(BaseEntity):
    """
    Links parent user ID to student ID for strict ownership check in Parent Portal.
    Extends BaseEntity for tenant-scoped RLS.
    """
    __tablename__ = "portal_parent_student_links"

    parent_id = Column(String, nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    relation_type = Column(SAEnum(ParentStudentRelationType), default=ParentStudentRelationType.GUARDIAN, nullable=False)
    is_primary = Column(Boolean, default=True, nullable=False)
    notes = Column(String(300), nullable=True)


# ── Communication Broadcasts ──────────────────────────────────────────────────

class CommunicationBroadcastDB(BaseEntity):
    """
    Admin, Section, and Class broadcast messages with outbox event support.
    """
    __tablename__ = "portal_broadcasts"

    sender_id = Column(String, nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    scope = Column(SAEnum(BroadcastScope), nullable=False)
    scope_id = Column(String, nullable=True, index=True)   # grade_id / section_id / campus_id
    channels = Column(JSON, nullable=True)                 # ["IN_APP", "SMS", "EMAIL", "PUSH"]
    target_role = Column(String(50), default="PARENT", nullable=False)
    sent_at = Column(DateTime, default=lambda: datetime.now(UTC), nullable=False)


# ── Homework Engine ───────────────────────────────────────────────────────────

class HomeworkDB(BaseEntity):
    """
    Homework assignment feed for students/parents.
    """
    __tablename__ = "portal_homework"

    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    subject_id = Column(String, nullable=False, index=True)
    subject_name = Column(String(100), nullable=True)
    class_id = Column(String, nullable=False, index=True)
    section_id = Column(String, nullable=False, index=True)
    teacher_id = Column(String, nullable=False, index=True)
    due_date = Column(Date, nullable=False)
    max_marks = Column(Float, default=100.0, nullable=False)
    attachments = Column(JSON, nullable=True)   # list of attachment dicts

    submissions = relationship("HomeworkSubmissionDB", back_populates="homework", cascade="all, delete-orphan")


class HomeworkSubmissionDB(BaseEntity):
    """
    Student homework submission & grading record.
    """
    __tablename__ = "portal_homework_submissions"

    homework_id = Column(String, ForeignKey("portal_homework.id"), nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    submission_text = Column(Text, nullable=True)
    submitted_at = Column(DateTime, nullable=True)
    status = Column(SAEnum(HomeworkStatus), default=HomeworkStatus.ASSIGNED, nullable=False)
    obtained_marks = Column(Float, nullable=True)
    teacher_feedback = Column(Text, nullable=True)
    attachments = Column(JSON, nullable=True)

    homework = relationship("HomeworkDB", back_populates="submissions")


# ── Parent-Teacher Direct Messaging ───────────────────────────────────────────

class ParentTeacherMessageDB(BaseEntity):
    """
    Direct messaging between Parents and Teachers with read receipts.
    """
    __tablename__ = "portal_messages"

    conversation_id = Column(String(80), nullable=False, index=True)
    sender_id = Column(String, nullable=False, index=True)
    sender_role = Column(String(30), nullable=False)
    recipient_id = Column(String, nullable=False, index=True)
    recipient_role = Column(String(30), nullable=False)
    student_id = Column(String, nullable=True, index=True)
    subject = Column(String(200), nullable=True)
    content = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)
    read_at = Column(DateTime, nullable=True)


# ── Notification Center Items ─────────────────────────────────────────────────

class PortalNotificationDB(BaseEntity):
    """
    Notification center item for parents with categories and read tracking.
    """
    __tablename__ = "portal_notifications"

    recipient_id = Column(String, nullable=False, index=True)
    recipient_role = Column(String(30), default="PARENT", nullable=False)
    category = Column(SAEnum(NotificationCategory), default=NotificationCategory.GENERAL, nullable=False)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    payload = Column(JSON, nullable=True)
    is_read = Column(Boolean, default=False, nullable=False)
    read_at = Column(DateTime, nullable=True)
