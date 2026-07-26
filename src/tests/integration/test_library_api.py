import pytest
from datetime import date
from fastapi.testclient import TestClient
from src.main import app

from src.domain.library.presentation.api import get_db
from src.shared.auth.tenant import TenantContext

client = TestClient(app)
TENANT_ID = "tenant_test"


def test_api_library_full_workflow(db_session):
    token = TenantContext.set_tenant_id(TENANT_ID)

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        tenant_qs = f"?tenant_id={TENANT_ID}"

        # 1. Add Borrower Policy
        pol_payload = {
            "borrower_role": "STUDENT",
            "max_books_allowed": 3,
            "loan_duration_days": 14,
            "daily_fine_rate": 5.0,
            "max_renewals_allowed": 1,
            "grace_days": 0,
            "campus_id": "campus_01",
        }
        r = client.post(f"/api/v1/library/policies{tenant_qs}", json=pol_payload)
        assert r.status_code == 201

        # 2. Add Book Catalog Item
        book_payload = {
            "campus_id": "campus_01",
            "title": "API Organic Chemistry",
            "author": "Morrison & Boyd",
            "category": "Chemistry",
            "isbn": "978-0136436690",
            "publisher": "Prentice Hall",
            "rack_location": "B-04-02",
        }
        r = client.post(f"/api/v1/library/books{tenant_qs}", json=book_payload)
        assert r.status_code == 201
        book = r.json()
        book_id = book["id"]

        # List Catalog
        r = client.get(f"/api/v1/library/books{tenant_qs}&campus_id=campus_01")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        # Get Book details
        r = client.get(f"/api/v1/library/books/{book_id}{tenant_qs}")
        assert r.status_code == 200

        # Add Book Copy
        copy_payload = {
            "accession_number": "ACC-API-001",
            "barcode": "BAR-API-001",
            "rfid_tag": "RFID-API-001",
            "condition": "GOOD",
        }
        r = client.post(f"/api/v1/library/books/{book_id}/copies{tenant_qs}", json=copy_payload)
        assert r.status_code == 201
        copy = r.json()
        copy_id = copy["id"]

        # Get Copy by barcode
        r = client.get(f"/api/v1/library/copies/barcode/BAR-API-001{tenant_qs}")
        assert r.status_code == 200

        # 3. Circulation: Issue Book Copy
        issue_payload = {
            "campus_id": "campus_01",
            "copy_id": copy_id,
            "borrower_id": "STU-API-99",
            "borrower_role": "STUDENT",
        }
        r = client.post(f"/api/v1/library/loans/issue{tenant_qs}", json=issue_payload)
        assert r.status_code == 201
        loan = r.json()
        loan_id = loan["id"]

        # Renew Loan
        r = client.post(f"/api/v1/library/loans/{loan_id}/renew{tenant_qs}&borrower_id=STU-API-99")
        assert r.status_code == 200
        assert r.json()["renewals_count"] == 1

        # Return Book Copy
        return_payload = {
            "returned_by": "LIBRARIAN-API",
            "condition_after_return": "GOOD",
        }
        r = client.post(f"/api/v1/library/loans/{loan_id}/return{tenant_qs}", json=return_payload)
        assert r.status_code == 200
        assert r.json()["status"] == "RETURNED"

        # 4. Reserve Book
        res_payload = {
            "borrower_id": "STU-API-88",
            "borrower_role": "STUDENT",
        }
        r = client.post(f"/api/v1/library/books/{book_id}/reserve{tenant_qs}", json=res_payload)
        assert r.status_code == 201
        assert r.json()["queue_position"] == 1

        # 5. Clearance, Search & Analytics
        r = client.get(f"/api/v1/library/clearance/STU-API-99{tenant_qs}")
        assert r.status_code == 200
        assert r.json()["is_cleared"] is True

        r = client.get(f"/api/v1/library/search{tenant_qs}&campus_id=campus_01&q=Organic")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        r = client.get(f"/api/v1/library/analytics{tenant_qs}&campus_id=campus_01")
        assert r.status_code == 200
        assert r.json()["total_catalog_titles"] >= 1
    finally:
        app.dependency_overrides.clear()
        TenantContext.reset_tenant_id(token)
