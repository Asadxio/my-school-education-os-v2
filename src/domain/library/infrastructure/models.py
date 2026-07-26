import uuid
from datetime import datetime, date
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    Date, DateTime, Time, Enum as SQLEnum, ForeignKey, JSON, Text,
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base
from src.shared.domain.enums import (
    BookCopyStatus, LoanStatus, FineStatus,
    FineTransactionType, ReservationStatus, BookCondition,
)


# ─────────────────────────────────────────────────────────────
# 1. BookCatalogModel (CTO #11 — procurement & acquisition)
# ─────────────────────────────────────────────────────────────
class BookCatalogModel(Base):
    """Master book catalog entry in the library."""
    __tablename__ = "library_books"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=False, index=True)
    isbn = Column(String, nullable=True, index=True)
    title = Column(String, nullable=False, index=True)
    author = Column(String, nullable=False, index=True)
    publisher = Column(String, nullable=True)
    edition = Column(String, nullable=True)
    publication_year = Column(Integer, nullable=True)
    category = Column(String, nullable=False, index=True)  # e.g. "Science", "Literature"
    subject = Column(String, nullable=True, index=True)
    language = Column(String, nullable=False, default="English")
    rack_location = Column(String, nullable=True)         # Shelf location e.g. "A-12-3"
    purchase_order = Column(String, nullable=True)        # CTO #11
    vendor = Column(String, nullable=True)                # CTO #11
    invoice_reference = Column(String, nullable=True)     # CTO #11
    donation_flag = Column(Boolean, nullable=False, default=False)  # CTO #11

    copies = relationship("BookCopyModel", back_populates="catalog",
                          cascade="all, delete-orphan", lazy="select")
    reservations = relationship("BookReservationModel", back_populates="catalog",
                                cascade="all, delete-orphan", lazy="select")


# ─────────────────────────────────────────────────────────────
# 2. BookCopyModel (CTO #1, #5, #6 — copy tracking & RFID)
# ─────────────────────────────────────────────────────────────
class BookCopyModel(Base):
    """Physical book copy tracking with accession #, barcode, valuation, RFID, and condition."""
    __tablename__ = "library_book_copies"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    book_id = Column(String, ForeignKey("library_books.id"), nullable=False, index=True)
    accession_number = Column(String, nullable=False, unique=True, index=True)  # e.g. ACC-2026-001
    barcode = Column(String, nullable=False, unique=True, index=True)           # Optical barcode
    rfid_tag = Column(String, nullable=True, index=True)                        # CTO #6: RFID tag
    rfid_status = Column(String, nullable=True, default="INACTIVE")             # CTO #6: ACTIVE/INACTIVE
    status = Column(SQLEnum(BookCopyStatus), nullable=False, default=BookCopyStatus.AVAILABLE)
    condition = Column(SQLEnum(BookCondition), nullable=False, default=BookCondition.GOOD)
    acquisition_date = Column(Date, nullable=True)                             # CTO #1
    acquisition_cost = Column(Float, nullable=True)                            # CTO #1
    supplier_id = Column(String, nullable=True)                                # CTO #1
    funding_source = Column(String, nullable=True)                             # CTO #1
    replacement_cost = Column(Float, nullable=True)                            # CTO #1

    catalog = relationship("BookCatalogModel", back_populates="copies")
    loans = relationship("CirculationLoanModel", back_populates="copy",
                          cascade="all, delete-orphan", lazy="select")


# ─────────────────────────────────────────────────────────────
# 3. CirculationLoanModel (CTO #4, #5 — loan history & renewal)
# ─────────────────────────────────────────────────────────────
class CirculationLoanModel(Base):
    """Circulation loan record tracking issues, returns, condition, and renewal history."""
    __tablename__ = "library_loans"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=False, index=True)
    copy_id = Column(String, ForeignKey("library_book_copies.id"), nullable=False, index=True)
    borrower_id = Column(String, nullable=False, index=True)  # Student ID / Teacher ID
    borrower_role = Column(String, nullable=False)            # STUDENT, TEACHER, STAFF
    issued_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    due_date = Column(Date, nullable=False)
    returned_at = Column(DateTime, nullable=True)
    renewals_count = Column(Integer, nullable=False, default=0)
    renewal_history = Column(JSON, nullable=True)              # CTO #4: list of [{renewed_at, previous_due_date}]
    status = Column(SQLEnum(LoanStatus), nullable=False, default=LoanStatus.ISSUED)
    condition_before_issue = Column(SQLEnum(BookCondition), nullable=False, default=BookCondition.GOOD)  # CTO #5
    condition_after_return = Column(SQLEnum(BookCondition), nullable=True)                                  # CTO #5
    damage_notes = Column(Text, nullable=True)                                                             # CTO #5
    inspection_by = Column(String, nullable=True)                                                          # CTO #5

    copy = relationship("BookCopyModel", back_populates="loans")
    fines = relationship("LibraryFineModel", back_populates="loan",
                         cascade="all, delete-orphan", lazy="select")


