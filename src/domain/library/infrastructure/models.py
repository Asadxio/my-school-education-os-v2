"""
Phase 3.3 — Milestone 8: Library Management Engine
SQLAlchemy Domain Models (all extending BaseEntity for Multi-Tenant RLS, OCC, Soft Delete, Audit)
"""

import uuid
from datetime import datetime, date, UTC
from enum import Enum as PyEnum
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    Date, DateTime, Time, Enum as SQLEnum, ForeignKey, JSON, Text, Numeric
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base, BaseEntity


# ── M8 ENUMS ─────────────────────────────────────────────────────────────────

class BookCopyStatus(str, PyEnum):
    AVAILABLE = "AVAILABLE"
    ISSUED = "ISSUED"
    RESERVED = "RESERVED"
    LOST = "LOST"
    DAMAGED = "DAMAGED"
    MAINTENANCE = "MAINTENANCE"


class BookCondition(str, PyEnum):
    NEW = "NEW"
    GOOD = "GOOD"
    FAIR = "FAIR"
    DAMAGED = "DAMAGED"
    LOST = "LOST"


class BookIssueStatus(str, PyEnum):
    ISSUED = "ISSUED"
    RETURNED = "RETURNED"
    OVERDUE = "OVERDUE"
    LOST = "LOST"


class ReservationStatus(str, PyEnum):
    PENDING = "PENDING"
    FULFILLED = "FULFILLED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class FineStatus(str, PyEnum):
    UNPAID = "UNPAID"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    PAID = "PAID"
    WAIVED = "WAIVED"


class FineReason(str, PyEnum):
    OVERDUE = "OVERDUE"
    LOST = "LOST"
    DAMAGED = "DAMAGED"


# ── MASTER METADATA MODELS ───────────────────────────────────────────────────

class AuthorDB(BaseEntity):
    """Author master entity."""
    __tablename__ = "library_authors"

    name = Column(String(200), nullable=False, index=True)
    biography = Column(Text, nullable=True)
    country = Column(String(100), nullable=True)


class PublisherDB(BaseEntity):
    """Publisher master entity."""
    __tablename__ = "library_publishers"

    name = Column(String(200), nullable=False, index=True)
    contact_email = Column(String(150), nullable=True)
    address = Column(Text, nullable=True)
    website = Column(String(200), nullable=True)


class BookCategoryDB(BaseEntity):
    """Book category taxonomy."""
    __tablename__ = "library_categories"

    name = Column(String(150), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)
    description = Column(Text, nullable=True)
    parent_category_id = Column(String, ForeignKey("library_categories.id"), nullable=True)


class RackDB(BaseEntity):
    """Physical storage rack location."""
    __tablename__ = "library_racks"

    name = Column(String(100), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)
    location_building = Column(String(100), nullable=True)
    floor = Column(String(50), nullable=True)


class ShelfDB(BaseEntity):
    """Physical shelf within a rack."""
    __tablename__ = "library_shelves"

    name = Column(String(100), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)
    rack_id = Column(String, ForeignKey("library_racks.id"), nullable=False, index=True)
    capacity = Column(Integer, default=50, nullable=False)


# ── CATALOG & COPIES ─────────────────────────────────────────────────────────

class BookDB(BaseEntity):
    """Master book catalog entry."""
    __tablename__ = "library_books_v2"

    isbn = Column(String(30), nullable=True, index=True)
    title = Column(String(300), nullable=False, index=True)
    author_id = Column(String, ForeignKey("library_authors.id"), nullable=True, index=True)
    publisher_id = Column(String, ForeignKey("library_publishers.id"), nullable=True, index=True)
    category_id = Column(String, ForeignKey("library_categories.id"), nullable=True, index=True)
    author_name = Column(String(200), nullable=True, index=True)
    publisher_name = Column(String(200), nullable=True)
    category_name = Column(String(150), nullable=True)
    edition = Column(String(50), nullable=True)
    publication_year = Column(Integer, nullable=True)
    language = Column(String(50), default="English", nullable=False)
    subject = Column(String(150), nullable=True, index=True)
    rack_id = Column(String, ForeignKey("library_racks.id"), nullable=True)
    shelf_id = Column(String, ForeignKey("library_shelves.id"), nullable=True)
    total_copies = Column(Integer, default=0, nullable=False)
    available_copies = Column(Integer, default=0, nullable=False)
    description = Column(Text, nullable=True)
    cover_image_url = Column(String(500), nullable=True)

    copies = relationship("BookCopyDB", back_populates="book", cascade="all, delete-orphan")


class BookCopyDB(BaseEntity):
    """Physical copy entity with barcode, accession register, and RFID support."""
    __tablename__ = "library_book_copies_v2"

    book_id = Column(String, ForeignKey("library_books_v2.id"), nullable=False, index=True)
    accession_number = Column(String(100), nullable=False, index=True)
    barcode = Column(String(100), nullable=False, index=True)
    rfid_tag = Column(String(100), nullable=True, index=True)
    status = Column(SQLEnum(BookCopyStatus), default=BookCopyStatus.AVAILABLE, nullable=False)
    condition = Column(SQLEnum(BookCondition), default=BookCondition.GOOD, nullable=False)
    acquisition_date = Column(Date, nullable=True)
    acquisition_cost = Column(Numeric(12, 2), default=0.0, nullable=False)
    replacement_cost = Column(Numeric(12, 2), default=0.0, nullable=False)
    location_note = Column(String(200), nullable=True)

    book = relationship("BookDB", back_populates="copies")


