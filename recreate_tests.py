import os

def write_test_students():
    with open("tests/test_students_api.py", "w") as f:
        f.write("""
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_create_student():
    res = client.post("/api/v1/students", json={"first_name": "John", "last_name": "Doe", "tenant_id": "test_tenant", "target_grade": "1"})
    assert res.status_code == 201
    
    student_id = res.json()["id"]
    res2 = client.get(f"/api/v1/students/{student_id}")
    assert res2.status_code == 200
    
    res3 = client.post(f"/api/v1/students/{student_id}/archive")
    assert res3.status_code == 200

    res4 = client.post("/api/v1/students/bulk/archive", json={"student_ids": [student_id]})
    assert res4.status_code == 200

    res5 = client.post(f"/api/v1/students/{student_id}/emergency-contacts", json={"name": "Uncle Sam", "relationship_type": "UNCLE", "phone": "123"})
    assert res5.status_code == 200

def test_create_guardian():
    res = client.post("/api/v1/guardians", json={"first_name": "Jane", "last_name": "Doe", "tenant_id": "test_tenant"})
    assert res.status_code == 201
""")

def write_test_academics():
    with open("tests/test_academics_api.py", "w") as f:
        f.write("""
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_create_year():
    res = client.post("/api/v1/academics/years", json={"name": "2026", "start_date": "2026-01-01", "end_date": "2026-12-31"})
    assert res.status_code == 201
    year_id = res.json()["id"]
    res2 = client.get(f"/api/v1/academics/years/{year_id}")
    assert res2.status_code == 200
""")

def write_test_admissions():
    with open("tests/test_admissions_api.py", "w") as f:
        f.write("""
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_applicant_workflow():
    res = client.post("/api/v1/admissions/applicants", json={"first_name": "A", "last_name": "B", "tenant_id": "test", "target_grade": "1"})
    assert res.status_code == 201
    app_id = res.json()["id"]

    res2 = client.post(f"/api/v1/admissions/applicants/{app_id}/submit")
    assert res2.status_code in [200, 201]

def test_invalid_transitions():
    res = client.post("/api/v1/admissions/applicants/app_999/approve", json={"approved_by": "test", "notes": ""})
    assert res.status_code == 404
""")

def write_test_finance():
    with open("tests/test_finance_api.py", "w") as f:
        f.write("""
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_create_category():
    res = client.post("/api/v1/finance/categories", json={"name": "Tuition"})
    assert res.status_code == 201
""")

write_test_students()
write_test_academics()
write_test_admissions()
write_test_finance()

print("Recreated missing tests successfully without mocks.")
