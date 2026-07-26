"""
Tests for the Students API.
Routes: /api/v1/students, /api/v1/guardians
"""
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

VALID_STUDENT = {
    "first_name": "John",
    "last_name": "Doe",
}

VALID_GUARDIAN = {
    "first_name": "Jane",
    "last_name": "Doe",
}

def test_create_student():
    res = client.post("/api/v1/students", json=VALID_STUDENT)
    assert res.status_code == 201, f"Expected 201, got {res.status_code}: {res.text}"
    data = res.json()
    assert data["first_name"] == "John"

def test_get_student():
    res = client.post("/api/v1/students", json=VALID_STUDENT)
    assert res.status_code == 201
    student_id = res.json()["id"]

    res2 = client.get(f"/api/v1/students/{student_id}")
    assert res2.status_code == 200
    assert res2.json()["id"] == student_id

def test_list_students():
    res = client.get("/api/v1/students")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

def test_archive_student():
    res = client.post("/api/v1/students", json=VALID_STUDENT)
    assert res.status_code == 201
    student_id = res.json()["id"]

    res2 = client.post(f"/api/v1/students/{student_id}/archive")
    assert res2.status_code == 200
    assert res2.json()["status"] == "INACTIVE"

def test_bulk_archive():
    res = client.post("/api/v1/students", json=VALID_STUDENT)
    assert res.status_code == 201
    student_id = res.json()["id"]

    res2 = client.post("/api/v1/students/bulk/archive", json={"student_ids": [student_id]})
    assert res2.status_code == 200
    assert isinstance(res2.json(), list)

def test_create_guardian():
    res = client.post("/api/v1/guardians", json=VALID_GUARDIAN)
    assert res.status_code == 201, f"Expected 201, got {res.status_code}: {res.text}"
    data = res.json()
    assert data["first_name"] == "Jane"

def test_get_guardian():
    res = client.post("/api/v1/guardians", json=VALID_GUARDIAN)
    assert res.status_code == 201
    guardian_id = res.json()["id"]

    res2 = client.get(f"/api/v1/guardians/{guardian_id}")
    assert res2.status_code == 200

def test_add_emergency_contact():
    res = client.post("/api/v1/students", json=VALID_STUDENT)
    assert res.status_code == 201
    student_id = res.json()["id"]

    res2 = client.post(f"/api/v1/students/{student_id}/emergency-contacts", json={
        "name": "Uncle Bob",
        "relationship_type": "UNCLE",
        "phone": "9876543210"
    })
    assert res2.status_code == 200, f"Expected 200, got {res2.status_code}: {res2.text}"
