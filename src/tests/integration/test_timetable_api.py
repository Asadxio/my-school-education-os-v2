import pytest
from datetime import date
from fastapi.testclient import TestClient
from src.main import app
from src.domain.timetable.presentation.api import get_db

client = TestClient(app)


def test_api_timetable_full_workflow(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    # 1. Create Bell Schedule via API
    res_bs = client.post(
        "/api/v1/timetable/bell-schedules?tenant_id=default",
        json={
            "campus_id": "campus_100",
            "name": "Morning Bell Shift",
            "description": "Standard morning schedule",
            "slots": [
                {
                    "period_number": 1,
                    "name": "P1",
                    "start_time": "08:00:00",
                    "end_time": "08:45:00",
                    "period_type": "ACADEMIC",
                    "is_break": False,
                }
            ],
        },
    )
    assert res_bs.status_code == 201
    bs_data = res_bs.json()
    bs_id = bs_data["id"]

    # 2. Get list of Bell Schedules
    res_bs_list = client.get("/api/v1/timetable/bell-schedules?campus_id=campus_100&tenant_id=default")
    assert res_bs_list.status_code == 200
    assert len(res_bs_list.json()) == 1

    # 3. Create Classroom via API
    res_room = client.post(
        "/api/v1/timetable/classrooms?tenant_id=default",
        json={
            "campus_id": "campus_100",
            "name": "Lab 1",
            "code": "LAB-01",
            "capacity": 30,
            "room_type": "LABORATORY",
        },
    )
    assert res_room.status_code == 201
    room_id = res_room.json()["id"]

    # 4. Create Timetable Header (Draft v1)
    res_h = client.post(
        "/api/v1/timetable/headers?tenant_id=default",
        json={
            "campus_id": "campus_100",
            "academic_year_id": "AY-2026",
            "term_id": "TERM-1",
            "class_id": "CLS-10",
            "section_id": "SEC-10A",
            "bell_schedule_id": bs_id,
            "name": "Grade 10A Master Timetable",
            "effective_from": "2026-09-01",
        },
    )
    assert res_h.status_code == 201
    h_data = res_h.json()
    h_id = h_data["id"]
    assert h_data["version"] == 1
    assert h_data["status"] == "DRAFT"

    # Fetch time_slot_id from DB
    from src.domain.timetable.infrastructure.models import TimeSlotModel
    ts = db_session.query(TimeSlotModel).filter(TimeSlotModel.bell_schedule_id == bs_id).first()
    ts_id = ts.id

    # 5. Add Slot to Timetable
    res_slot = client.post(
        f"/api/v1/timetable/headers/{h_id}/slots?tenant_id=default",
        json={
            "day_of_week": "MONDAY",
            "time_slot_id": ts_id,
            "subject_id": "SUB-PHYSICS",
            "teacher_id": "EMP-PHYS-01",
            "room_id": room_id,
            "is_double_period": True,
        },
    )
    assert res_slot.status_code == 201
    slot_id = res_slot.json()["id"]

    # 6. Validate Timetable via API -> Should be valid
    res_val = client.post(f"/api/v1/timetable/headers/{h_id}/validate?tenant_id=default")
    assert res_val.status_code == 200
    assert res_val.json()["is_valid"] is True

    # 7. Publish Timetable via API
    res_pub = client.post(f"/api/v1/timetable/headers/{h_id}/publish?approved_by=Principal_John&tenant_id=default")
    assert res_pub.status_code == 200
    assert res_pub.json()["status"] == "PUBLISHED"
    assert res_pub.json()["approved_by"] == "Principal_John"

    # 8. Query Daily Schedule via API for Monday 2026-09-07
    res_daily = client.get("/api/v1/timetable/daily?section_id=SEC-10A&target_date=2026-09-07&tenant_id=default")
    assert res_daily.status_code == 200
    daily_data = res_daily.json()
    assert daily_data["has_timetable"] is True
    assert len(daily_data["slots"]) == 1
    assert daily_data["slots"][0]["effective_teacher_id"] == "EMP-PHYS-01"

    # 9. Assign Substitute Teacher via API
    res_sub = client.post(
        "/api/v1/timetable/substitutions?tenant_id=default",
        json={
            "timetable_slot_id": slot_id,
            "date": "2026-09-07",
            "substitute_teacher_id": "EMP-SUB-99",
            "reason": "Emergency medical leave",
            "approved_by": "Vice Principal",
        },
    )
    assert res_sub.status_code == 201
    assert res_sub.json()["substitute_teacher_id"] == "EMP-SUB-99"

    # 10. Re-query Daily Schedule via API -> Effective teacher should update to EMP-SUB-99
    res_daily_after = client.get("/api/v1/timetable/daily?section_id=SEC-10A&target_date=2026-09-07&tenant_id=default")
    assert res_daily_after.status_code == 200
    assert res_daily_after.json()["slots"][0]["effective_teacher_id"] == "EMP-SUB-99"
    assert res_daily_after.json()["slots"][0]["is_substituted"] is True
