import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_student_promotion_and_rollback():
    # 1. Create a student with initial section
    res = client.post("/api/v1/students", json={
        "first_name": "Promotee",
        "last_name": "Smith",
        "section_id": "sec_initial"
    })
    assert res.status_code == 201
    student_id = res.json()["id"]

    # 2. Promote to new section
    res2 = client.post(f"/api/v1/students/{student_id}/promote?target_section_id=sec_advanced")
    assert res2.status_code == 200
    assert res2.json()["section_id"] == "sec_advanced"

    # 3. Rollback promotion
    res3 = client.post(f"/api/v1/students/{student_id}/promote/rollback")
    assert res3.status_code == 200
    assert res3.json()["section_id"] == "sec_initial"
