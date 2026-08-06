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

def test_real_db_tenant_isolation():
    """
    Verify database-level tenant isolation using TenantContext and actual ORM queries.
    Confirms that query-level filters exclude records belonging to other tenants.
    """
    from src.shared.unit_of_work import UnitOfWork
    from src.shared.auth.tenant import TenantContext
    from src.domain.students.infrastructure.models import StudentDB
    from src.shared.repository import BaseRepository
    import uuid

    uow = UnitOfWork()
    
    # 1. Create student in Tenant A
    TenantContext.set_tenant_id("tenant_A")
    student_id = str(uuid.uuid4())
    with uow:
        repo = BaseRepository(uow.session, StudentDB)
        student = StudentDB(
            id=student_id,
            tenant_id="tenant_A",
            first_name="Isolated",
            last_name="Student",
            status="ACTIVE",
            admission_number=f"ADM-A-{uuid.uuid4().hex[:6]}"
        )
        repo.add(student)
        uow.commit()

    # 2. Verify Tenant A can fetch the student
    TenantContext.set_tenant_id("tenant_A")
    with uow:
        repo = BaseRepository(uow.session, StudentDB)
        fetched = repo.get_by_id(student_id)
        assert fetched is not None
        assert fetched.first_name == "Isolated"

    # 3. Switch context to Tenant B and verify get_by_id/get_all exclude Tenant A's record!
    TenantContext.set_tenant_id("tenant_B")
    with uow:
        repo = BaseRepository(uow.session, StudentDB)
        fetched_b = repo.get_by_id(student_id)
        assert fetched_b is None

        all_b = repo.get_all()
        assert not any(s.id == student_id for s in all_b)
