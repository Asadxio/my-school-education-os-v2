import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_export_invoice_pdf_and_excel():
    # 1. Create an invoice
    payload = {
        "invoice_number": "INV-TEST-REP-99",
        "debtor_id": "std_test_99",
        "debtor_type": "STUDENT",
        "invoice_date": "2026-07-29",
        "due_date": "2026-08-29",
        "notes": "Test report generation notes",
        "line_items": [
            {
                "description": "Tuition Fee Q3",
                "unit_amount": 5000.0,
                "quantity": 1.0,
                "discount_amount": 0.0,
                "tax_amount": 250.0
            }
        ]
    }
    res = client.post("/finance/v2/ar/invoices", json=payload)
    assert res.status_code == 201, f"Failed to create invoice: {res.text}"
    inv_id = res.json()["id"]

    # 2. Get PDF
    res_pdf = client.get(f"/finance/v2/reports/invoices/{inv_id}/pdf")
    assert res_pdf.status_code == 200
    assert res_pdf.headers["content-type"] == "application/pdf"
    assert len(res_pdf.content) > 0

    # 3. Get Excel
    res_excel = client.get("/finance/v2/reports/ar-summary/excel")
    assert res_excel.status_code == 200
    assert res_excel.headers["content-type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert len(res_excel.content) > 0
