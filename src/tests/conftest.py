import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

# Import all models to bind them to the single testing engine
# Import all models to bind them to the single testing engine
from src.domain.crm.infrastructure.models import LeadModel, EnquiryModel, FollowUpModel
from src.domain.admissions.infrastructure.models import ApplicantDB, AdmissionDocumentDB
from src.domain.students.infrastructure.models import StudentDB, GuardianDB
from src.domain.finance.infrastructure.models import FeeCategoryDB, FeePlanDB, FeePlanItemDB
import src.domain.timetable.infrastructure.models
import src.domain.examination.infrastructure.models
import src.domain.communication.infrastructure.models
import src.domain.lms.infrastructure.models
import src.domain.library.infrastructure.models
import src.domain.transport.infrastructure.models
import src.domain.hostel.infrastructure.models
import src.domain.inventory.infrastructure.models
import src.domain.finance.infrastructure.models
import src.domain.analytics.infrastructure.models
import src.domain.hr.infrastructure.models
import src.domain.attendance.infrastructure.models
import src.shared.events.audit  # Registers audit_logs table in Base.metadata
from src.shared.events.outbox import Base


from src.shared.events.inbox import InboxMessage
from src.shared.auth.dependencies import require_auth
from src.shared.auth.tenant import TenantContext, UserContext

_TEST_TENANT = "test_tenant"
_TEST_USER = "test_admin_user"

async def mock_require_auth():
    TenantContext.set_tenant_id(_TEST_TENANT)
    UserContext.set_user_id(_TEST_USER)
    return {
        "sub": _TEST_USER,
        "tenant_id": _TEST_TENANT,
        "realm_access": {
            "roles": ["Super Admin", "admin", "registrar", "Principal", "finance_admin", "accountant"]
        }
    }

# Import apps and DB dependencies
from src.domain.crm.main import app as crm_app
from src.domain.admissions.main import app as admissions_app
from src.domain.academics.main import app as academics_app
from src.domain.students.main import app as students_app
from src.domain.finance.main import app as finance_app
from src.domain.communication.main import app as communication_app
from src.domain.analytics.main import app as analytics_app
from src.domain.attendance.main import app as attendance_app

from src.domain.crm.infrastructure.database import get_db as crm_get_db
from src.domain.admissions.infrastructure.database import get_db as admissions_get_db
from src.domain.academics.main import get_db as academics_get_db
from src.domain.students.main import get_db as students_get_db
from src.domain.finance.main import get_db as finance_get_db
from src.domain.communication.presentation.api import get_db as communication_get_db
from src.domain.analytics.presentation.api import get_db as analytics_get_db
from src.domain.attendance.presentation.api import get_db as attendance_get_db


from sqlalchemy.pool import StaticPool
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture(scope="session")
def engine():
    _engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=_engine)
    yield _engine




@pytest.fixture(scope="function")
def db_session(engine):
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            try:
                conn.execute(table.delete())
            except Exception:
                pass

                
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Provide overriding for each app
@pytest.fixture(scope="function")
def platform_clients(db_session):
    def override_get_db():
        yield db_session
        
    crm_app.dependency_overrides[crm_get_db] = override_get_db
    admissions_app.dependency_overrides[admissions_get_db] = override_get_db
    academics_app.dependency_overrides[academics_get_db] = override_get_db
    students_app.dependency_overrides[students_get_db] = override_get_db
    finance_app.dependency_overrides[finance_get_db] = override_get_db
    communication_app.dependency_overrides[communication_get_db] = override_get_db
    analytics_app.dependency_overrides[analytics_get_db] = override_get_db
    attendance_app.dependency_overrides[attendance_get_db] = override_get_db

    crm_app.dependency_overrides[require_auth] = mock_require_auth
    admissions_app.dependency_overrides[require_auth] = mock_require_auth
    academics_app.dependency_overrides[require_auth] = mock_require_auth
    students_app.dependency_overrides[require_auth] = mock_require_auth
    finance_app.dependency_overrides[require_auth] = mock_require_auth
    communication_app.dependency_overrides[require_auth] = mock_require_auth
    analytics_app.dependency_overrides[require_auth] = mock_require_auth
    attendance_app.dependency_overrides[require_auth] = mock_require_auth

    return {
        "crm": TestClient(crm_app),
        "admissions": TestClient(admissions_app),
        "academics": TestClient(academics_app),
        "students": TestClient(students_app),
        "finance": TestClient(finance_app),
        "communication": TestClient(communication_app),
        "analytics": TestClient(analytics_app),
        "attendance": TestClient(attendance_app),
    }

