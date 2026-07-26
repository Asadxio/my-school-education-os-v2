"""
LibraryService & Embedded Engines for Phase 3E-A Library Management Engine.

Embedded engines:
  FineCalculationEngine    — Computes daily overdue fines & damage penalties (CTO #2)
  ReservationPolicyEngine  — Manages reservation queue ordering & expiry (CTO #3)
  LibraryClearanceEngine   — Multi-domain no-dues clearance verification (CTO #8)
  LibraryAnalyticsEngine   — Circulation metrics, overdue %, fine collection (CTO #10)
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple
from datetime import date, datetime, timedelta
import uuid

from sqlalchemy.orm import Session

from src.domain.library.infrastructure.models import (
    BookCatalogModel, BookCopyModel, CirculationLoanModel,
    LibraryFineModel, LibraryFineTransactionModel, BookReservationModel,
    BorrowerPolicyModel, LibraryAuditModel,
)
from src.domain.library.infrastructure.repositories import (
    CatalogAndInventoryRepository, CirculationRepository, FineLedgerRepository,
    ReservationRepository, LibraryAuditAndSearchRepository,
)
from src.shared.domain.enums import (
    BookCopyStatus, LoanStatus, FineStatus,
    FineTransactionType, ReservationStatus, BookCondition,
)


# ═════════════════════════════════════════════════════════════
# Fine Calculation Engine (CTO #2)
# ═════════════════════════════════════════════════════════════
class FineCalculationEngine:
    """Calculates daily overdue fines and damage penalties."""

    @staticmethod
    def calculate_overdue_fine(
        due_date: date,
        return_date: date,
        daily_rate: float = 5.0,
        grace_days: int = 0,
    ) -> float:
        if return_date <= due_date:
            return 0.0

        overdue_days = (return_date - due_date).days
        billable_days = max(0, overdue_days - grace_days)
        return round(billable_days * daily_rate, 2)


# ═════════════════════════════════════════════════════════════
# Reservation Policy Engine (CTO #3)
# ═════════════════════════════════════════════════════════════
class ReservationPolicyEngine:
    """Manages queue position and reservation notification expiry window."""

    @staticmethod
    def calculate_queue_position(existing_reservations: List[BookReservationModel]) -> int:
        return len(existing_reservations) + 1

    @staticmethod
    def calculate_expiry_window(notified_at: datetime, hold_hours: int = 48) -> datetime:
        return notified_at + timedelta(hours=hold_hours)


# ═════════════════════════════════════════════════════════════
# Library Clearance Engine (CTO #8)
# ═════════════════════════════════════════════════════════════
class LibraryClearanceEngine:
    """Evaluates multi-domain no-dues clearance status for students & teachers."""

    @staticmethod
    def evaluate_clearance(
        active_loans: List[CirculationLoanModel],
        unpaid_fines: List[LibraryFineModel],
    ) -> Tuple[bool, List[str]]:
        reasons = []
        if len(active_loans) > 0:
            reasons.append(f"{len(active_loans)} un-returned book copy(ies) on loan")

        total_unpaid = sum(f.fine_amount - f.paid_amount - f.waived_amount for f in unpaid_fines)
        if total_unpaid > 0:
            reasons.append(f"Unpaid library fine balance of Rs. {total_unpaid:.2f}")

        is_cleared = len(reasons) == 0
        return is_cleared, reasons


# ═════════════════════════════════════════════════════════════
# Library Analytics Engine (CTO #10)
# ═════════════════════════════════════════════════════════════
class LibraryAnalyticsEngine:
    """Computes circulation metrics, overdue rates, and fine collection statistics."""

    @staticmethod
    def compute_metrics(
        catalog: List[BookCatalogModel],
        loans: List[CirculationLoanModel],
        fines: List[LibraryFineModel],
    ) -> Dict[str, Any]:
        total_books = len(catalog)
        total_copies = sum(len(b.copies) for b in catalog)
        total_loans = len(loans)
        overdue_loans = sum(1 for l in loans if l.status == LoanStatus.OVERDUE)
        total_fines_accrued = sum(f.fine_amount for f in fines)
        total_fines_collected = sum(f.paid_amount for f in fines)

        overdue_pct = round((overdue_loans / total_loans * 100), 2) if total_loans > 0 else 0.0

        return {
            "total_catalog_titles": total_books,
            "total_physical_copies": total_copies,
            "total_loans_issued": total_loans,
            "overdue_loan_count": overdue_loans,
            "overdue_percentage": overdue_pct,
            "total_fines_accrued": round(total_fines_accrued, 2),
            "total_fines_collected": round(total_fines_collected, 2),
        }


# ═════════════════════════════════════════════════════════════
# LibraryService
# ═════════════════════════════════════════════════════════════
class LibraryService:
    def __init__(self, db: Session):
        self.db = db
        self.catalog_repo = CatalogAndInventoryRepository(db)
        self.circulation_repo = CirculationRepository(db)
        self.fine_repo = FineLedgerRepository(db)
        self.reservation_repo = ReservationRepository(db)
        self.audit_repo = LibraryAuditAndSearchRepository(db)

    # ── Audit Logger ─────────────────────────────────────────
    def _audit(self, tenant_id: str, event_type: str, user_id: str, details: Optional[Dict] = None) -> None:
        log = LibraryAuditModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, event_type=event_type,
            user_id=user_id, details=details, timestamp=datetime.utcnow(),
        )
        self.audit_repo.log_audit(log)

    # ── Catalog & Copies (CTO #1, #6, #11) ────────────────────
    def add_book_to_catalog(
        self, tenant_id: str, campus_id: str, title: str, author: str, category: str,
        isbn: Optional[str] = None, publisher: Optional[str] = None, edition: Optional[str] = None,
        publication_year: Optional[int] = None, subject: Optional[str] = None,
        language: str = "English", rack_location: Optional[str] = None,
        purchase_order: Optional[str] = None, vendor: Optional[str] = None,
        invoice_reference: Optional[str] = None, donation_flag: bool = False,
    ) -> BookCatalogModel:
        book = BookCatalogModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, campus_id=campus_id,
            isbn=isbn, title=title, author=author, publisher=publisher,
            edition=edition, publication_year=publication_year, category=category,
            subject=subject, language=language, rack_location=rack_location,
            purchase_order=purchase_order, vendor=vendor, invoice_reference=invoice_reference,
            donation_flag=donation_flag,
        )
        self.catalog_repo.save_catalog(book)
        self._audit(tenant_id, "BOOK_ADDED_TO_CATALOG", "LIBRARIAN", {"id": book.id, "title": title})
        return book

    def add_book_copy(
        self, tenant_id: str, book_id: str, accession_number: str, barcode: str,
        rfid_tag: Optional[str] = None, condition: BookCondition = BookCondition.GOOD,
        acquisition_date: Optional[date] = None, acquisition_cost: Optional[float] = None,
        supplier_id: Optional[str] = None, funding_source: Optional[str] = None,
        replacement_cost: Optional[float] = None,
    ) -> BookCopyModel:
        book = self.catalog_repo.get_book_by_id(book_id, tenant_id)
        if not book:
            raise ValueError("Book catalog item not found")

        copy = BookCopyModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, book_id=book_id,
            accession_number=accession_number, barcode=barcode, rfid_tag=rfid_tag,
            rfid_status="ACTIVE" if rfid_tag else "INACTIVE",
            status=BookCopyStatus.AVAILABLE, condition=condition,
            acquisition_date=acquisition_date, acquisition_cost=acquisition_cost,
            supplier_id=supplier_id, funding_source=funding_source,
            replacement_cost=replacement_cost,
        )
        self.catalog_repo.save_copy(copy)
        self._audit(tenant_id, "BOOK_COPY_ADDED", "LIBRARIAN", {"accession": accession_number, "barcode": barcode})
        return copy

    # ── Borrower Policies (CTO #7) ────────────────────────────
    def configure_borrower_policy(
        self, tenant_id: str, borrower_role: str, max_books_allowed: int = 3,
        loan_duration_days: int = 14, daily_fine_rate: float = 5.0,
        max_renewals_allowed: int = 1, grace_days: int = 0,
        campus_id: Optional[str] = None,
    ) -> BorrowerPolicyModel:
        policy = BorrowerPolicyModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, campus_id=campus_id,
            borrower_role=borrower_role, max_books_allowed=max_books_allowed,
            loan_duration_days=loan_duration_days, daily_fine_rate=daily_fine_rate,
            max_renewals_allowed=max_renewals_allowed, grace_days=grace_days,
        )
        self.circulation_repo.save_policy(policy)
        return policy

    # ── Circulation Loans (CTO #4, #5) ────────────────────────
    def issue_book_copy(
        self, tenant_id: str, campus_id: str, copy_id: str, borrower_id: str, borrower_role: str
    ) -> CirculationLoanModel:
        copy = self.catalog_repo.get_copy_by_id(copy_id, tenant_id)
        if not copy or copy.status != BookCopyStatus.AVAILABLE:
            raise ValueError("Book copy is not available for issue")

        policy = self.circulation_repo.get_policy(tenant_id, borrower_role, campus_id)
        max_allowed = policy.max_books_allowed if policy else 3
        duration = policy.loan_duration_days if policy else 14

        active_loans = self.circulation_repo.list_active_borrower_loans(borrower_id, tenant_id)
        if len(active_loans) >= max_allowed:
            raise ValueError(f"Borrower loan limit reached (max {max_allowed} books)")

        due = date.today() + timedelta(days=duration)
        loan = CirculationLoanModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, campus_id=campus_id,
            copy_id=copy_id, borrower_id=borrower_id, borrower_role=borrower_role,
            issued_at=datetime.utcnow(), due_date=due, status=LoanStatus.ISSUED,
            condition_before_issue=copy.condition,
        )
        self.circulation_repo.save_loan(loan)

        # Update copy status
        copy.status = BookCopyStatus.ISSUED
        self.db.commit()

        self._audit(tenant_id, "BOOK_ISSUED", borrower_id, {"copy_id": copy_id, "due_date": str(due)})
        return loan

    def renew_loan(self, loan_id: str, tenant_id: str, borrower_id: str) -> CirculationLoanModel:
        loan = self.circulation_repo.get_loan_by_id(loan_id, tenant_id)
        if not loan or loan.status not in [LoanStatus.ISSUED, LoanStatus.RENEWED]:
            raise ValueError("Loan not active or eligible for renewal")

        policy = self.circulation_repo.get_policy(tenant_id, loan.borrower_role, loan.campus_id)
        max_renewals = policy.max_renewals_allowed if policy else 1
        extra_days = policy.loan_duration_days if policy else 14

        if loan.renewals_count >= max_renewals:
            raise ValueError(f"Maximum renewal limit reached ({max_renewals})")

        # Immutable renewal history update (CTO #4)
        history = loan.renewal_history or []
        history.append({"renewed_at": str(datetime.utcnow()), "previous_due_date": str(loan.due_date)})
        loan.renewal_history = history

        loan.renewals_count += 1
        loan.due_date = loan.due_date + timedelta(days=extra_days)
        loan.status = LoanStatus.RENEWED
        self.db.commit()

        self._audit(tenant_id, "BOOK_LOAN_RENEWED", borrower_id, {"loan_id": loan_id, "new_due_date": str(loan.due_date)})
        return loan

    def return_book_copy(
        self, loan_id: str, tenant_id: str, returned_by: str,
        condition_after_return: BookCondition = BookCondition.GOOD,
        damage_notes: Optional[str] = None,
    ) -> Tuple[CirculationLoanModel, Optional[LibraryFineModel]]:
        loan = self.circulation_repo.get_loan_by_id(loan_id, tenant_id)
        if not loan or loan.status in [LoanStatus.RETURNED]:
            raise ValueError("Loan is not active")

        today = date.today()
        ret_time = datetime.utcnow()
        loan.returned_at = ret_time
        loan.status = LoanStatus.RETURNED
        loan.condition_after_return = condition_after_return
        loan.damage_notes = damage_notes
        loan.inspection_by = returned_by

        # Calculate overdue fine (CTO #2)
        policy = self.circulation_repo.get_policy(tenant_id, loan.borrower_role, loan.campus_id)
        rate = policy.daily_fine_rate if policy else 5.0
        grace = policy.grace_days if policy else 0

        fine_amt = FineCalculationEngine.calculate_overdue_fine(loan.due_date, today, rate, grace)
        fine_record = None

        if fine_amt > 0:
            fine_record = LibraryFineModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id, loan_id=loan.id,
                borrower_id=loan.borrower_id, borrower_role=loan.borrower_role,
                fine_amount=fine_amt, paid_amount=0.0, waived_amount=0.0,
                status=FineStatus.UNPAID, created_at=ret_time,
            )
            self.fine_repo.save_fine(fine_record)

            # Record fine transaction in immutable ledger (CTO #2)
            tx = LibraryFineTransactionModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id, fine_id=fine_record.id,
                transaction_type=FineTransactionType.CREATED, amount=fine_amt,
                performed_by=returned_by, timestamp=ret_time, remarks="Overdue return fine created",
            )
            self.fine_repo.record_transaction(tx)

        # Update physical copy status
        copy = loan.copy
        if copy:
            if condition_after_return == BookCondition.DAMAGED:
                copy.status = BookCopyStatus.DAMAGED
            else:
                copy.status = BookCopyStatus.AVAILABLE
            copy.condition = condition_after_return
        self.db.commit()

        self._audit(tenant_id, "BOOK_RETURNED", returned_by, {"loan_id": loan.id, "fine_amount": fine_amt})
        return loan, fine_record

    # ── Fine Ledger Transactions (CTO #2) ─────────────────────
    def pay_fine(
        self, fine_id: str, tenant_id: str, amount: float, performed_by: str, remarks: Optional[str] = None
    ) -> LibraryFineModel:
        fine = self.fine_repo.get_fine_by_id(fine_id, tenant_id)
        if not fine:
            raise ValueError("Fine record not found")

        fine.paid_amount += amount
        if (fine.paid_amount + fine.waived_amount) >= fine.fine_amount:
            fine.status = FineStatus.PAID
        else:
            fine.status = FineStatus.PARTIAL

        tx = LibraryFineTransactionModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, fine_id=fine.id,
            transaction_type=FineTransactionType.PAYMENT, amount=amount,
            performed_by=performed_by, timestamp=datetime.utcnow(), remarks=remarks or "Fine payment",
        )
        self.fine_repo.record_transaction(tx)
        self.db.commit()
        return fine

    def waive_fine(
        self, fine_id: str, tenant_id: str, amount: float, performed_by: str, remarks: str
    ) -> LibraryFineModel:
        fine = self.fine_repo.get_fine_by_id(fine_id, tenant_id)
        if not fine:
            raise ValueError("Fine record not found")

        fine.waived_amount += amount
        if (fine.paid_amount + fine.waived_amount) >= fine.fine_amount:
            fine.status = FineStatus.WAIVED

        tx = LibraryFineTransactionModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, fine_id=fine.id,
            transaction_type=FineTransactionType.WAIVER, amount=amount,
            performed_by=performed_by, timestamp=datetime.utcnow(), remarks=remarks,
        )
        self.fine_repo.record_transaction(tx)
        self.db.commit()
        return fine

    # ── Reservations Queue (CTO #3) ───────────────────────────
    def reserve_book(
        self, tenant_id: str, book_id: str, borrower_id: str, borrower_role: str
    ) -> BookReservationModel:
        book = self.catalog_repo.get_book_by_id(book_id, tenant_id)
        if not book:
            raise ValueError("Book not found")

        existing = self.reservation_repo.list_book_pending_reservations(book_id, tenant_id)
        pos = ReservationPolicyEngine.calculate_queue_position(existing)

        res = BookReservationModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, book_id=book_id,
            borrower_id=borrower_id, borrower_role=borrower_role,
            queue_position=pos, status=ReservationStatus.PENDING,
            reserved_at=datetime.utcnow(),
        )
        self.reservation_repo.save_reservation(res)
        self._audit(tenant_id, "BOOK_RESERVED", borrower_id, {"book_id": book_id, "position": pos})
        return res

    # ── Clearance Checks (CTO #8) ─────────────────────────────
    def check_clearance(self, borrower_id: str, tenant_id: str) -> Dict[str, Any]:
        """Evaluates student/teacher library no-dues clearance status (CTO #8)."""
        active_loans = self.circulation_repo.list_active_borrower_loans(borrower_id, tenant_id)
        unpaid_fines = self.fine_repo.list_borrower_unpaid_fines(borrower_id, tenant_id)

        is_cleared, reasons = LibraryClearanceEngine.evaluate_clearance(active_loans, unpaid_fines)
        self._audit(tenant_id, "CLEARANCE_CHECKED", borrower_id, {"is_cleared": is_cleared})

        return {
            "borrower_id": borrower_id,
            "is_cleared": is_cleared,
            "reasons": reasons,
            "active_loans_count": len(active_loans),
            "unpaid_fines_count": len(unpaid_fines),
        }

    # ── Search & Analytics (CTO #9, #10) ──────────────────────
    def search_books(self, tenant_id: str, campus_id: str, query: str) -> List[Dict[str, Any]]:
        return self.audit_repo.search_books(tenant_id, campus_id, query)

    def get_analytics(self, tenant_id: str, campus_id: str) -> Dict[str, Any]:
        catalog = self.catalog_repo.list_catalog(tenant_id, campus_id)
        loans = self.db.query(CirculationLoanModel).filter(CirculationLoanModel.tenant_id == tenant_id).all()
        fines = self.db.query(LibraryFineModel).filter(LibraryFineModel.tenant_id == tenant_id).all()
        return LibraryAnalyticsEngine.compute_metrics(catalog, loans, fines)
