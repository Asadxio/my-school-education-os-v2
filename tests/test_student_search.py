import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_student_advanced_search():
    # Create test students
    client.post("/api/v1/students", json={
        "first_name": "Searchy",
        "last_name": "Doe",
        "admission_number": "ADM-SEARCH-001",
        "rfid_card_id": "RFID-SEARCH-999"
    })
    
    # Search by first name
    res = client.get("/api/v1/students/search?q=Searchy")
    assert res.status_code == 200
    data = res.json()
    assert data["total"] >= 1
    assert any(i["first_name"] == "Searchy" for i in data["items"])

    # Search by RFID card
    res2 = client.get("/api/v1/students/search?q=RFID-SEARCH-999")
    assert res2.status_code == 200
    data2 = res2.json()
    assert data2["total"] >= 1
