import pytest
from datetime import date
from fastapi.testclient import TestClient
from src.main import app

from src.domain.examination.presentation.api import get_db
from src.shared.auth.tenant import TenantContext

client = TestClient(app)
TENANT_ID = "tenant_test"


def test_api_examination_full_workflow(db_session):
    token = TenantContext.set_tenant_id(TENANT_ID)

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        tenant_qs = f"?tenant_id={TENANT_ID}"

        # 1. Create Exam Session
        session_payload = {
            "campus_id": "campus_01",
            "academic_year": "2026-2027",
            "term": "TERM-1",
            "name": "API Mid-Term Exam",
            "session_type": "MIDTERM",
            "start_date": "2026-10-01",
            "end_date": "2026-10-15",
            "ranking_policy": "COMPETITION",
        }
        r = client.post(f"/api/v1/examination/sessions{tenant_qs}", json=session_payload)
        assert r.status_code == 201
        session = r.json()
        session_id = session["id"]
        assert session["status"] == "DRAFT"

        # Schedule session
        r = client.patch(f"/api/v1/examination/sessions/{session_id}/schedule{tenant_qs}")
        assert r.status_code == 200
        assert r.json()["status"] == "SCHEDULED"

        # List sessions
        r = client.get(f"/api/v1/examination/sessions{tenant_qs}&campus_id=campus_01")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        # 2. Create Assessment Template
        template_payload = {
            "name": "API Standard 100",
            "total_marks": 100.0,
            "pass_marks": 35.0,
            "components": [
                {"name": "Theory", "max_marks": 70.0, "pass_marks": 25.0},
                {"name": "Practical", "max_marks": 30.0, "pass_marks": 10.0},
            ],
        }
        r = client.post(f"/api/v1/examination/templates{tenant_qs}", json=template_payload)
        assert r.status_code == 201
        template_id = r.json()["id"]

        # 3. Add Subject Exam
        subject_exam_payload = {
            "subject_id": "SUB-MATH",
            "subject_name": "Mathematics",
            "class_id": "CLS-10",
            "section_id": "SEC-10A",
            "credit_hours": 4.0,
            "credit_source": "MANUAL",
            "template_id": template_id,
        }
        r = client.post(f"/api/v1/examination/sessions/{session_id}/subject-exams{tenant_qs}", json=subject_exam_payload)
        assert r.status_code == 201
        se_id = r.json()["id"]

        # 4. Enter Marks
        marks_payload = {
            "student_id": "STU-API-01",
            "component_marks": {"Theory": 60.0, "Practical": 25.0},
            "entered_by": "TCH-01",
        }
        r = client.post(f"/api/v1/examination/subject-exams/{se_id}/marks{tenant_qs}", json=marks_payload)
        assert r.status_code == 201
        assert r.json()["total_marks_obtained"] == 85.0

        # Submit Marks
        r = client.post(f"/api/v1/examination/subject-exams/{se_id}/submit{tenant_qs}&submitted_by=TCH-01")
        assert r.status_code == 200
        assert r.json()["submitted_count"] == 1

        # 5. Configure Grade Boundary
        gb_payload = {
            "grade_scale_id": "SCALE-API",
            "grade_scale_name": "API Scale",
            "grade_scale_version": 1,
            "effective_from": "2026-01-01",
            "grade_label": "A",
            "min_percentage": 80.0,
            "max_percentage": 100.0,
            "grade_points": 4.0,
        }
        r = client.post(f"/api/v1/examination/grade-boundaries{tenant_qs}", json=gb_payload)
        assert r.status_code == 201

        # 6. Configure Promotion Rule
        pr_payload = {
            "academic_year": "2026-2027",
            "from_class_id": "CLS-10",
            "to_class_id": "CLS-11",
            "min_attendance_percent": 75.0,
            "min_overall_percentage": 35.0,
        }
        r = client.post(f"/api/v1/examination/promotion-rules{tenant_qs}", json=pr_payload)
        assert r.status_code == 201

        # 7. Compute Section Results & Apply Promotion Rules
        compute_payload = {
            "class_id": "CLS-10",
            "section_id": "SEC-10A",
            "grade_scale_id": "SCALE-API",
            "student_ids": ["STU-API-01"],
        }
        r = client.post(f"/api/v1/examination/sessions/{session_id}/compute-results{tenant_qs}", json=compute_payload)
        assert r.status_code == 200
        results = r.json()
        assert len(results) == 1
        assert results[0]["percentage"] == 85.0

        # Apply Promotion Rules
        r = client.post(f"/api/v1/examination/sessions/{session_id}/apply-promotion-rules{tenant_qs}&academic_year=2026-2027&class_id=CLS-10&section_id=SEC-10A")
        assert r.status_code == 200

        # Get Results
        r = client.get(f"/api/v1/examination/sessions/{session_id}/results{tenant_qs}&section_id=SEC-10A")
        assert r.status_code == 200
        assert len(r.json()) == 1

        # Get Analytics
        r = client.get(f"/api/v1/examination/sessions/{session_id}/analytics{tenant_qs}&section_id=SEC-10A")
        assert r.status_code == 200
        analytics = r.json()
        assert analytics["student_count"] == 1
        assert analytics["pass_percentage"] == 100.0

        # 8. 3-Tier Approval Workflow
        # Submit for approval
        r = client.post(f"/api/v1/examination/sessions/{session_id}/submit-for-approval{tenant_qs}",
                        json={"section_id": "SEC-10A", "submitted_by": "TCH-01"})
        assert r.status_code == 201
        assert r.json()["approval_status"] == "PENDING_HOD"

        # HOD Approve
        r = client.patch(f"/api/v1/examination/sessions/{session_id}/hod-approve{tenant_qs}",
                         json={"section_id": "SEC-10A", "hod_id": "HOD-01"})
        assert r.status_code == 200
        assert r.json()["approval_status"] == "PENDING_PRINCIPAL"

        # Principal Approve & Publish
        r = client.patch(f"/api/v1/examination/sessions/{session_id}/principal-approve{tenant_qs}",
                         json={"section_id": "SEC-10A", "principal_id": "PRIN-01"})
        assert r.status_code == 200
        assert r.json()["approval_status"] == "APPROVED"

        # 9. Report Cards
        r = client.post(f"/api/v1/examination/sessions/{session_id}/report-cards{tenant_qs}",
                        json={"section_id": "SEC-10A", "student_ids": ["STU-API-01"], "generated_by": "ADMIN"})
        assert r.status_code == 201
        assert len(r.json()["generated"]) == 1

        # Preview report card
        r = client.get(f"/api/v1/examination/sessions/{session_id}/report-cards/STU-API-01/preview{tenant_qs}")
        assert r.status_code == 200
        assert r.json()["preview"] is True

        # Publish report cards
        r = client.post(f"/api/v1/examination/sessions/{session_id}/publish-report-cards{tenant_qs}&published_by=ADMIN")
        assert r.status_code == 200
        assert r.json()["published_count"] == 1

        # 10. Transcript
        transcript_payload = {
            "student_id": "STU-API-01",
            "academic_year": "2026-2027",
            "exam_session_ids": [session_id],
            "generated_by": "REGISTRAR",
            "is_official": True,
        }
        r = client.post(f"/api/v1/examination/transcripts{tenant_qs}", json=transcript_payload)
        assert r.status_code == 201
        assert r.json()["official_number"] is not None

        # Get student transcripts
        r = client.get(f"/api/v1/examination/transcripts/STU-API-01{tenant_qs}")
        assert r.status_code == 200
        assert len(r.json()) >= 1
    finally:
        app.dependency_overrides.clear()
        TenantContext.reset_tenant_id(token)
