import pytest
from datetime import date, datetime, timedelta
from src.domain.library.application.services import LibraryService
from src.shared.domain.enums import (
    BookCopyStatus, LoanStatus, FineStatus, FineTransactionType, BookCondition,
)
from src.shared.auth.tenant import TenantContext


TENANT_ID = "tenant_test"
CAMPUS_ID = "campus_01"


@pytest.fixture(autouse=True)
def set_tenant_context():
    """Set TenantContext for unit tests so global ORM event filter scopes queries correctly."""
    token = TenantContext.set_tenant_id(TENANT_ID)
    yield
    TenantContext.reset_tenant_id(token)


def test_catalog_and_copy_tracking_with_barcodes_and_valuation(db_session):
    service = LibraryService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    # 1. Add Book Catalog Item (with procurement metadata — CTO #11)
    book = service.add_book_to_catalog(
        tenant_id=tenant_id, campus_id=campus_id,
        title="Introduction to Quantum Mechanics", author="David J. Griffiths",
        category="Physics", isbn="978-0131118928", publisher="Pearson",
        rack_location="A-12-04", purchase_order="PO-2026-99", vendor="Oxford Press",
        invoice_reference="INV-9901", donation_flag=False,
    )
    assert book.id is not None
    assert book.title == "Introduction to Quantum Mechanics"
    assert book.purchase_order == "PO-2026-99"

    # 2. Add Physical Book Copy (with valuation & RFID — CTO #1, #6)
    copy = service.add_book_copy(
        tenant_id=tenant_id, book_id=book.id,
        accession_number="ACC-2026-00101", barcode="BAR-9901001",
        rfid_tag="RFID-TAG-001", condition=BookCondition.NEW,
        acquisition_date=date(2026, 1, 15), acquisition_cost=1200.0,
        supplier_id="SUP-01", replacement_cost=1500.0,
    )
    assert copy.id is not None
    assert copy.accession_number == "ACC-2026-00101"
    assert copy.rfid_status == "ACTIVE"
    assert copy.status == BookCopyStatus.AVAILABLE


def test_circulation_loan_renewal_return_and_fine_ledger(db_session):
    service = LibraryService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    # Configure Borrower Policy (CTO #7)
    service.configure_borrower_policy(
        tenant_id=tenant_id, borrower_role="STUDENT",
        max_books_allowed=2, loan_duration_days=14, daily_fine_rate=10.0,
        max_renewals_allowed=1, grace_days=0, campus_id=campus_id,
    )

    book = service.add_book_to_catalog(tenant_id, campus_id, "Data Structures", "Mark Weiss", "CS")
    copy = service.add_book_copy(tenant_id, book.id, "ACC-2026-00201", "BAR-201")

    # 1. Issue Book Copy
    loan = service.issue_book_copy(tenant_id, campus_id, copy.id, "STU-501", "STUDENT")
    assert loan.id is not None
    assert loan.status == LoanStatus.ISSUED
    assert copy.status == BookCopyStatus.ISSUED

    # 2. Renew Loan (with renewal history tracking — CTO #4)
    renewed = service.renew_loan(loan.id, tenant_id, "STU-501")
    assert renewed.status == LoanStatus.RENEWED
    assert renewed.renewals_count == 1
    assert len(renewed.renewal_history) == 1

    # 3. Return Book Copy Overdue (Simulate 5 days overdue -> Rs 50 fine — CTO #2)
    # Manually backdate due_date for test
    loan.due_date = date.today() - timedelta(days=5)
    db_session.commit()

    ret_loan, fine = service.return_book_copy(
        loan.id, tenant_id, "LIBRARIAN-01",
        condition_after_return=BookCondition.GOOD,
    )
    assert ret_loan.status == LoanStatus.RETURNED
    assert copy.status == BookCopyStatus.AVAILABLE
    assert fine is not None
    assert fine.fine_amount == 50.0  # 5 days * Rs 10
    assert len(fine.transactions) == 1
    assert fine.transactions[0].transaction_type == FineTransactionType.CREATED

    # 4. Pay Fine (Immutable Ledger — CTO #2)
    paid_fine = service.pay_fine(fine.id, tenant_id, 50.0, "LIBRARIAN-01", "Cash payment")
    assert paid_fine.status == FineStatus.PAID
    assert len(paid_fine.transactions) == 2
    assert paid_fine.transactions[1].transaction_type == FineTransactionType.PAYMENT


def test_reservations_queue_and_no_dues_clearance(db_session):
    service = LibraryService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    book = service.add_book_to_catalog(tenant_id, campus_id, "Clean Code", "Robert C. Martin", "Software")
    copy = service.add_book_copy(tenant_id, book.id, "ACC-2026-00301", "BAR-301")

    # 1. Reserve Book Queue (CTO #3)
    res1 = service.reserve_book(tenant_id, book.id, "STU-601", "STUDENT")
    assert res1.queue_position == 1

    res2 = service.reserve_book(tenant_id, book.id, "STU-602", "STUDENT")
    assert res2.queue_position == 2

    # 2. Check Library Clearance (No-Dues — CTO #8)
    # Issue copy to STU-700
    loan = service.issue_book_copy(tenant_id, campus_id, copy.id, "STU-700", "STUDENT")

    clearance_blocked = service.check_clearance("STU-700", tenant_id)
    assert clearance_blocked["is_cleared"] is False
    assert len(clearance_blocked["reasons"]) >= 1

    # Return book -> cleared
    service.return_book_copy(loan.id, tenant_id, "LIBRARIAN-01")
    clearance_ok = service.check_clearance("STU-700", tenant_id)
    assert clearance_ok["is_cleared"] is True

    # 3. Search & Analytics Verification
    search_res = service.search_books(tenant_id, campus_id, "Clean Code")
    assert len(search_res) >= 1

    analytics = service.get_analytics(tenant_id, campus_id)
    assert analytics["total_catalog_titles"] >= 1
