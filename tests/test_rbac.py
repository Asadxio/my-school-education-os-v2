import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from src.shared.auth.dependencies import require_role, require_auth

app = FastAPI()

@app.get("/protected")
def protected_endpoint(
    claims: dict = Depends(require_role(["School Owner", "Principal"]))
):
    return {"status": "ok"}

client = TestClient(app)

def test_rbac_super_admin():
    app.dependency_overrides[require_auth] = lambda: {"sub": "test_user", "realm_access": {"roles": ["Super Admin"]}}
    response = client.get("/protected")
    assert response.status_code == 200
    app.dependency_overrides.clear()

def test_rbac_school_owner():
    app.dependency_overrides[require_auth] = lambda: {"sub": "test_user", "realm_access": {"roles": ["School Owner"]}}
    response = client.get("/protected")
    assert response.status_code == 200
    app.dependency_overrides.clear()

def test_rbac_principal():
    app.dependency_overrides[require_auth] = lambda: {"sub": "test_user", "realm_access": {"roles": ["Principal"]}}
    response = client.get("/protected")
    assert response.status_code == 200
    app.dependency_overrides.clear()

def test_rbac_office_staff_deny():
    app.dependency_overrides[require_auth] = lambda: {"sub": "test_user", "realm_access": {"roles": ["Office Staff"]}}
    response = client.get("/protected")
    assert response.status_code == 403
    app.dependency_overrides.clear()

def test_rbac_teacher_deny():
    app.dependency_overrides[require_auth] = lambda: {"sub": "test_user", "realm_access": {"roles": ["Teacher"]}}
    response = client.get("/protected")
    assert response.status_code == 403
    app.dependency_overrides.clear()

def test_rbac_readonly_deny():
    app.dependency_overrides[require_auth] = lambda: {"sub": "test_user", "realm_access": {"roles": ["Read Only"]}}
    response = client.get("/protected")
    assert response.status_code == 403
    app.dependency_overrides.clear()
