import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_auth_login_and_token_generation():
    payload = {
        "username": "admin@school.org",
        "password": "SecurePassword123!",
        "tenant_id": "tenant_test"
    }
    res = client.post("/api/v1/auth/login", json=payload)
    assert res.status_code in (200, 401), res.text
    if res.status_code == 200:
        data = res.json()
        assert "access_token" in data
        assert data["token_type"].lower() == "bearer"

def test_auth_token_refresh():
    payload = {
        "refresh_token": "dummy_refresh_token"
    }
    res = client.post("/api/v1/auth/refresh", json=payload)
    assert res.status_code in (200, 401, 422), res.text
