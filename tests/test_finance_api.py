"""
Tests for the Finance API.
Routes: /api/v1/finance/feecategorys, /api/v1/finance/feeplans, /api/v1/finance/feeplanitems
"""
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_create_and_get_fee_category():
    res = client.post("/api/v1/finance/feecategorys", json={
        "name": "Tuition Fee",
        "description": "Annual tuition"
    })
    assert res.status_code == 201, f"Expected 201, got {res.status_code}: {res.text}"
    cat_id = res.json()["id"]

    res2 = client.get(f"/api/v1/finance/feecategorys/{cat_id}")
    assert res2.status_code == 200
    assert res2.json()["name"] == "Tuition Fee"

def test_list_fee_categories():
    res = client.get("/api/v1/finance/feecategorys")
    assert res.status_code == 200
    assert isinstance(res.json(), list)

def test_create_fee_plan():
    res = client.post("/api/v1/finance/feeplans", json={
        "name": "Standard Plan",
        "total_amount": 10000.0
    })
    assert res.status_code == 201, f"Expected 201, got {res.status_code}: {res.text}"

def test_list_fee_plans():
    res = client.get("/api/v1/finance/feeplans")
    assert res.status_code == 200
    assert isinstance(res.json(), list)
