from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from src.domain.library.application.services import LibraryService
from src.domain.library.presentation.schemas import (
    BookCatalogCreateSchema, BookCatalogResponseSchema,
    BookCopyCreateSchema, BookCopyResponseSchema,
    BorrowerPolicyCreateSchema, IssueBookSchema, ReturnBookSchema,
    CirculationLoanResponseSchema, PayFineSchema, WaiveFineSchema,
    LibraryFineResponseSchema, ReserveBookSchema, BookReservationResponseSchema,
)
from src.shared.domain.enums import BookCopyStatus, LoanStatus, FineStatus
from src.shared.events.outbox import SessionLocal

router = APIRouter(prefix="/api/v1/library", tags=["Library Management Engine"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ════════════════════════════════════════════════════════════
# 1. Catalog & Copies (CTO #1, #6, #11)
# ════════════════════════════════════════════════════════════

@router.post("/books", response_model=BookCatalogResponseSchema, status_code=status.HTTP_201_CREATED)
def add_book_to_catalog(
    req: BookCatalogCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    return svc.add_book_to_catalog(
        tenant_id=tenant_id, campus_id=req.campus_id, title=req.title,
        author=req.author, category=req.category, isbn=req.isbn,
        publisher=req.publisher, edition=req.edition, publication_year=req.publication_year,
        subject=req.subject, language=req.language, rack_location=req.rack_location,
        purchase_order=req.purchase_order, vendor=req.vendor,
        invoice_reference=req.invoice_reference, donation_flag=req.donation_flag,
    )


@router.get("/books", response_model=List[BookCatalogResponseSchema])
def list_catalog(
    campus_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    category: Optional[str] = Query(default=None),
    subject: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    return svc.catalog_repo.list_catalog(tenant_id, campus_id, category, subject)


@router.get("/books/{book_id}", response_model=BookCatalogResponseSchema)
def get_book(
    book_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    book = svc.catalog_repo.get_book_by_id(book_id, tenant_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@router.post("/books/{book_id}/copies", response_model=BookCopyResponseSchema, status_code=status.HTTP_201_CREATED)
def add_book_copy(
    book_id: str,
    req: BookCopyCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    try:
        return svc.add_book_copy(
            tenant_id=tenant_id, book_id=book_id, accession_number=req.accession_number,
            barcode=req.barcode, rfid_tag=req.rfid_tag, condition=req.condition,
            acquisition_date=req.acquisition_date, acquisition_cost=req.acquisition_cost,
            supplier_id=req.supplier_id, funding_source=req.funding_source,
            replacement_cost=req.replacement_cost,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/copies/barcode/{barcode}", response_model=BookCopyResponseSchema)
def get_copy_by_barcode(
    barcode: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    copy = svc.catalog_repo.get_copy_by_barcode(barcode, tenant_id)
    if not copy:
        raise HTTPException(status_code=404, detail="Copy not found")
    return copy


# ════════════════════════════════════════════════════════════
# 2. Borrower Policies (CTO #7)
# ════════════════════════════════════════════════════════════

@router.post("/policies", status_code=status.HTTP_201_CREATED)
def configure_policy(
    req: BorrowerPolicyCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    p = svc.configure_borrower_policy(
        tenant_id=tenant_id, borrower_role=req.borrower_role,
        max_books_allowed=req.max_books_allowed, loan_duration_days=req.loan_duration_days,
        daily_fine_rate=req.daily_fine_rate, max_renewals_allowed=req.max_renewals_allowed,
        grace_days=req.grace_days, campus_id=req.campus_id,
    )
    return {"id": p.id, "borrower_role": p.borrower_role, "max_books": p.max_books_allowed}


# ════════════════════════════════════════════════════════════
# 3. Circulation Loans (CTO #4, #5)
# ════════════════════════════════════════════════════════════

@router.post("/loans/issue", response_model=CirculationLoanResponseSchema, status_code=status.HTTP_201_CREATED)
def issue_book_copy(
    req: IssueBookSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    try:
        return svc.issue_book_copy(tenant_id, req.campus_id, req.copy_id, req.borrower_id, req.borrower_role)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/loans/{loan_id}/renew", response_model=CirculationLoanResponseSchema)
def renew_loan(
    loan_id: str,
    borrower_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    try:
        return svc.renew_loan(loan_id, tenant_id, borrower_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/loans/{loan_id}/return", response_model=CirculationLoanResponseSchema)
def return_book_copy(
    loan_id: str,
    req: ReturnBookSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    try:
        loan, fine = svc.return_book_copy(
            loan_id, tenant_id, req.returned_by, req.condition_after_return, req.damage_notes
        )
        return loan
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ════════════════════════════════════════════════════════════
# 4. Fine Ledger & Payments (CTO #2)
# ════════════════════════════════════════════════════════════

@router.post("/fines/{fine_id}/pay", response_model=LibraryFineResponseSchema)
def pay_fine(
    fine_id: str,
    req: PayFineSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    try:
        return svc.pay_fine(fine_id, tenant_id, req.amount, req.performed_by, req.remarks)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/fines/{fine_id}/waive", response_model=LibraryFineResponseSchema)
def waive_fine(
    fine_id: str,
    req: WaiveFineSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    try:
        return svc.waive_fine(fine_id, tenant_id, req.amount, req.performed_by, req.remarks)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ════════════════════════════════════════════════════════════
# 5. Reservations (CTO #3)
# ════════════════════════════════════════════════════════════

@router.post("/books/{book_id}/reserve", response_model=BookReservationResponseSchema,
             status_code=status.HTTP_201_CREATED)
def reserve_book(
    book_id: str,
    req: ReserveBookSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    try:
        return svc.reserve_book(tenant_id, book_id, req.borrower_id, req.borrower_role)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ════════════════════════════════════════════════════════════
# 6. Clearance & Analytics (CTO #8, #9, #10)
# ════════════════════════════════════════════════════════════

@router.get("/clearance/{borrower_id}")
def check_library_clearance(
    borrower_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    return svc.check_clearance(borrower_id, tenant_id)


@router.get("/search")
def search_books(
    q: str = Query(...),
    campus_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    return svc.search_books(tenant_id, campus_id, q)


@router.get("/analytics")
def get_library_analytics(
    campus_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = LibraryService(db)
    return svc.get_analytics(tenant_id, campus_id)
