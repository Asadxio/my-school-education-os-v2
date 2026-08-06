import pytest
import io
import uuid
from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient
from datetime import datetime

from src.main import app
from src.shared.auth.tenant import TenantContext
from src.shared.events.outbox import SessionLocal
from src.domain.onboarding.infrastructure.models import BulkImportJobDB, BulkImportErrorDB, BulkImportProfileDB
from src.domain.students.infrastructure.models import StudentDB, GuardianDB
from src.domain.hr.infrastructure.models import EmployeeModel
from src.domain.onboarding.application.worker import BackgroundWorker

client = TestClient(app)

@pytest.fixture
def clean_db():
    session = SessionLocal()
    # Wipe the staging tables
    session.execute(text("DELETE FROM bulk_import_errors"))
    session.execute(text("DELETE FROM bulk_import_jobs"))
    session.execute(text("DELETE FROM bulk_import_profiles"))
    session.execute(text("DELETE FROM background_jobs"))
    session.execute(text("DELETE FROM students_enrollment"))
    session.execute(text("DELETE FROM guardians"))
    session.execute(text("DELETE FROM hr_employees"))
    session.execute(text("DELETE FROM outbox_messages"))
    session.commit()
    try:
        yield session
    finally:
        session.close()

def test_bulk_import_csv_validation_dry_run(clean_db: Session):
    # 1. Prepare malformed student CSV content
    csv_content = (
        "First Name,Last Name,Gender,Class,Section,Admission Number\n"
        "Bobby,Brown,MALE,Grade 10,A,STUD-001\n"
        "Alice,Green,INVALID_GENDER,Grade 10,B,STUD-002\n"  # Invalid gender (validation failure)
        "Bobby,Brown,MALE,Grade 10,A,STUD-001\n"           # Duplicate admission (validation failure)
    )

    # 2. Upload the file (defaults to dry_run=True)
    resp = client.post(
        "/api/v1/onboarding/import",
        data={"entity_type": "student", "dry_run": "true", "import_mode": "APPEND"},
        files={"file": ("students.csv", csv_content.encode("utf-8"), "text/csv")}
    )
    assert resp.status_code == 202
    job_data = resp.json()
    job_id = job_data["job_id"]
    assert job_data["status"] == "PENDING"

    # 3. Run background worker to execute validation
    worker = BackgroundWorker()
    processed = worker.process_pending_jobs()
    assert processed is True

    # 4. Check job status and row-level errors in DB
    job_status_resp = client.get(f"/api/v1/onboarding/import/jobs/{job_id}")
    assert job_status_resp.status_code == 200
    status_data = job_status_resp.json()
    assert status_data["status"] == "COMPLETED"
    assert status_data["total_rows"] == 3
    assert status_data["error_count"] == 2  # Invalid gender and Duplicate admission

    errors = status_data["errors"]
    assert any("gender" in e["error_message"].lower() for e in errors)
    assert any("duplicate" in e["error_message"].lower() for e in errors)

    # 5. Verify database remains untouched (dry run)
    TenantContext.set_tenant_id("test_tenant")
    assert clean_db.query(StudentDB).count() == 0

def test_bulk_import_commit_success(clean_db: Session):
    # 1. Prepare valid staff CSV content
    csv_content = (
        "First Name,Last Name,Email,Department,Designation,Role\n"
        "John,Doe,john.doe.staff@myschool.edu,Science,Professor,Teacher\n"
        "Jane,Smith,jane.smith.staff@myschool.edu,Admin,HR Executive,Admin\n"
    )

    # 2. Upload file with dry_run = False
    resp = client.post(
        "/api/v1/onboarding/import",
        data={"entity_type": "staff", "dry_run": "false", "import_mode": "APPEND"},
        files={"file": ("staff.csv", csv_content.encode("utf-8"), "text/csv")}
    )
    assert resp.status_code == 202
    job_id = resp.json()["job_id"]

    # 3. Process with worker
    worker = BackgroundWorker()
    worker.process_pending_jobs()
    from tests.test_onboarding import drain_outbox
    drain_outbox(clean_db)

    # 4. Check completion
    job_status_resp = client.get(f"/api/v1/onboarding/import/jobs/{job_id}")
    assert job_status_resp.json()["status"] == "COMPLETED"
    assert job_status_resp.json()["error_count"] == 0

    # 5. Check if staff employees seeded correctly in database
    TenantContext.set_tenant_id("test_tenant")
    employees = clean_db.query(EmployeeModel).all()
    assert len(employees) == 2
    assert {e.email for e in employees} == {
        "john.doe.staff@myschool.edu",
        "jane.smith.staff@myschool.edu"
    }

def test_bulk_import_duplicate_prevention(clean_db: Session):
    csv_content = "First Name,Last Name,Email,Department,Designation,Role\nJohn,Doe,john.dup@myschool.edu,Science,Professor,Teacher\n"

    # Upload once
    resp1 = client.post(
        "/api/v1/onboarding/import",
        data={"entity_type": "staff", "dry_run": "false"},
        files={"file": ("staff_dup.csv", csv_content.encode("utf-8"), "text/csv")}
    )
    assert resp1.status_code == 202
    
    # Process
    worker = BackgroundWorker()
    worker.process_pending_jobs()
    from tests.test_onboarding import drain_outbox
    drain_outbox(clean_db)

    # Upload again (identical file content)
    resp2 = client.post(
        "/api/v1/onboarding/import",
        data={"entity_type": "staff", "dry_run": "false"},
        files={"file": ("staff_dup.csv", csv_content.encode("utf-8"), "text/csv")}
    )
    # Must reject with 409 Conflict due to file hash match
    assert resp2.status_code == 409
    assert "Duplicate file" in resp2.json()["detail"]
