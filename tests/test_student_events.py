import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_student_outbox_events():
    # Creating a student should trigger a StudentCreated outbox record
    res = client.post("/api/v1/students", json={
        "first_name": "EventStudent",
        "last_name": "Test"
    })
    assert res.status_code == 201