# ── MEMBERS & ISSUES / RETURNS ───────────────────────────────────────────────

class LibraryMemberDB(BaseEntity):
    """Library member account (student, teacher, or staff)."""
    __tablename__ = "library_members"

    user_id = Column(String, nullable=False, index=True)
    member_number = Column(String(100), nullable=False, index=True)
    role = Column(String(50), default="STUDENT", nullable=False)
    max_books_allowed = Column(Integer, default=3, nullable=False)
    current_issued_count = Column(Integer, default=0, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    notes = Column(Text, nullable=True)


class BookIssueDB(BaseEntity):
    """Circulation issue / return record."""
    __tablename__ = "library_issues"

    copy_id = Column(String, ForeignKey("library_book_copies_v2.id"), nullable=False, index=True)
    book_id = Column(String, ForeignKey("library_books_v2.id"), nullable=False, index=True)
    member_id = Column(String, nullable=False, index=True)
    borrower_role = Column(String(50), default="STUDENT", nullable=False)
    issued_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    due_date = Column(Date, nullable=False)
    returned_at = Column(DateTime, nullable=True)
    renewals_count = Column(Integer, default=0, nullable=False)
    status = Column(SQLEnum(BookIssueStatus), default=BookIssueStatus.ISSUED, nullable=False)
    condition_on_issue = Column(SQLEnum(BookCondition), default=BookCondition.GOOD, nullable=False)
    condition_on_return = Column(SQLEnum(BookCondition), nullable=True)
    notes = Column(Text, nullable=True)


class BookRenewalDB(BaseEntity):
    """Book renewal log."""
    __tablename__ = "library_renewals"

    issue_id = Column(String, ForeignKey("library_issues.id"), nullable=False, index=True)
    renewed_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    old_due_date = Column(Date, nullable=False)
    new_due_date = Column(Date, nullable=False)
    renewed_by = Column(String, nullable=False)


class BookReservationDB(BaseEntity):
    """Book reservation queue."""
    __tablename__ = "library_reservations_v2"

    book_id = Column(String, ForeignKey("library_books_v2.id"), nullable=False, index=True)
    member_id = Column(String, nullable=False, index=True)
    borrower_role = Column(String(50), default="STUDENT", nullable=False)
    queue_position = Column(Integer, default=1, nullable=False)
    status = Column(SQLEnum(ReservationStatus), default=ReservationStatus.PENDING, nullable=False)
    reserved_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    expires_at = Column(DateTime, nullable=True)
    auto_cancel_reason = Column(String(200), nullable=True)


class BookFineDB(BaseEntity):
    """Fine assessment record."""
    __tablename__ = "library_fines_v2"

    issue_id = Column(String, ForeignKey("library_issues.id"), nullable=True, index=True)
    member_id = Column(String, nullable=False, index=True)
    amount = Column(Numeric(12, 2), nullable=False)
    paid_amount = Column(Numeric(12, 2), default=0.0, nullable=False)
    waived_amount = Column(Numeric(12, 2), default=0.0, nullable=False)
    reason = Column(SQLEnum(FineReason), default=FineReason.OVERDUE, nullable=False)
    status = Column(SQLEnum(FineStatus), default=FineStatus.UNPAID, nullable=False)
    created_date = Column(Date, default=lambda: date.today(), nullable=False)
    paid_at = Column(DateTime, nullable=True)
    payment_reference = Column(String(100), nullable=True)


class LibraryStockVerificationDB(BaseEntity):
    """Inventory audit & stock verification run."""
    __tablename__ = "library_stock_verifications"

    verification_code = Column(String(100), nullable=False, index=True)
    status = Column(String(50), default="IN_PROGRESS", nullable=False)
    total_scanned = Column(Integer, default=0, nullable=False)
    missing_count = Column(Integer, default=0, nullable=False)
    damaged_count = Column(Integer, default=0, nullable=False)
    verified_by = Column(String, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)


class LibraryAuditDB(BaseEntity):
    """Immutable audit trail for all library operations."""
    __tablename__ = "library_audits_v2"

    event_type = Column(String(100), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    entity_name = Column(String(100), nullable=False)
    entity_id = Column(String, nullable=False)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


class LibrarySettingsDB(BaseEntity):
    """Tenant-level library settings."""
    __tablename__ = "library_settings"

    max_issue_days_student = Column(Integer, default=14, nullable=False)
    max_issue_days_teacher = Column(Integer, default=30, nullable=False)
    daily_fine_rate = Column(Numeric(10, 2), default=5.0, nullable=False)
    max_renewals_student = Column(Integer, default=1, nullable=False)
    max_renewals_teacher = Column(Integer, default=3, nullable=False)
    reservation_expiry_days = Column(Integer, default=3, nullable=False)
    lost_book_fine_multiplier = Column(Numeric(5, 2), default=1.5, nullable=False)
