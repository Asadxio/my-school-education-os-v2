import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_student_transfer():
    # 1. Create student
    res = client.post("/api/v1/students", json={
        "first_name": "Transferee",
        "last_name": "Brown"
    })
    assert res.status_code == 201
    student_id = res.json()["id"]

    # 2. Transfer
    res2 = client.post(f"/api/v1/students/{student_id}/transfer", json={
        "transfer_type": "CAMPUS",
        "from_campus_id": "campus_a",
        "to_campus_id": "campus_b",
        "reason": "Family relocation",
        "tc_issued": True,
        "tc_number": "TC-99912"
    })
    assert res2.status_code == 200
    data = res2.json()
    assert data["transfer_type"] == "CAMPUS"
    assert data["tc_number"] == "TC-99912"

    # 3. Retrieve student and check status is TRANSFERRED
    res3 = client.get(f"/api/v1/students/{student_id}")
    assert res3.json()["status"] == "TRANSFERRED"
