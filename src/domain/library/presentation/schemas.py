from typing import List, Optional, Dict, Any
from datetime import date, datetime
from pydantic import BaseModel
from src.shared.domain.enums import (
    BookCopyStatus, LoanStatus, FineStatus,
    FineTransactionType, ReservationStatus, BookCondition,
)


# ── Request Schemas ───────────────────────────────────────────

class BookCatalogCreateSchema(BaseModel):
    campus_id: str
    title: str
    author: str
    category: str
    isbn: Optional[str] = None
    publisher: Optional[str] = None
    edition: Optional[str] = None
    publication_year: Optional[int] = None
    subject: Optional[str] = None
    language: str = "English"
    rack_location: Optional[str] = None
    purchase_order: Optional[str] = None
    vendor: Optional[str] = None
    invoice_reference: Optional[str] = None
    donation_flag: bool = False

class BookCopyCreateSchema(BaseModel):
    accession_number: str
    barcode: str
    rfid_tag: Optional[str] = None
    condition: BookCondition = BookCondition.GOOD
    acquisition_date: Optional[date] = None
    acquisition_cost: Optional[float] = None
    supplier_id: Optional[str] = None
    funding_source: Optional[str] = None
    replacement_cost: Optional[float] = None

class BorrowerPolicyCreateSchema(BaseModel):
    borrower_role: str
    max_books_allowed: int = 3
    loan_duration_days: int = 14
    daily_fine_rate: float = 5.0
    max_renewals_allowed: int = 1
    grace_days: int = 0
    campus_id: Optional[str] = None

class IssueBookSchema(BaseModel):
    campus_id: str
    copy_id: str
    borrower_id: str
    borrower_role: str

class ReturnBookSchema(BaseModel):
    returned_by: str
    condition_after_return: BookCondition = BookCondition.GOOD
    damage_notes: Optional[str] = None

class PayFineSchema(BaseModel):
    amount: float
    performed_by: str
    remarks: Optional[str] = None

class WaiveFineSchema(BaseModel):
    amount: float
    performed_by: str
    remarks: str

class ReserveBookSchema(BaseModel):
    borrower_id: str
    borrower_role: str


# ── Response Schemas ──────────────────────────────────────────

class BookCatalogResponseSchema(BaseModel):
    id: str
    tenant_id: str
    campus_id: str
    isbn: Optional[str]
    title: str
    author: str
    publisher: Optional[str]
    edition: Optional[str]
    category: str
    subject: Optional[str]
    language: str
    rack_location: Optional[str]
    model_config = {"from_attributes": True}

class BookCopyResponseSchema(BaseModel):
    id: str
    book_id: str
    accession_number: str
    barcode: str
    rfid_tag: Optional[str]
    status: BookCopyStatus
    condition: BookCondition
    model_config = {"from_attributes": True}

class CirculationLoanResponseSchema(BaseModel):
    id: str
    copy_id: str
    borrower_id: str
    borrower_role: str
    issued_at: datetime
    due_date: date
    returned_at: Optional[datetime]
    renewals_count: int
    status: LoanStatus
    condition_before_issue: BookCondition
    model_config = {"from_attributes": True}

class LibraryFineResponseSchema(BaseModel):
    id: str
    loan_id: Optional[str]
    borrower_id: str
    borrower_role: str
    fine_amount: float
    paid_amount: float
    waived_amount: float
    status: FineStatus
    created_at: datetime
    model_config = {"from_attributes": True}

class BookReservationResponseSchema(BaseModel):
    id: str
    book_id: str
    borrower_id: str
    borrower_role: str
    queue_position: int
    status: ReservationStatus
    reserved_at: datetime
    model_config = {"from_attributes": True}
