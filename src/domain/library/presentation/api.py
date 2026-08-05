"""
Phase 3.3 — Milestone 8: Library Management Engine
REST API Router (/api/v1/library)

RBAC Protected:
  - Librarian, Admin, Principal, Teacher, Student, Parent, Super Admin
Tenant Resolution:
  - Exclusively resolved via TenantContext / JWT claims (never accepted from request payload)
"""

from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.unit_of_work import UnitOfWork

from src.domain.library.application.library_service import (
    BookService, IssueService, ReturnService, RenewalService,
    ReservationService, FineService, InventoryService,
    AnalyticsService, BarcodeQrService
)

router = APIRouter(prefix="/api/v1/library", tags=["Library Management Engine V1"])


def get_uow() -> UnitOfWork:
    return UnitOfWork()


def get_current_claims(claims: dict = Depends(require_auth)) -> dict:
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    if tenant_id:
        TenantContext.set_tenant_id(tenant_id)
    user_id = claims.get("sub") or claims.get("user_id") or UserContext.get_user_id()
    if user_id:
        UserContext.set_user_id(user_id)
    return claims


# ── SCHEMAS ───────────────────────────────────────────────────────────────────

class CreateBookRequest(BaseModel):
    title: str
    isbn: Optional[str] = None
    author_name: Optional[str] = None
    publisher_name: Optional[str] = None
    category_name: Optional[str] = None
    edition: Optional[str] = None
    publication_year: Optional[int] = None
    language: str = "English"
    subject: Optional[str] = None
    description: Optional[str] = None


class CreateCopyRequest(BaseModel):
    book_id: str
    accession_number: Optional[str] = None
    barcode: Optional[str] = None
    rfid_tag: Optional[str] = None
    acquisition_cost: float = 0.0
    replacement_cost: float = 0.0
    location_note: Optional[str] = None


class IssueBookRequest(BaseModel):
    copy_id: str
    member_id: str
    borrower_role: str = "STUDENT"
    issue_days: int = 14
    notes: Optional[str] = None


class ReturnBookRequest(BaseModel):
    issue_id: str
    condition_on_return: str = "GOOD"
    notes: Optional[str] = None


class RenewBookRequest(BaseModel):
    issue_id: str
    extra_days: int = 14


class ReserveBookRequest(BaseModel):
    book_id: str
    member_id: str
    borrower_role: str = "STUDENT"


class PayFineRequest(BaseModel):
    fine_id: str
    amount_paid: float
    payment_reference: Optional[str] = None


class StockVerificationRequest(BaseModel):
    scanned_barcodes: List[str]
    notes: Optional[str] = None


class BarcodeGenerateRequest(BaseModel):
    copy_id: str


class BarcodeScanRequest(BaseModel):
    barcode_payload: str


class QrGenerateRequest(BaseModel):
    book_id: str


class QrScanRequest(BaseModel):
    qr_payload: str


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

# 1. BOOKS

