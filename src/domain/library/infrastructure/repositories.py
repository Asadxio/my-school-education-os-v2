from typing import List, Optional
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from src.domain.library.infrastructure.models import (
    BookCatalogModel, BookCopyModel, CirculationLoanModel,
    LibraryFineModel, LibraryFineTransactionModel, BookReservationModel,
    BorrowerPolicyModel, LibraryAuditModel,
)
from src.shared.domain.enums import (
    BookCopyStatus, LoanStatus, FineStatus,
    FineTransactionType, ReservationStatus,
)


class CatalogAndInventoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_catalog(self, book: BookCatalogModel) -> BookCatalogModel:
        self.db.add(book)
        self.db.commit()
        return book

    def save_copy(self, copy: BookCopyModel) -> BookCopyModel:
        self.db.add(copy)
        self.db.commit()
        return copy

    def get_book_by_id(self, book_id: str, tenant_id: str) -> Optional[BookCatalogModel]:
        return (
            self.db.query(BookCatalogModel)
            .filter(BookCatalogModel.id == book_id,
                    BookCatalogModel.tenant_id == tenant_id,
                    BookCatalogModel.deleted_at.is_(None))
            .first()
        )

    def get_copy_by_id(self, copy_id: str, tenant_id: str) -> Optional[BookCopyModel]:
        return (
            self.db.query(BookCopyModel)
            .filter(BookCopyModel.id == copy_id,
                    BookCopyModel.tenant_id == tenant_id,
                    BookCopyModel.deleted_at.is_(None))
            .first()
        )

    def get_copy_by_accession(self, accession_number: str, tenant_id: str) -> Optional[BookCopyModel]:
        return (
            self.db.query(BookCopyModel)
            .filter(BookCopyModel.accession_number == accession_number,
                    BookCopyModel.tenant_id == tenant_id,
                    BookCopyModel.deleted_at.is_(None))
            .first()
        )

    def get_copy_by_barcode(self, barcode: str, tenant_id: str) -> Optional[BookCopyModel]:
        return (
            self.db.query(BookCopyModel)
            .filter(BookCopyModel.barcode == barcode,
                    BookCopyModel.tenant_id == tenant_id,
                    BookCopyModel.deleted_at.is_(None))
            .first()
        )

    def list_catalog(
        self, tenant_id: str, campus_id: str,
        category: Optional[str] = None,
        subject: Optional[str] = None,
    ) -> List[BookCatalogModel]:
        q = self.db.query(BookCatalogModel).filter(
            BookCatalogModel.tenant_id == tenant_id,
            BookCatalogModel.campus_id == campus_id,
            BookCatalogModel.deleted_at.is_(None),
        )
        if category:
            q = q.filter(BookCatalogModel.category == category)
        if subject:
            q = q.filter(BookCatalogModel.subject == subject)
        return q.order_by(BookCatalogModel.title.asc()).all()


class CirculationRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_loan(self, loan: CirculationLoanModel) -> CirculationLoanModel:
        self.db.add(loan)
        self.db.commit()
        return loan

    def get_loan_by_id(self, loan_id: str, tenant_id: str) -> Optional[CirculationLoanModel]:
        return (
            self.db.query(CirculationLoanModel)
            .filter(CirculationLoanModel.id == loan_id,
                    CirculationLoanModel.tenant_id == tenant_id,
                    CirculationLoanModel.deleted_at.is_(None))
            .first()
        )

    def list_active_borrower_loans(self, borrower_id: str, tenant_id: str) -> List[CirculationLoanModel]:
        return (
            self.db.query(CirculationLoanModel)
            .filter(CirculationLoanModel.borrower_id == borrower_id,
                    CirculationLoanModel.tenant_id == tenant_id,
                    CirculationLoanModel.status.in_([LoanStatus.ISSUED, LoanStatus.RENEWED, LoanStatus.OVERDUE]),
                    CirculationLoanModel.deleted_at.is_(None))
            .all()
        )

    def get_policy(self, tenant_id: str, borrower_role: str, campus_id: Optional[str] = None) -> Optional[BorrowerPolicyModel]:
        q = self.db.query(BorrowerPolicyModel).filter(
            BorrowerPolicyModel.tenant_id == tenant_id,
            BorrowerPolicyModel.borrower_role == borrower_role,
            BorrowerPolicyModel.deleted_at.is_(None),
        )
        if campus_id:
            policy = q.filter(BorrowerPolicyModel.campus_id == campus_id).first()
            if policy:
                return policy
        return q.filter(BorrowerPolicyModel.campus_id.is_(None)).first()

    def save_policy(self, policy: BorrowerPolicyModel) -> BorrowerPolicyModel:
        self.db.add(policy)
        self.db.commit()
        return policy


class FineLedgerRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_fine(self, fine: LibraryFineModel) -> LibraryFineModel:
        self.db.add(fine)
        self.db.commit()
        return fine

    def record_transaction(self, tx: LibraryFineTransactionModel) -> LibraryFineTransactionModel:
        self.db.add(tx)
        self.db.commit()
        return tx

    def get_fine_by_id(self, fine_id: str, tenant_id: str) -> Optional[LibraryFineModel]:
        return (
            self.db.query(LibraryFineModel)
            .filter(LibraryFineModel.id == fine_id,
                    LibraryFineModel.tenant_id == tenant_id,
                    LibraryFineModel.deleted_at.is_(None))
            .first()
        )

    def list_borrower_unpaid_fines(self, borrower_id: str, tenant_id: str) -> List[LibraryFineModel]:
        return (
            self.db.query(LibraryFineModel)
            .filter(LibraryFineModel.borrower_id == borrower_id,
                    LibraryFineModel.tenant_id == tenant_id,
                    LibraryFineModel.status.in_([FineStatus.UNPAID, FineStatus.PARTIAL]),
                    LibraryFineModel.deleted_at.is_(None))
            .all()
        )


class ReservationRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_reservation(self, res: BookReservationModel) -> BookReservationModel:
        self.db.add(res)
        self.db.commit()
        return res

    def get_reservation_by_id(self, res_id: str, tenant_id: str) -> Optional[BookReservationModel]:
        return (
            self.db.query(BookReservationModel)
            .filter(BookReservationModel.id == res_id,
                    BookReservationModel.tenant_id == tenant_id,
                    BookReservationModel.deleted_at.is_(None))
            .first()
        )

    def list_book_pending_reservations(self, book_id: str, tenant_id: str) -> List[BookReservationModel]:
        return (
            self.db.query(BookReservationModel)
            .filter(BookReservationModel.book_id == book_id,
                    BookReservationModel.tenant_id == tenant_id,
                    BookReservationModel.status == ReservationStatus.PENDING,
                    BookReservationModel.deleted_at.is_(None))
            .order_by(BookReservationModel.queue_position.asc())
            .all()
        )


class LibraryAuditAndSearchRepository:
    def __init__(self, db: Session):
        self.db = db

    def log_audit(self, audit: LibraryAuditModel) -> LibraryAuditModel:
        self.db.add(audit)
        self.db.commit()
        return audit

    def search_books(self, tenant_id: str, campus_id: str, query: str) -> List[dict]:
        pattern = f"%{query}%"
        books = self.db.query(BookCatalogModel).filter(
            BookCatalogModel.tenant_id == tenant_id,
            BookCatalogModel.campus_id == campus_id,
            BookCatalogModel.deleted_at.is_(None),
            or_(
                BookCatalogModel.title.ilike(pattern),
                BookCatalogModel.author.ilike(pattern),
                BookCatalogModel.isbn.ilike(pattern),
                BookCatalogModel.category.ilike(pattern),
                BookCatalogModel.publisher.ilike(pattern),
            )
        ).limit(20).all()

        results = []
        for b in books:
            avail_count = sum(1 for c in b.copies if c.status == BookCopyStatus.AVAILABLE)
            results.append({
                "book_id": b.id, "title": b.title, "author": b.author,
                "isbn": b.isbn, "category": b.category, "rack_location": b.rack_location,
                "total_copies": len(b.copies), "available_copies": avail_count,
            })
        return results
