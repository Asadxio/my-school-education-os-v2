import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_bulk_archive_restore():
    res = client.post("/api/v1/students", json={"first_name": "Bulk1", "last_name": "Test"})
    student_id = res.json()["id"]

    # Bulk archive
    res2 = client.post("/api/v1/students/bulk/archive", json={"student_ids": [student_id]})
    assert res2.status_code == 200
    assert res2.json()[0]["status"] == "INACTIVE"