@router.post("/books", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_book(
    payload: CreateBookRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Librarian", "Principal"]))
):
    svc = BookService(uow)
    return svc.create_book(
        title=payload.title,
        isbn=payload.isbn,
        author_name=payload.author_name,
        publisher_name=payload.publisher_name,
        category_name=payload.category_name,
        edition=payload.edition,
        publication_year=payload.publication_year,
        language=payload.language,
        subject=payload.subject,
        description=payload.description
    )


@router.get("/books", response_model=dict)
def list_books(
    q: Optional[str] = None,
    category: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = BookService(uow)
    items, total = svc.search_books(q=q, category=category, skip=skip, limit=limit)
    return {"books": items, "total": total, "skip": skip, "limit": limit}


@router.get("/books/{id}", response_model=dict)
def get_book(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = BookService(uow)
    try:
        return svc.get_book(id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/books/{id}", response_model=dict)
def update_book(
    id: str,
    payload: dict,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Librarian"]))
):
    svc = BookService(uow)
    try:
        return svc.update_book(id, payload)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/books/{id}", response_model=dict)
def delete_book(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Librarian"]))
):
    svc = BookService(uow)
    try:
        return svc.delete_book(id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# 2. COPIES

@router.post("/copies", response_model=dict, status_code=status.HTTP_201_CREATED)
def add_copy(
    payload: CreateCopyRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Librarian"]))
):
    svc = BookService(uow)
    try:
        return svc.add_copy(
            book_id=payload.book_id,
            accession_number=payload.accession_number,
            barcode=payload.barcode,
            rfid_tag=payload.rfid_tag,
            acquisition_cost=payload.acquisition_cost,
            replacement_cost=payload.replacement_cost,
            location_note=payload.location_note
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/copies", response_model=List[dict])
def list_copies(
    book_id: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = BookService(uow)
    return svc.list_copies(book_id)


# 3. CIRCULATION (ISSUE, RETURN, RENEW)

@router.post("/issues", response_model=dict, status_code=status.HTTP_201_CREATED)
def issue_book(
    payload: IssueBookRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Librarian"]))
):
    svc = IssueService(uow)
    try:
        return svc.issue_book(
            copy_id=payload.copy_id,
            member_id=payload.member_id,
            borrower_role=payload.borrower_role,
            issue_days=payload.issue_days,
            notes=payload.notes
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        if "LOCK_CONTENTION" in str(e):
            raise HTTPException(status_code=409, detail="Concurrent copy issue in progress.")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/returns", response_model=dict)
def return_book(
    payload: ReturnBookRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Librarian"]))
):
    svc = ReturnService(uow)
    try:
        return svc.return_book(
            issue_id=payload.issue_id,
            condition_on_return=payload.condition_on_return,
            notes=payload.notes
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/renew", response_model=dict)
def renew_book(
    payload: RenewBookRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Librarian", "teacher", "student"]))
):
    svc = RenewalService(uow)
    renewed_by = claims.get("sub") or claims.get("user_id") or "user"
    try:
        return svc.renew_book(
            issue_id=payload.issue_id,
            renewed_by=renewed_by,
            extra_days=payload.extra_days
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 4. RESERVATIONS

@router.post("/reserve", response_model=dict, status_code=status.HTTP_201_CREATED)
def reserve_book(
    payload: ReserveBookRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ReservationService(uow)
    try:
        return svc.reserve_book(
            book_id=payload.book_id,
            member_id=payload.member_id,
            borrower_role=payload.borrower_role
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/reserve/{id}", response_model=dict)
def cancel_reservation(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ReservationService(uow)
    try:
        return svc.cancel_reservation(id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# 5. INVENTORY & STOCK VERIFICATION

@router.post("/stock-verification", response_model=dict, status_code=status.HTTP_201_CREATED)
def run_stock_verification(
    payload: StockVerificationRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Librarian"]))
):
    svc = InventoryService(uow)
    verified_by = claims.get("sub") or claims.get("user_id") or "admin"
    return svc.run_stock_verification(
        verified_by=verified_by,
        scanned_barcodes=payload.scanned_barcodes,
        notes=payload.notes
    )


@router.get("/inventory", response_model=dict)
def get_inventory_summary(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = InventoryService(uow)
    return svc.get_inventory_summary()


# 6. FINES

@router.post("/fine/pay", response_model=dict)
def pay_fine(
    payload: PayFineRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Librarian", "accountant"]))
):
    svc = FineService(uow)
    try:
        return svc.pay_fine(
            fine_id=payload.fine_id,
            amount_paid=payload.amount_paid,
            payment_reference=payload.payment_reference
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/fine/student/{id}", response_model=List[dict])
def get_student_fines(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = FineService(uow)
    return svc.get_student_fines(id)


# 7. ANALYTICS

@router.get("/analytics/dashboard", response_model=dict)
def get_analytics_dashboard(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Librarian", "Principal"]))
):
    svc = AnalyticsService(uow)
    return svc.get_dashboard_analytics()


@router.get("/analytics/books", response_model=dict)
def get_analytics_books(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Librarian", "Principal"]))
):
    svc = AnalyticsService(uow)
    return svc.get_books_analytics()


@router.get("/analytics/fines", response_model=dict)
def get_analytics_fines(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Librarian", "Principal"]))
):
    svc = AnalyticsService(uow)
    return svc.get_fines_analytics()


# 8. SEARCH

@router.get("/search", response_model=dict)
def search_library(
    q: Optional[str] = None,
    category: Optional[str] = None,
    skip: int = 0,
    limit: int = 50,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = BookService(uow)
    items, total = svc.search_books(q=q, category=category, skip=skip, limit=limit)
    return {"results": items, "total": total}


# 9. BARCODE & QR

@router.post("/barcode/generate", response_model=dict)
def generate_barcode(
    payload: BarcodeGenerateRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = BarcodeQrService(uow)
    return svc.generate_barcode(payload.copy_id)


@router.post("/barcode/scan", response_model=dict)
def scan_barcode(
    payload: BarcodeScanRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = BarcodeQrService(uow)
    try:
        return svc.scan_barcode(payload.barcode_payload)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/qr/generate", response_model=dict)
def generate_qr(
    payload: QrGenerateRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = BarcodeQrService(uow)
    return svc.generate_qr(payload.book_id)


@router.post("/qr/scan", response_model=dict)
def scan_qr(
    payload: QrScanRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = BarcodeQrService(uow)
    try:
        return svc.scan_qr(payload.qr_payload)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
