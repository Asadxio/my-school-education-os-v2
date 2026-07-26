
import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.shared.auth.dependencies import require_auth
from unittest.mock import MagicMock
from src.domain.students.application.services import StudentService
from src.domain.students.presentation.api import get_student_service
from fastapi import HTTPException

def override_auth_tenant(tenant):
    def _mock():
        return {"sub": "test", "tenant_id": tenant, "realm_access": {"roles": ["admin"]}}
    app.dependency_overrides[require_auth] = _mock

@pytest.fixture
def mock_student_service():
    mock = MagicMock(spec=StudentService)
    app.dependency_overrides[get_student_service] = lambda: mock
    yield mock
    app.dependency_overrides.pop(get_student_service, None)

def test_tenant_isolation_get(mock_student_service):
    # Simulate a tenant mismatch inside the service throwing an HTTPException
    mock_student_service.get.side_effect = HTTPException(status_code=403, detail="Cross-tenant access denied")
    
    override_auth_tenant("tenant_B")
    client = TestClient(app)
    res = client.get("/api/v1/students/student_of_tenant_A")
    assert res.status_code == 403
    app.dependency_overrides.pop(require_auth, None)
