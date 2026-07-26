"""
Tests for the Academics API.
Routes: /api/v1/academics/academicyears, /api/v1/academics/academicsessions,
        /api/v1/academics/campuses, /api/v1/academics/academicclasses,
        /api/v1/academics/academicsections, /api/v1/academics/subjects
"""
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_create_and_get_academic_year():
    res = client.post("/api/v1/academics/academicyears", json={
        "name": "2026-2027",
        "start_date": "2026-01-01",
        "end_date": "2026-12-31",
        "is_active": True
    })
    assert res.status_code == 201, f"Expected 201, got {res.status_code}: {res.text}"
    year_id = res.json()["id"]

    res2 = client.get(f"/api/v1/academics/academicyears/{year_id}")
    assert res2.status_code == 200
    assert res2.json()["name"] == "2026-2027"

def test_list_academic_years():
    res = client.get("/api/v1/academics/academicyears")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

def test_create_campus():
    res = client.post("/api/v1/academics/campuses", json={
        "name": "Main Campus",
        "code": "MC001",
        "address": "123 Main St"
    })
    assert res.status_code == 201, f"Expected 201, got {res.status_code}: {res.text}"

def test_list_campuses():
    res = client.get("/api/v1/academics/campuses")
    assert res.status_code == 200
