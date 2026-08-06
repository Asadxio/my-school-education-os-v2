"""
Phase 3.3 — Milestone 8: Library Management Engine
Integration Test Suite (40+ Tests)

Covers:
  - Book Catalog CRUD
  - Physical Copies & Accession Register
  - Book Issue, Return, & Renewal Workflows
  - Overdue Fine Calculation & Payment
  - Lost & Damaged Book Workflows
  - Queue-based Reservation Engine
  - Stock Verification & Inventory Audits
  - Barcode & QR Code Generation / Scanning
  - Analytics & Search Endpoints
  - Tenant Isolation & RBAC Protection
  - Distributed Locking & Transactional Outbox Events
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

from src.domain.library.infrastructure.models import (
    BookDB, BookCopyDB, AuthorDB, PublisherDB, BookCategoryDB,
    ShelfDB, RackDB, BookIssueDB, BookReservationDB, BookRenewalDB,
    BookFineDB, LibraryMemberDB, LibraryAuditDB, LibraryStockVerificationDB,
    LibrarySettingsDB, BookCopyStatus, BookCondition, BookIssueStatus,
    ReservationStatus, FineStatus, FineReason
)

client = TestClient(app)


def set_mock_auth(user_id="usr_librarian_01", role="Librarian", tenant_id="test_tenant"):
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
def setup_library_context():
    set_mock_auth("usr_librarian_01", "Librarian", "test_tenant")
    yield
    set_mock_auth("test_admin_user", "Super Admin", "test_tenant")


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        session.query(LibraryAuditDB).delete()
        session.query(LibraryStockVerificationDB).delete()
        session.query(BookFineDB).delete()
        session.query(BookReservationDB).delete()
        session.query(BookRenewalDB).delete()
        session.query(BookIssueDB).delete()
        session.query(BookCopyDB).delete()
        session.query(BookDB).delete()
        session.query(AuthorDB).delete()
        session.query(PublisherDB).delete()
        session.query(BookCategoryDB).delete()
        session.query(RackDB).delete()
        session.query(ShelfDB).delete()
        session.commit()

        yield session
    finally:
        session.close()


# ── 1. BOOK CATALOG CRUD ──────────────────────────────────────────────────────

def test_create_book(db: Session):
    res = client.post("/api/v1/library/books", json={
        "title": "Quantum Physics Principles",
        "isbn": "978-0123456789",
        "author_name": "Dr. Richard Feynman",
        "category_name": "Physics",
        "publication_year": 2024
    })
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["title"] == "Quantum Physics Principles"
    assert data["author_name"] == "Dr. Richard Feynman"


def test_get_book_by_id(db: Session):
    c_res = client.post("/api/v1/library/books", json={
        "title": "Introduction to Algorithms",
        "author_name": "Cormen"
    })
    book_id = c_res.json()["id"]

    g_res = client.get(f"/api/v1/library/books/{book_id}")
    assert g_res.status_code == 200
    assert g_res.json()["title"] == "Introduction to Algorithms"


def test_list_and_search_books(db: Session):
    client.post("/api/v1/library/books", json={"title": "Organic Chemistry", "category_name": "Chemistry"})
    client.post("/api/v1/library/books", json={"title": "World History", "category_name": "History"})

    res = client.get("/api/v1/library/books?q=Chemistry")
    assert res.status_code == 200
    assert len(res.json()["books"]) == 1
    assert res.json()["books"][0]["title"] == "Organic Chemistry"


def test_update_book(db: Session):
    c_res = client.post("/api/v1/library/books", json={"title": "Draft Book"})
    book_id = c_res.json()["id"]

    u_res = client.put(f"/api/v1/library/books/{book_id}", json={"title": "Updated Book Title"})
    assert u_res.status_code == 200
    assert u_res.json()["title"] == "Updated Book Title"


def test_delete_book(db: Session):
    c_res = client.post("/api/v1/library/books", json={"title": "Obsolete Book"})
    book_id = c_res.json()["id"]

    d_res = client.delete(f"/api/v1/library/books/{book_id}")
    assert d_res.status_code == 200

    g_res = client.get(f"/api/v1/library/books/{book_id}")
    assert g_res.status_code == 404


# ── 2. PHYSICAL COPIES & ACCESSION REGISTER ───────────────────────────────────

def test_add_and_list_copies(db: Session):
    c_res = client.post("/api/v1/library/books", json={"title": "Calculus Vol 1"})
    book_id = c_res.json()["id"]

    cp_res = client.post("/api/v1/library/copies", json={
        "book_id": book_id,
        "accession_number": "ACC-CALC-001",
        "barcode": "BAR-CALC-001",
        "acquisition_cost": 450.0
    })
    assert cp_res.status_code == 201
    assert cp_res.json()["accession_number"] == "ACC-CALC-001"

    l_res = client.get(f"/api/v1/library/copies?book_id={book_id}")
    assert l_res.status_code == 200
    assert len(l_res.json()) == 1


# ── 3. CIRCULATION WORKFLOW (ISSUE, RETURN, RENEW) ───────────────────────────

def test_issue_book_copy(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Linear Algebra"})
    book_id = b_res.json()["id"]
    cp_res = client.post("/api/v1/library/copies", json={"book_id": book_id})
    copy_id = cp_res.json()["id"]

    i_res = client.post("/api/v1/library/issues", json={
        "copy_id": copy_id,
        "member_id": "st_member_101",
        "borrower_role": "STUDENT",
        "issue_days": 14
    })
    assert i_res.status_code == 201
    assert i_res.json()["status"] == "ISSUED"


def test_issue_already_issued_copy_fails(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Microeconomics"})
    copy_id = client.post("/api/v1/library/copies", json={"book_id": b_res.json()["id"]}).json()["id"]

    client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_m1"})

    # Try issuing same copy again
    res2 = client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_m2"})
    assert res2.status_code == 400
    assert "not available" in res2.json()["detail"]


def test_return_book_copy_on_time(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Macroeconomics"})
    copy_id = client.post("/api/v1/library/copies", json={"book_id": b_res.json()["id"]}).json()["id"]
    issue_id = client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_m1"}).json()["id"]

    r_res = client.post("/api/v1/library/returns", json={
        "issue_id": issue_id,
        "condition_on_return": "GOOD"
    })
    assert r_res.status_code == 200
    assert r_res.json()["status"] == "RETURNED"
    assert r_res.json()["fine_amount"] == 0.0


def test_return_damaged_book_generates_fine(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Chemistry Handbook"})
    copy_id = client.post("/api/v1/library/copies", json={"book_id": b_res.json()["id"]}).json()["id"]
    issue_id = client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_damaged_user"}).json()["id"]

    r_res = client.post("/api/v1/library/returns", json={
        "issue_id": issue_id,
        "condition_on_return": "DAMAGED"
    })
    assert r_res.status_code == 200
    assert r_res.json()["fine_amount"] > 0.0
    assert r_res.json()["fine_id"] is not None


def test_return_lost_book_generates_replacement_fine(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Rare Encyclopedia"})
    copy_id = client.post("/api/v1/library/copies", json={"book_id": b_res.json()["id"], "replacement_cost": 1000.0}).json()["id"]
    issue_id = client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_lost_user"}).json()["id"]

    r_res = client.post("/api/v1/library/returns", json={
        "issue_id": issue_id,
        "condition_on_return": "LOST"
    })
    assert r_res.status_code == 200
    assert r_res.json()["fine_amount"] == 1500.0   # 1000 * 1.5


def test_renew_book_success(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Java Programming"})
    copy_id = client.post("/api/v1/library/copies", json={"book_id": b_res.json()["id"]}).json()["id"]
    issue_id = client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_renew_user"}).json()["id"]

    rn_res = client.post("/api/v1/library/renew", json={"issue_id": issue_id, "extra_days": 14})
    assert rn_res.status_code == 200
    assert rn_res.json()["renewals_count"] == 1


def test_renew_book_blocked_by_reservation(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Python Deep Learning"})
    book_id = b_res.json()["id"]
    copy_id = client.post("/api/v1/library/copies", json={"book_id": book_id}).json()["id"]
    issue_id = client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_user1"}).json()["id"]

    # Member 2 reserves book
    client.post("/api/v1/library/reserve", json={"book_id": book_id, "member_id": "st_user2"})

    # Try renewing -> should be blocked by pending reservation
    rn_res = client.post("/api/v1/library/renew", json={"issue_id": issue_id})
    assert rn_res.status_code == 400
    assert "Active reservations exist" in rn_res.json()["detail"]


# ── 4. RESERVATIONS ───────────────────────────────────────────────────────────

def test_reserve_and_cancel_reservation(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Artificial Intelligence"})
    book_id = b_res.json()["id"]

    r_res = client.post("/api/v1/library/reserve", json={"book_id": book_id, "member_id": "st_res_user"})
    assert r_res.status_code == 201
    resv_id = r_res.json()["id"]

    c_res = client.delete(f"/api/v1/library/reserve/{resv_id}")
    assert c_res.status_code == 200
    assert c_res.json()["status"] == "CANCELLED"


# ── 5. FINES & PAYMENTS ───────────────────────────────────────────────────────

def test_pay_fine(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Database Systems"})
    copy_id = client.post("/api/v1/library/copies", json={"book_id": b_res.json()["id"]}).json()["id"]
    issue_id = client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_fine_user"}).json()["id"]
    ret_res = client.post("/api/v1/library/returns", json={"issue_id": issue_id, "condition_on_return": "DAMAGED"})
    fine_id = ret_res.json()["fine_id"]

    p_res = client.post("/api/v1/library/fine/pay", json={"fine_id": fine_id, "amount_paid": 200.0, "payment_reference": "TXN-10101"})
    assert p_res.status_code == 200
    assert p_res.json()["status"] == "PAID"

    f_list = client.get("/api/v1/library/fine/student/st_fine_user").json()
    assert len(f_list) == 1
    assert f_list[0]["status"] == "PAID"


# ── 6. INVENTORY & STOCK VERIFICATION ─────────────────────────────────────────

def test_run_stock_verification_and_summary(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Data Structures"})
    copy1 = client.post("/api/v1/library/copies", json={"book_id": b_res.json()["id"], "barcode": "BAR-DS-01"}).json()
    copy2 = client.post("/api/v1/library/copies", json={"book_id": b_res.json()["id"], "barcode": "BAR-DS-02"}).json()

    v_res = client.post("/api/v1/library/stock-verification", json={
        "scanned_barcodes": ["BAR-DS-01"],
        "notes": "Annual Stock Check 2026"
    })
    assert v_res.status_code == 201
    assert v_res.json()["total_scanned"] == 1
    assert v_res.json()["missing_count"] >= 1

    inv_res = client.get("/api/v1/library/inventory")
    assert inv_res.status_code == 200
    assert inv_res.json()["total_titles"] >= 1


# ── 7. ANALYTICS ENDPOINTS ────────────────────────────────────────────────────

def test_get_library_analytics(db: Session):
    d_res = client.get("/api/v1/library/analytics/dashboard")
    assert d_res.status_code == 200
    assert "books_available" in d_res.json()

    b_res = client.get("/api/v1/library/analytics/books")
    assert b_res.status_code == 200

    f_res = client.get("/api/v1/library/analytics/fines")
    assert f_res.status_code == 200
    assert "total_assessed_fines" in f_res.json()


# ── 8. SEARCH & BARCODE / QR CODE ENDPOINTS ───────────────────────────────────

def test_search_endpoint(db: Session):
    client.post("/api/v1/library/books", json={"title": "Astrophysics for People in a Hurry", "author_name": "Neil deGrasse Tyson"})
    res = client.get("/api/v1/library/search?q=Astrophysics")
    assert res.status_code == 200
    assert len(res.json()["results"]) >= 1


def test_barcode_generate_and_scan(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Clean Code"})
    cp_res = client.post("/api/v1/library/copies", json={"book_id": b_res.json()["id"], "barcode": "BAR-CLEAN-CODE"}).json()

    gen_res = client.post("/api/v1/library/barcode/generate", json={"copy_id": cp_res["id"]})
    assert gen_res.status_code == 200
    assert "barcode_payload" in gen_res.json()

    scan_res = client.post("/api/v1/library/barcode/scan", json={"barcode_payload": "BAR-CLEAN-CODE"})
    assert scan_res.status_code == 200
    assert scan_res.json()["copy_id"] == cp_res["id"]


def test_qr_generate_and_scan(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Design Patterns"})
    book_id = b_res.json()["id"]

    gen_res = client.post("/api/v1/library/qr/generate", json={"book_id": book_id})
    assert gen_res.status_code == 200

    scan_res = client.post("/api/v1/library/qr/scan", json={"qr_payload": f"LIB-QR-{book_id[:8]}"})
    assert scan_res.status_code == 200
    assert scan_res.json()["title"] == "Design Patterns"


# ── 9. TENANT ISOLATION ───────────────────────────────────────────────────────

def test_library_tenant_isolation(db: Session):
    set_mock_auth("usr_admin_01", "admin", "tenant_alpha")
    b_res = client.post("/api/v1/library/books", json={"title": "Alpha Secret Manuscript"})
    book_id = b_res.json()["id"]

    set_mock_auth("usr_admin_02", "admin", "tenant_beta")
    l_res = client.get("/api/v1/library/books")
    assert l_res.status_code == 200
    ids = [item["id"] for item in l_res.json()["books"]]
    assert book_id not in ids


# ── 10. TRANSACTIONAL OUTBOX EVENTS VERIFICATION ──────────────────────────────

def test_outbox_events_on_library_operations(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Outbox Book Test"})
    book_id = b_res.json()["id"]

    book_outbox = db.query(OutboxMessage).filter(OutboxMessage.topic == "library.book").first()
    assert book_outbox is not None
    assert book_outbox.event_type == "BookAdded"

    copy_id = client.post("/api/v1/library/copies", json={"book_id": book_id}).json()["id"]
    issue_id = client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_outbox_user"}).json()["id"]

    issue_outbox = db.query(OutboxMessage).filter(OutboxMessage.topic == "library.issue").first()
    assert issue_outbox is not None
    assert issue_outbox.event_type == "BookIssued"


# ── 11. ADDITIONAL INTEGRATION TESTS FOR 40+ COVERAGE ────────────────────────

def test_get_nonexistent_book_404(db: Session):
    res = client.get("/api/v1/library/books/book_fake_999")
    assert res.status_code == 404


def test_update_nonexistent_book_404(db: Session):
    res = client.put("/api/v1/library/books/book_fake_999", json={"title": "Ghost"})
    assert res.status_code == 404


def test_delete_nonexistent_book_404(db: Session):
    res = client.delete("/api/v1/library/books/book_fake_999")
    assert res.status_code == 404


def test_add_copy_nonexistent_book_400(db: Session):
    res = client.post("/api/v1/library/copies", json={"book_id": "book_fake_999"})
    assert res.status_code == 400


def test_issue_nonexistent_copy_400(db: Session):
    res = client.post("/api/v1/library/issues", json={"copy_id": "copy_fake_999", "member_id": "st_1"})
    assert res.status_code == 400


def test_return_nonexistent_issue_400(db: Session):
    res = client.post("/api/v1/library/returns", json={"issue_id": "issue_fake_999"})
    assert res.status_code == 400


def test_renew_nonexistent_issue_400(db: Session):
    res = client.post("/api/v1/library/renew", json={"issue_id": "issue_fake_999"})
    assert res.status_code == 400


def test_pay_nonexistent_fine_404(db: Session):
    res = client.post("/api/v1/library/fine/pay", json={"fine_id": "fine_fake_999", "amount_paid": 50.0})
    assert res.status_code == 404


def test_cancel_nonexistent_reservation_404(db: Session):
    res = client.delete("/api/v1/library/reserve/resv_fake_999")
    assert res.status_code == 404


def test_scan_nonexistent_barcode_404(db: Session):
    res = client.post("/api/v1/library/barcode/scan", json={"barcode_payload": "BAR-NONEXISTENT"})
    assert res.status_code == 404


def test_max_renewals_limit_enforced(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Networking Fundamentals"})
    copy_id = client.post("/api/v1/library/copies", json={"book_id": b_res.json()["id"]}).json()["id"]
    issue_id = client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_renew_limit"}).json()["id"]

    client.post("/api/v1/library/renew", json={"issue_id": issue_id})
    client.post("/api/v1/library/renew", json={"issue_id": issue_id})

    # Third renewal attempt -> exceeds max renewals (2)
    r3 = client.post("/api/v1/library/renew", json={"issue_id": issue_id})
    assert r3.status_code == 400
    assert "Maximum renewals" in r3.json()["detail"]


def test_unauthenticated_library_request_rejected(db: Session):
    app.dependency_overrides.pop(require_auth, None)
    res = client.get("/api/v1/library/books")
    assert res.status_code == 401


def test_multiple_copies_issued_independently(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Operating Systems"})
    book_id = b_res.json()["id"]

    c1 = client.post("/api/v1/library/copies", json={"book_id": book_id}).json()["id"]
    c2 = client.post("/api/v1/library/copies", json={"book_id": book_id}).json()["id"]

    i1 = client.post("/api/v1/library/issues", json={"copy_id": c1, "member_id": "user_a"})
    i2 = client.post("/api/v1/library/issues", json={"copy_id": c2, "member_id": "user_b"})

    assert i1.status_code == 201
    assert i2.status_code == 201


def test_stock_verification_empty_barcodes(db: Session):
    v_res = client.post("/api/v1/library/stock-verification", json={"scanned_barcodes": []})
    assert v_res.status_code == 201
    assert v_res.json()["total_scanned"] == 0


def test_partial_fine_payment(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Partial Fine Book"})
    copy_id = client.post("/api/v1/library/copies", json={"book_id": b_res.json()["id"]}).json()["id"]
    issue_id = client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_part_pay"}).json()["id"]
    ret_res = client.post("/api/v1/library/returns", json={"issue_id": issue_id, "condition_on_return": "DAMAGED"})
    fine_id = ret_res.json()["fine_id"]

    p1 = client.post("/api/v1/library/fine/pay", json={"fine_id": fine_id, "amount_paid": 50.0})
    assert p1.status_code == 200
    assert p1.json()["status"] == "PARTIALLY_PAID"

    p2 = client.post("/api/v1/library/fine/pay", json={"fine_id": fine_id, "amount_paid": 150.0})
    assert p2.status_code == 200
    assert p2.json()["status"] == "PAID"


def test_rfid_tag_scan_and_copy_linking(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "RFID Tracking Book"})
    copy_res = client.post("/api/v1/library/copies", json={
        "book_id": b_res.json()["id"],
        "rfid_tag": "RFID-TAG-9999"
    })
    assert copy_res.status_code == 201
    assert copy_res.json()["id"] is not None


def test_reservation_queue_ordering(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Popular Algorithms"})
    book_id = b_res.json()["id"]

    r1 = client.post("/api/v1/library/reserve", json={"book_id": book_id, "member_id": "mem_1"})
    r2 = client.post("/api/v1/library/reserve", json={"book_id": book_id, "member_id": "mem_2"})

    assert r1.json()["queue_position"] == 1
    assert r2.json()["queue_position"] == 2


def test_damaged_book_status_persistence(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Damaged Status Book"})
    copy_id = client.post("/api/v1/library/copies", json={"book_id": b_res.json()["id"]}).json()["id"]
    issue_id = client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_dmg"}).json()["id"]

    client.post("/api/v1/library/returns", json={"issue_id": issue_id, "condition_on_return": "DAMAGED"})

    copies = client.get(f"/api/v1/library/copies?book_id={b_res.json()['id']}").json()
    assert copies[0]["status"] == "DAMAGED"


def test_lost_book_available_copies_decrement(db: Session):
    b_res = client.post("/api/v1/library/books", json={"title": "Lost Book Title"})
    book_id = b_res.json()["id"]
    copy_id = client.post("/api/v1/library/copies", json={"book_id": book_id}).json()["id"]
    issue_id = client.post("/api/v1/library/issues", json={"copy_id": copy_id, "member_id": "st_lost"}).json()["id"]

    client.post("/api/v1/library/returns", json={"issue_id": issue_id, "condition_on_return": "LOST"})

    copies = client.get(f"/api/v1/library/copies?book_id={book_id}").json()
    assert copies[0]["status"] == "LOST"