# ─────────────────────────────────────────────────────────────
# 4. LibraryFineModel & 5. FineTransactionModel (CTO #2 — ledger)
# ─────────────────────────────────────────────────────────────
class LibraryFineModel(Base):
    """Library fine header record for overdue loans or book damage."""
    __tablename__ = "library_fines"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    loan_id = Column(String, ForeignKey("library_loans.id"), nullable=True, index=True)
    borrower_id = Column(String, nullable=False, index=True)
    borrower_role = Column(String, nullable=False)
    fine_amount = Column(Float, nullable=False)
    paid_amount = Column(Float, nullable=False, default=0.0)
    waived_amount = Column(Float, nullable=False, default=0.0)
    status = Column(SQLEnum(FineStatus), nullable=False, default=FineStatus.UNPAID)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    loan = relationship("CirculationLoanModel", back_populates="fines")
    transactions = relationship("LibraryFineTransactionModel", back_populates="fine",
                                cascade="all, delete-orphan", lazy="select")


class LibraryFineTransactionModel(Base):
    """Immutable financial ledger for library fine creations, payments, waivers (CTO #2)."""
    __tablename__ = "library_fine_transactions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    fine_id = Column(String, ForeignKey("library_fines.id"), nullable=False, index=True)
    transaction_type = Column(SQLEnum(FineTransactionType), nullable=False)  # CREATED, PAYMENT, WAIVER, ADJUSTMENT
    amount = Column(Float, nullable=False)
    performed_by = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    remarks = Column(Text, nullable=True)

    fine = relationship("LibraryFineModel", back_populates="transactions")


# ─────────────────────────────────────────────────────────────
# 6. BookReservationModel (CTO #3 — reservation queue)
# ─────────────────────────────────────────────────────────────
class BookReservationModel(Base):
    """Book reservation queue tracking position, notification, and expiration (CTO #3)."""
    __tablename__ = "library_reservations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    book_id = Column(String, ForeignKey("library_books.id"), nullable=False, index=True)
    borrower_id = Column(String, nullable=False, index=True)
    borrower_role = Column(String, nullable=False)
    queue_position = Column(Integer, nullable=False, default=1)   # CTO #3
    status = Column(SQLEnum(ReservationStatus), nullable=False, default=ReservationStatus.PENDING)
    reserved_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    notified_at = Column(DateTime, nullable=True)                 # CTO #3
    reservation_expiry_at = Column(DateTime, nullable=True)      # CTO #3
    auto_cancel_reason = Column(String, nullable=True)           # CTO #3

    catalog = relationship("BookCatalogModel", back_populates="reservations")


# ─────────────────────────────────────────────────────────────
# 7. BorrowerPolicyModel (CTO #7 — borrower rules)
# ─────────────────────────────────────────────────────────────
class BorrowerPolicyModel(Base):
    """Configurable borrower policies per role and campus overrides (CTO #7)."""
    __tablename__ = "library_borrower_policies"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=True, index=True)        # Nullable for tenant default
    borrower_role = Column(String, nullable=False, index=True)   # STUDENT, TEACHER, STAFF
    max_books_allowed = Column(Integer, nullable=False, default=3)
    loan_duration_days = Column(Integer, nullable=False, default=14)
    daily_fine_rate = Column(Float, nullable=False, default=5.0)  # Rs/day overdue fine
    max_renewals_allowed = Column(Integer, nullable=False, default=1)
    grace_days = Column(Integer, nullable=False, default=0)


# ─────────────────────────────────────────────────────────────
# 8. LibraryAuditModel (CTO #13)
# ─────────────────────────────────────────────────────────────
class LibraryAuditModel(Base):
    """Immutable audit log for all library transactions."""
    __tablename__ = "library_audits"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    event_type = Column(String, nullable=False)        # BOOK_ISSUED, BOOK_RETURNED, FINE_PAID, CLEARANCE_CHECKED
    user_id = Column(String, nullable=False)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
