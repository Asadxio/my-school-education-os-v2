import pytest
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from src.main import app

from src.domain.lms.presentation.api import get_db
from src.shared.auth.tenant import TenantContext

client = TestClient(app)
TENANT_ID = "tenant_test"


def test_api_lms_full_workflow(db_session):
    token = TenantContext.set_tenant_id(TENANT_ID)

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        tenant_qs = f"?tenant_id={TENANT_ID}"

        # 1. Create Rubric
        rubric_payload = {
            "name": "API Math Rubric",
            "description": "Rubric for API testing",
            "criteria": [
                {"criterion_name": "Logic", "max_points": 50.0, "weightage_percent": 50.0},
                {"criterion_name": "Presentation", "max_points": 50.0, "weightage_percent": 50.0},
            ],
        }
        r = client.post(f"/api/v1/lms/rubrics{tenant_qs}", json=rubric_payload)
        assert r.status_code == 201
        rubric = r.json()
        rubric_id = rubric["id"]
        c1_id = rubric["criteria"][0]["id"]
        c2_id = rubric["criteria"][1]["id"]

        # Get Rubric
        r = client.get(f"/api/v1/lms/rubrics/{rubric_id}{tenant_qs}")
        assert r.status_code == 200

        # 2. Create Coursework
        due = (datetime.utcnow() + timedelta(days=3)).isoformat()
        cw_payload = {
            "campus_id": "campus_01",
            "title": "API Algebra Homework",
            "description": "Solve API algebra problems.",
            "subject_id": "SUB-MATH",
            "class_id": "CLS-10",
            "section_id": "SEC-10A",
            "teacher_id": "TCH-01",
            "due_date": due,
            "max_marks": 100.0,
            "coursework_type": "HOMEWORK",
            "rubric_id": rubric_id,
            "sync_to_gradebook": True,
        }
        r = client.post(f"/api/v1/lms/coursework{tenant_qs}", json=cw_payload)
        assert r.status_code == 201
        cw = r.json()
        cw_id = cw["id"]
        assert cw["status"] == "DRAFT"
        assert cw["gradebook_sync_status"] == "PENDING"

        # List Coursework
        r = client.get(f"/api/v1/lms/coursework{tenant_qs}&campus_id=campus_01")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        # Get Coursework details
        r = client.get(f"/api/v1/lms/coursework/{cw_id}{tenant_qs}")
        assert r.status_code == 200

        # Publish Coursework
        r = client.patch(f"/api/v1/lms/coursework/{cw_id}/publish{tenant_qs}&teacher_id=TCH-01")
        assert r.status_code == 200
        assert r.json()["status"] == "OPEN"

        # Duplicate Coursework
        r = client.post(f"/api/v1/lms/coursework/{cw_id}/duplicate{tenant_qs}&new_teacher_id=TCH-02")
        assert r.status_code == 201
        assert r.json()["teacher_id"] == "TCH-02"

        # 3. Submit Coursework
        sub_payload = {
            "student_id": "STU-API-10",
            "text_content": "API Submission Content",
        }
        r = client.post(f"/api/v1/lms/coursework/{cw_id}/submissions{tenant_qs}", json=sub_payload)
        assert r.status_code == 201
        sub = r.json()
        sub_id = sub["id"]
        assert sub["submission_status"] == "SUBMITTED"
        assert sub["is_late"] is False

        # Add Attachment
        att_payload = {
            "file_name": "working.pdf",
            "mime_type": "application/pdf",
            "size_bytes": 50000,
            "storage_key": "s3://key/working.pdf",
        }
        r = client.post(f"/api/v1/lms/submissions/{sub_id}/attachments{tenant_qs}", json=att_payload)
        assert r.status_code == 201
        assert r.json()["virus_scan_status"] == "CLEAN"

        # List Submissions for Coursework
        r = client.get(f"/api/v1/lms/coursework/{cw_id}/submissions{tenant_qs}")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        # List Student Submissions
        r = client.get(f"/api/v1/lms/submissions/student/STU-API-10{tenant_qs}")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        # 4. Grade Submission
        grade_payload = {
            "grader_id": "TCH-01",
            "marks_obtained": 95.0,
            "letter_grade": "A+",
            "feedback_text": "Great work on API submission!",
            "criterion_scores": {c1_id: 48.0, c2_id: 47.0},
        }
        r = client.post(f"/api/v1/lms/submissions/{sub_id}/grade{tenant_qs}", json=grade_payload)
        assert r.status_code == 201
        assert r.json()["marks_obtained"] == 95.0

        # Verify Coursework gradebook sync updated
        r = client.get(f"/api/v1/lms/coursework/{cw_id}{tenant_qs}")
        assert r.status_code == 200
        assert r.json()["gradebook_sync_status"] == "SYNCED"

        # 5. Analytics & Student Timeline
        r = client.get(f"/api/v1/lms/analytics/student/STU-API-10{tenant_qs}")
        assert r.status_code == 200
        assert r.json()["student_id"] == "STU-API-10"

        r = client.get(f"/api/v1/lms/timeline/student/STU-API-10{tenant_qs}&campus_id=campus_01")
        assert r.status_code == 200
        assert r.json()["student_id"] == "STU-API-10"
    finally:
        app.dependency_overrides.clear()
        TenantContext.reset_tenant_id(token)
