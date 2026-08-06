import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_medical_insurance_notes():
    # 1. Create Student
    s_res = client.post("/api/v1/students", json={"first_name": "MedStudent", "last_name": "Smith"})
    student_id = s_res.json()["id"]
    
    # Check that we can read student details safely
    assert student_id is not None
