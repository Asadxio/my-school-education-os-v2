import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_guardian_scheduling_and_priority():
    # 1. Create Student & Guardian
    s_res = client.post("/api/v1/students", json={"first_name": "Child", "last_name": "Doe"})
    g_res = client.post("/api/v1/guardians", json={"first_name": "Parent", "last_name": "Doe"})
    
    student_id = s_res.json()["id"]
    guardian_id = g_res.json()["id"]

    # 2. Add guardian link
    link_res = client.post(f"/api/v1/students/{student_id}/guardians", json={
        "guardian_id": guardian_id,
        "relationship_type": "FATHER",
        "is_primary": True
    })
    assert link_res.status_code == 200
    assert link_res.json()["is_primary"] is True
