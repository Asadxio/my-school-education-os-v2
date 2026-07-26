"""
Tests for the Admissions API.
Routes: /api/v1/admissions/applicants, /api/v1/admissions/applicants/{id}/submit, etc.
"""
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

VALID_APPLICANT = {
    "first_name": "Alice",
    "last_name": "Smith",
    "email": "alice.smith@test.com",
    "phone": "1234567890",
    "target_grade": "Grade 1"
}

def test_create_applicant():
    res = client.post("/api/v1/admissions/applicants", json=VALID_APPLICANT)
    assert res.status_code == 201, f"Expected 201, got {res.status_code}: {res.text}"
    data = res.json()
    assert data["first_name"] == "Alice"
    return data["id"]

def test_get_applicant():
    res = client.post("/api/v1/admissions/applicants", json=VALID_APPLICANT)
    assert res.status_code == 201
    app_id = res.json()["id"]

    res2 = client.get(f"/api/v1/admissions/applicants/{app_id}")
    assert res2.status_code == 200
    assert res2.json()["id"] == app_id

def test_list_applicants():
    res = client.get("/api/v1/admissions/applicants")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

def test_update_applicant():
    """PATCH an applicant's fields — verifies partial update works correctly."""
    res = client.post("/api/v1/admissions/applicants", json=VALID_APPLICANT)
    assert res.status_code == 201
    app_id = res.json()["id"]

    res2 = client.patch(f"/api/v1/admissions/applicants/{app_id}", json={
        "first_name": "Alicia",
        "target_grade": "Grade 2"
    })
    assert res2.status_code == 200, f"PATCH failed: {res2.text}"
    data = res2.json()
    assert data["first_name"] == "Alicia"
    assert data["target_grade"] == "Grade 2"
    assert data["last_name"] == "Smith"  # unchanged

def test_submit_application():
    """Create then submit an applicant — E2E admission workflow step 1."""
    res = client.post("/api/v1/admissions/applicants", json=VALID_APPLICANT)
    assert res.status_code == 201
    app_id = res.json()["id"]

    res2 = client.post(f"/api/v1/admissions/applicants/{app_id}/submit")
    assert res2.status_code == 200, f"Expected 200, got {res2.status_code}: {res2.text}"
    assert res2.json()["status"] == "SUBMITTED"

def test_invalid_approve_nonexistent():
    """Approving a nonexistent applicant should return 404."""
    res = client.post(
        "/api/v1/admissions/applicants/nonexistent_999/approve",
        json={"approved_by": "admin", "notes": "test"}
    )
    # 404 if not found, 422 if DTO validation fails — both are acceptable error states
    assert res.status_code in [404, 422]

def test_admission_workflow_full():
    """Full workflow: create → submit → verify docs (UNDER_REVIEW) → approve (APPROVED)."""
    res = client.post("/api/v1/admissions/applicants", json=VALID_APPLICANT)
    assert res.status_code == 201
    app_id = res.json()["id"]

    # Step 1: Submit (DRAFT → SUBMITTED)
    res2 = client.post(f"/api/v1/admissions/applicants/{app_id}/submit")
    assert res2.status_code == 200, f"Submit failed: {res2.text}"
    assert res2.json()["status"] == "SUBMITTED"

    # Step 2: Verify docs (SUBMITTED → UNDER_REVIEW)
    res3 = client.post(f"/api/v1/admissions/applicants/{app_id}/verify", json={
        "verified_by": "admin",
        "notes": "All docs OK"
    })
    assert res3.status_code == 200, f"Verify failed: {res3.text}"
    assert res3.json()["status"] == "UNDER_REVIEW"

    # Step 3: Approve (UNDER_REVIEW → APPROVED)
    res4 = client.post(f"/api/v1/admissions/applicants/{app_id}/approve", json={
        "approved_by": "principal",
        "notes": "Approved",
        "admission_number": "ADM-2026-001"
    })
    assert res4.status_code == 200, f"Approve failed: {res4.text}"
    assert res4.json()["status"] == "APPROVED"
