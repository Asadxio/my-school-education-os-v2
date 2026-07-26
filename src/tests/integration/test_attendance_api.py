import pytest
from datetime import date, time
from fastapi.testclient import TestClient

from src.domain.attendance.main import app as attendance_app
from src.shared.auth.dependencies import require_auth
from src.shared.domain.enums import AttendanceStatus, PersonType, CalendarDayType, LeaveStatus

def mock_auth_claims():
    return {
        "sub": "user_admin_1",
        "tenant_id": "default",
        "realm_access": {"roles": ["Super Admin", "admin", "teacher"]}
    }

@pytest.fixture(autouse=True)
def override_auth_dependency():
    attendance_app.dependency_overrides[require_auth] = mock_auth_claims
    yield
    if require_auth in attendance_app.dependency_overrides:
        del attendance_app.dependency_overrides[require_auth]

def test_api_mark_and_get_attendance(platform_clients):
    client = platform_clients["attendance"]

    payload = {
        "person_id": "student_999",
        "person_type": "STUDENT",
        "date": "2026-10-15",
        "status": "PRESENT",
        "attendance_type": "DAILY",
        "remarks": "On time"
    }

    response = client.post("/api/v1/attendance/records", json=payload)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["person_id"] == "student_999"
    assert data["status"] == "PRESENT"
    record_id = data["id"]

    # Get record
    get_resp = client.get(f"/api/v1/attendance/records/{record_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["id"] == record_id

def test_api_bulk_mark_attendance(platform_clients):
    client = platform_clients["attendance"]

    payload = {
        "records": [
            {
                "person_id": "student_101",
                "person_type": "STUDENT",
                "date": "2026-10-16",
                "status": "PRESENT"
            },
            {
                "person_id": "student_102",
                "person_type": "STUDENT",
                "date": "2026-10-16",
                "status": "ABSENT"
            }
        ]
    }

    response = client.post("/api/v1/attendance/records/bulk", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["person_id"] == "student_101"
    assert data[1]["person_id"] == "student_102"

def test_api_calendar_day_configuration(platform_clients):
    client = platform_clients["attendance"]

    payload = {
        "date": "2026-12-25",
        "day_type": "HOLIDAY",
        "name": "Christmas Day"
    }

    response = client.post("/api/v1/attendance/calendar", json=payload)
    assert response.status_code == 200
    assert response.json()["name"] == "Christmas Day"

    # Attempting to mark attendance on holiday fails
    mark_payload = {
        "person_id": "student_101",
        "person_type": "STUDENT",
        "date": "2026-12-25",
        "status": "PRESENT"
    }
    fail_resp = client.post("/api/v1/attendance/records", json=mark_payload)
    assert fail_resp.status_code == 400
    assert "Cannot mark attendance on a non-working day" in fail_resp.json()["detail"]

def test_api_leave_request_and_approval_flow(platform_clients):
    client = platform_clients["attendance"]

    payload = {
        "person_id": "employee_55",
        "person_type": "EMPLOYEE",
        "start_date": "2026-11-10",
        "end_date": "2026-11-12",
        "reason": "Personal Leave"
    }

    # 1. Submit
    sub_resp = client.post("/api/v1/attendance/leaves", json=payload)
    assert sub_resp.status_code == 200
    leave_id = sub_resp.json()["id"]

    # 2. List pending
    pending_resp = client.get("/api/v1/attendance/leaves/pending")
    assert pending_resp.status_code == 200
    assert any(item["id"] == leave_id for item in pending_resp.json())

    # 3. Approve
    app_resp = client.post(f"/api/v1/attendance/leaves/{leave_id}/approve?approved_by=principal_1")
    assert app_resp.status_code == 200
    assert app_resp.json()["status"] == "APPROVED"

    # 4. Verify auto-synced attendance
    search_resp = client.get("/api/v1/attendance/records?person_id=employee_55&date_from=2026-11-10&date_to=2026-11-12")
    assert search_resp.status_code == 200
    recs = search_resp.json()
    assert len(recs) == 3
    for r in recs:
        assert r["status"] == "LEAVE"
