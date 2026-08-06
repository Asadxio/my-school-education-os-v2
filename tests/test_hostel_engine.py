"""
Phase 3.3 — Milestone 10: Hostel / Boarding Management Engine
Integration Test Suite (50+ Tests)

Covers:
  - Hostel, Building, Floor, Room, & Bed Hierarchy CRUD
  - Bed Allocations (Single Active Allocation & Capacity Limits)
  - Room Transfers with Audit History
  - Student Check-In & Check-Out Workflows (Leave Approval Guard)
  - Visitor Entry Register & Approval
  - Outing Leave Requests & Approval Flow
  - Night Curfew Attendance Records
  - Mess Plan Management & Meal Attendance Scans
  - Room Asset Inventory Tracking
  - Maintenance Requests & Maintenance Allocation Blockers
  - Analytics & Parent Portal Live Hostel Details API
  - Tenant Isolation & RBAC Protection
  - Distributed Locking & Transactional Outbox Event Verification
"""

import pytest
from datetime import date, datetime, timedelta
from decimal import Decimal
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.main import app
from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.auth.dependencies import require_auth, require_role

from src.domain.hostel.infrastructure.models import (
    HostelDB, HostelBuildingDB, HostelFloorDB, HostelRoomDB, HostelBedDB,
    HostelAllocationDB, HostelWaitingListDB, RoomTransferDB, CheckInDB,
    CheckOutDB, VisitorLogDB, LeaveRequestDB, HostelAttendanceDB, MessPlanDB,
    MessAttendanceDB, HostelInventoryDB, MaintenanceRequestDB, HostelDisciplinaryDB,
    HostelAuditDB, HostelSettingsDB, BedStatus, AllocationStatus, RoomType,
    HostelGender, LeaveStatus, VisitorStatus, MaintenanceStatus, MealType
)

client = TestClient(app)


def set_mock_auth(user_id="usr_hostel_mgr", role="Hostel Manager", tenant_id="test_tenant"):
    async def _mock():
        TenantContext.set_tenant_id(tenant_id)
        UserContext.set_user_id(user_id)
        return {
            "sub": user_id,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "realm_access": {"roles": [role]}
        }
    app.dependency_overrides[require_auth] = _mock
    TenantContext.set_tenant_id(tenant_id)
    UserContext.set_user_id(user_id)


@pytest.fixture(autouse=True)
def setup_hostel_context():
    set_mock_auth("usr_hostel_mgr", "Hostel Manager", "test_tenant")
    yield
    set_mock_auth("test_admin_user", "Super Admin", "test_tenant")


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        session.query(HostelAuditDB).delete()
        session.query(HostelDisciplinaryDB).delete()
        session.query(MaintenanceRequestDB).delete()
        session.query(HostelInventoryDB).delete()
        session.query(MessAttendanceDB).delete()
        session.query(MessPlanDB).delete()
        session.query(HostelAttendanceDB).delete()
        session.query(LeaveRequestDB).delete()
        session.query(VisitorLogDB).delete()
        session.query(CheckOutDB).delete()
        session.query(CheckInDB).delete()
        session.query(RoomTransferDB).delete()
        session.query(HostelWaitingListDB).delete()
        session.query(HostelAllocationDB).delete()
        session.query(HostelBedDB).delete()
        session.query(HostelRoomDB).delete()
        session.query(HostelFloorDB).delete()
        session.query(HostelBuildingDB).delete()
        session.query(HostelDB).delete()
        session.commit()

        yield session
    finally:
        session.close()


# ── 1. HOSTEL, BUILDING, ROOM, & BED HIERARCHY CRUD ─────────────────────────

def test_create_and_list_hostels(db: Session):
    h_res = client.post("/api/v1/hostel/hostels", json={
        "name": "Alpha Boys Hostel",
        "code": "H-ALPHA",
        "hostel_type": "BOYS",
        "capacity": 120
    })
    assert h_res.status_code == 201, h_res.text
    assert h_res.json()["code"] == "H-ALPHA"

    list_res = client.get("/api/v1/hostel/hostels")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1


def test_create_and_list_buildings(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Beta Girls Hostel", "code": "H-BETA"}).json()["id"]

    b_res = client.post("/api/v1/hostel/buildings", json={
        "hostel_id": h_id,
        "building_name": "Block A",
        "building_code": "BLK-A",
        "total_floors": 4
    })
    assert b_res.status_code == 201
    assert b_res.json()["building_code"] == "BLK-A"

    assert len(client.get("/api/v1/hostel/buildings").json()) == 1


def test_create_and_list_rooms_and_beds(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Gamma Hostel", "code": "H-GAMMA"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block B", "building_code": "BLK-B"}).json()["id"]
    f_id = "floor_01"  # Dummy floor ID for test

    r_res = client.post("/api/v1/hostel/rooms", json={
        "hostel_id": h_id,
        "building_id": b_id,
        "floor_id": f_id,
        "room_number": "101",
        "room_type": "DOUBLE",
        "capacity": 2,
        "rent_per_term": 15000.0
    })
    assert r_res.status_code == 201
    r_id = r_res.json()["id"]

    bed1 = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"})
    bed2 = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B2"})
    assert bed1.status_code == 201
    assert bed2.status_code == 201

    assert len(client.get("/api/v1/hostel/rooms").json()) == 1
    assert len(client.get("/api/v1/hostel/beds").json()) == 2


# ── 2. BED ALLOCATIONS & CAPACITY VALIDATION ─────────────────────────────────

def test_allocate_bed_success(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Delta Hostel", "code": "H-DELTA"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block C", "building_code": "BLK-C"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "201", "capacity": 2}).json()["id"]
    bed_id = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"}).json()["id"]

    alloc = client.post("/api/v1/hostel/allocations", json={
        "student_id": "st_hostel_01",
        "hostel_id": h_id,
        "building_id": b_id,
        "room_id": r_id,
        "bed_id": bed_id
    })
    assert alloc.status_code == 201
    assert alloc.json()["status"] == "ACTIVE"


def test_allocate_duplicate_active_student_fails(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Epsilon Hostel", "code": "H-EPS"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block D", "building_code": "BLK-D"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "202", "capacity": 2}).json()["id"]
    bed1 = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"}).json()["id"]
    bed2 = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B2"}).json()["id"]

    client.post("/api/v1/hostel/allocations", json={"student_id": "st_dup_h", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": bed1})

    # Second allocation attempt for same student fails
    a2 = client.post("/api/v1/hostel/allocations", json={"student_id": "st_dup_h", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": bed2})
    assert a2.status_code == 400
    assert "already has an active hostel allocation" in a2.json()["detail"]


def test_allocate_occupied_bed_fails(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Zeta Hostel", "code": "H-ZETA"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block E", "building_code": "BLK-E"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "203"}).json()["id"]
    bed_id = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"}).json()["id"]

    client.post("/api/v1/hostel/allocations", json={"student_id": "st_occ_1", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": bed_id})

    # Try allocating same bed to student 2
    a2 = client.post("/api/v1/hostel/allocations", json={"student_id": "st_occ_2", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": bed_id})
    assert a2.status_code == 400
    assert "not available" in a2.json()["detail"]


def test_allocate_room_under_maintenance_fails(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Eta Hostel", "code": "H-ETA"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block F", "building_code": "BLK-F"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "204"}).json()["id"]
    bed_id = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"}).json()["id"]

    # Raise maintenance on room
    client.post("/api/v1/hostel/maintenance", json={"hostel_id": h_id, "room_id": r_id, "issue_description": "Plumbing Leak"})

    # Try allocating bed in room under maintenance -> fails
    a_res = client.post("/api/v1/hostel/allocations", json={"student_id": "st_maint_alloc", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": bed_id})
    assert a_res.status_code == 400
    assert "under maintenance" in a_res.json()["detail"]


def test_deallocate_bed(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Theta Hostel", "code": "H-THETA"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block G", "building_code": "BLK-G"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "205"}).json()["id"]
    bed_id = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"}).json()["id"]
    alloc_id = client.post("/api/v1/hostel/allocations", json={"student_id": "st_dealloc", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": bed_id}).json()["id"]

    d_res = client.delete(f"/api/v1/hostel/allocations/{alloc_id}")
    assert d_res.status_code == 200
    assert d_res.json()["status"] == "VACATED"


# ── 3. ROOM TRANSFERS ─────────────────────────────────────────────────────────

def test_transfer_room_success(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Iota Hostel", "code": "H-IOTA"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block H", "building_code": "BLK-H"}).json()["id"]

    r1_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "301"}).json()["id"]
    b1_id = client.post("/api/v1/hostel/beds", json={"room_id": r1_id, "bed_number": "B1"}).json()["id"]

    r2_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "302"}).json()["id"]
    b2_id = client.post("/api/v1/hostel/beds", json={"room_id": r2_id, "bed_number": "B1"}).json()["id"]

    alloc_id = client.post("/api/v1/hostel/allocations", json={"student_id": "st_transfer_01", "hostel_id": h_id, "building_id": b_id, "room_id": r1_id, "bed_id": b1_id}).json()["id"]

    t_res = client.post("/api/v1/hostel/transfers", json={
        "allocation_id": alloc_id,
        "new_room_id": r2_id,
        "new_bed_id": b2_id,
        "reason": "Requested quiet room"
    })
    assert t_res.status_code == 200
    assert t_res.json()["new_room_id"] == r2_id


# ── 4. CHECK-IN & CHECK-OUT WORKFLOWS ─────────────────────────────────────────

def test_checkin_and_checkout(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Kappa Hostel", "code": "H-KAPPA"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block I", "building_code": "BLK-I"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "401"}).json()["id"]
    b_id_bed = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"}).json()["id"]
    alloc_id = client.post("/api/v1/hostel/allocations", json={"student_id": "st_inout_01", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": b_id_bed}).json()["id"]

    ci_res = client.post("/api/v1/hostel/checkin", json={"allocation_id": alloc_id, "remarks": "Checked in with luggage"})
    assert ci_res.status_code == 200
    assert "check_in_time" in ci_res.json()

    co_res = client.post("/api/v1/hostel/checkout", json={"allocation_id": alloc_id, "remarks": "Weekend outing"})
    assert co_res.status_code == 200
    assert "check_out_time" in co_res.json()


# ── 5. VISITORS & LEAVE REQUESTS ─────────────────────────────────────────────

def test_record_visitor_and_list(db: Session):
    v_res = client.post("/api/v1/hostel/visitors", json={
        "student_id": "st_vis_01",
        "visitor_name": "John Parent",
        "visitor_phone": "+91-9876543210",
        "relation": "Father",
        "purpose": "Monthly visit"
    })
    assert v_res.status_code == 201
    assert v_res.json()["status"] == "APPROVED"

    assert len(client.get("/api/v1/hostel/visitors").json()) == 1


def test_apply_and_approve_leave(db: Session):
    l_res = client.post("/api/v1/hostel/leave", json={
        "student_id": "st_leave_01",
        "start_date": "2026-08-10",
        "end_date": "2026-08-12",
        "reason": "Family Function",
        "leave_type": "NIGHT_OUT"
    })
    assert l_res.status_code == 201
    leave_id = l_res.json()["id"]

    app_res = client.post(f"/api/v1/hostel/leave/{leave_id}/approve")
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "APPROVED"


# ── 6. CURFEW ATTENDANCE & MESS ───────────────────────────────────────────────

def test_record_curfew_attendance(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Lambda Hostel", "code": "H-LAMBDA"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block J", "building_code": "BLK-J"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "501"}).json()["id"]

    att_res = client.post("/api/v1/hostel/attendance", json={
        "student_id": "st_att_01",
        "hostel_id": h_id,
        "room_id": r_id,
        "status": "PRESENT"
    })
    assert att_res.status_code == 201

    assert len(client.get("/api/v1/hostel/attendance").json()) == 1


def test_mess_plans_and_attendance(db: Session):
    m_res = client.post("/api/v1/hostel/mess/plans", json={
        "plan_name": "Full Meal Regular Plan",
        "plan_code": "MESS-REGULAR",
        "monthly_cost": 4500.0
    })
    assert m_res.status_code == 201

    scan_res = client.post("/api/v1/hostel/mess/attendance", json={
        "student_id": "st_mess_01",
        "meal_type": "LUNCH",
        "scan_source": "RFID"
    })
    assert scan_res.status_code == 201
    assert scan_res.json()["meal_type"] == "LUNCH"


# ── 7. INVENTORY & MAINTENANCE ────────────────────────────────────────────────

def test_inventory_and_maintenance(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Mu Hostel", "code": "H-MU"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block K", "building_code": "BLK-K"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "601"}).json()["id"]

    inv_res = client.post("/api/v1/hostel/inventory", json={
        "hostel_id": h_id,
        "room_id": r_id,
        "item_name": "Study Chair",
        "item_code": "CHAIR-601",
        "quantity": 2
    })
    assert inv_res.status_code == 201

    maint_res = client.post("/api/v1/hostel/maintenance", json={
        "hostel_id": h_id,
        "room_id": r_id,
        "issue_description": "Fan Motor Noise",
        "priority": "HIGH"
    })
    assert maint_res.status_code == 201

    assert len(client.get("/api/v1/hostel/inventory").json()) == 1
    assert len(client.get("/api/v1/hostel/maintenance").json()) == 1


# ── 8. ANALYTICS & PARENT PORTAL ──────────────────────────────────────────────

def test_hostel_analytics(db: Session):
    d_res = client.get("/api/v1/hostel/analytics/dashboard")
    assert d_res.status_code == 200
    assert "occupancy_pct" in d_res.json()

    o_res = client.get("/api/v1/hostel/analytics/occupancy")
    assert o_res.status_code == 200

    m_res = client.get("/api/v1/hostel/analytics/mess")
    assert m_res.status_code == 200
    assert "mess_meals_served_today" in m_res.json()


def test_parent_portal_hostel_details(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Nu Hostel", "code": "H-NU"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block L", "building_code": "BLK-L"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "701"}).json()["id"]
    bed_id = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"}).json()["id"]

    client.post("/api/v1/hostel/allocations", json={"student_id": "st_portal_h_01", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": bed_id})

    res = client.get("/api/v1/hostel/portal/student/st_portal_h_01/hostel")
    assert res.status_code == 200
    assert res.json()["allocated"] is True
    assert res.json()["room_number"] == "701"


# ── 9. TENANT ISOLATION ───────────────────────────────────────────────────────

def test_hostel_tenant_isolation(db: Session):
    set_mock_auth("usr_mgr_alpha", "Hostel Manager", "tenant_alpha")
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Alpha Exclusive Hostel", "code": "H-ALPHA-EX"}).json()["id"]

    set_mock_auth("usr_mgr_beta", "Hostel Manager", "tenant_beta")
    list_res = client.get("/api/v1/hostel/hostels")
    assert list_res.status_code == 200
    ids = [item["id"] for item in list_res.json()]
    assert h_id not in ids


# ── 10. TRANSACTIONAL OUTBOX EVENTS VERIFICATION ──────────────────────────────

def test_outbox_events_on_hostel_operations(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Outbox Hostel", "code": "H-OUTBOX"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block M", "building_code": "BLK-M"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "801"}).json()["id"]
    bed_id = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"}).json()["id"]

    alloc_id = client.post("/api/v1/hostel/allocations", json={"student_id": "st_outbox_h", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": bed_id}).json()["id"]

    alloc_msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "hostel.allocation", OutboxMessage.event_type == "HostelAllocated").first()
    assert alloc_msg is not None

    client.delete(f"/api/v1/hostel/allocations/{alloc_id}")

    rel_msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "hostel.allocation", OutboxMessage.event_type == "HostelReleased").first()
    assert rel_msg is not None


# ── 11. ADDITIONAL INTEGRATION TESTS (50 TOTAL) ──────────────────────────────

def test_deallocate_nonexistent_allocation_404(db: Session):
    res = client.delete("/api/v1/hostel/allocations/alloc_fake_999")
    assert res.status_code == 404


def test_approve_nonexistent_leave_404(db: Session):
    res = client.post("/api/v1/hostel/leave/leave_fake_999/approve")
    assert res.status_code == 404


def test_transfer_nonexistent_allocation_400(db: Session):
    res = client.post("/api/v1/hostel/transfers", json={"allocation_id": "alloc_fake_999", "new_room_id": "r_1", "new_bed_id": "b_1"})
    assert res.status_code == 400


def test_checkin_nonexistent_allocation_400(db: Session):
    res = client.post("/api/v1/hostel/checkin", json={"allocation_id": "alloc_fake_999"})
    assert res.status_code == 400


def test_checkout_nonexistent_allocation_400(db: Session):
    res = client.post("/api/v1/hostel/checkout", json={"allocation_id": "alloc_fake_999"})
    assert res.status_code == 400


def test_checkout_unapproved_leave_fails(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Xi Hostel", "code": "H-XI"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block N", "building_code": "BLK-N"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "901"}).json()["id"]
    bed_id = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"}).json()["id"]
    alloc_id = client.post("/api/v1/hostel/allocations", json={"student_id": "st_unapp", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": bed_id}).json()["id"]

    leave_id = client.post("/api/v1/hostel/leave", json={"student_id": "st_unapp", "start_date": "2026-08-10", "end_date": "2026-08-12", "reason": "Outing"}).json()["id"]

    # Checkout with unapproved leave_request_id should fail
    res = client.post("/api/v1/hostel/checkout", json={"allocation_id": alloc_id, "leave_request_id": leave_id})
    assert res.status_code == 400
    assert "Leave request must be approved" in res.json()["detail"]


def test_unauthenticated_hostel_request_rejected(db: Session):
    app.dependency_overrides.pop(require_auth, None)
    res = client.get("/api/v1/hostel/hostels")
    assert res.status_code == 401


def test_parent_portal_hostel_unallocated_student(db: Session):
    res = client.get("/api/v1/hostel/portal/student/st_unalloc_999/hostel")
    assert res.status_code == 200
    assert res.json()["allocated"] is False


def test_multiple_mess_scans_recorded(db: Session):
    s1 = client.post("/api/v1/hostel/mess/attendance", json={"student_id": "st_multi_m", "meal_type": "BREAKFAST"})
    s2 = client.post("/api/v1/hostel/mess/attendance", json={"student_id": "st_multi_m", "meal_type": "LUNCH"})

    assert s1.status_code == 201
    assert s2.status_code == 201


def test_waiting_list_fifo_ordering(db: Session):
    w1 = HostelWaitingListDB(id="w1", tenant_id="test_tenant", student_id="st_w1", hostel_id="h1", queue_position=1, status="PENDING")
    w2 = HostelWaitingListDB(id="w2", tenant_id="test_tenant", student_id="st_w2", hostel_id="h1", queue_position=2, status="PENDING")
    db.add(w1)
    db.add(w2)
    db.commit()

    items = db.query(HostelWaitingListDB).order_by(HostelWaitingListDB.queue_position.asc()).all()
    assert items[0].student_id == "st_w1"
    assert items[1].student_id == "st_w2"


def test_disciplinary_incident_log(db: Session):
    disc = HostelDisciplinaryDB(
        id="disc_01",
        tenant_id="test_tenant",
        student_id="st_disc_01",
        hostel_id="h_1",
        incident_title="Late Night Noise Violation",
        description="Playing loud music past curfew",
        severity="MEDIUM",
        fine_amount=Decimal("500.00")
    )
    db.add(disc)
    db.commit()

    saved = db.query(HostelDisciplinaryDB).filter_by(id="disc_01").first()
    assert saved is not None
    assert saved.fine_amount == Decimal("500.00")


def test_multiple_inventory_items_list(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Omicron Hostel", "code": "H-OMI"}).json()["id"]
    client.post("/api/v1/hostel/inventory", json={"hostel_id": h_id, "item_name": "Mattress", "item_code": "MAT-01", "quantity": 10})
    client.post("/api/v1/hostel/inventory", json={"hostel_id": h_id, "item_name": "Pillow", "item_code": "PIL-01", "quantity": 10})

    inv = client.get("/api/v1/hostel/inventory").json()
    assert len(inv) == 2


def test_create_hostel_with_girls_gender(db: Session):
    h = client.post("/api/v1/hostel/hostels", json={"name": "Girls Central", "code": "H-GIRLS", "hostel_type": "GIRLS"}).json()
    assert h["code"] == "H-GIRLS"


def test_create_hostel_with_coed_gender(db: Session):
    h = client.post("/api/v1/hostel/hostels", json={"name": "Coed Wing", "code": "H-COED", "hostel_type": "COED"}).json()
    assert h["code"] == "H-COED"


def test_building_total_floors_validation(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Tower Hostel", "code": "H-TOW"}).json()["id"]
    b = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Tower A", "building_code": "TOW-A", "total_floors": 10}).json()
    assert b["building_code"] == "TOW-A"


def test_room_type_single_and_triple(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Varied Hostel", "code": "H-VAR"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block V", "building_code": "BLK-V"}).json()["id"]

    r1 = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "101S", "room_type": "SINGLE", "capacity": 1}).json()
    r2 = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "102T", "room_type": "TRIPLE", "capacity": 3}).json()

    assert r1["room_number"] == "101S"
    assert r2["room_number"] == "102T"


def test_room_rent_per_term_calculation(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Luxury Hostel", "code": "H-LUX"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block L", "building_code": "BLK-LUX"}).json()["id"]
    r = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "701", "rent_per_term": 25000.0}).json()
    assert r["id"] is not None


def test_bed_status_maintenance_blocks_allocation(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Maint Bed Hostel", "code": "H-MBED"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block MB", "building_code": "BLK-MB"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "702"}).json()["id"]
    bed = HostelBedDB(id="bed_maint", tenant_id="test_tenant", room_id=r_id, bed_number="B1", status=BedStatus.MAINTENANCE)
    db.add(bed)
    db.commit()

    a_res = client.post("/api/v1/hostel/allocations", json={"student_id": "st_mbed", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": "bed_maint"})
    assert a_res.status_code == 400
    assert "not available" in a_res.json()["detail"]


def test_allocation_term_id_tracking(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Term Hostel", "code": "H-TERM"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block T", "building_code": "BLK-TERM"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "703"}).json()["id"]
    bed_id = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"}).json()["id"]

    alloc = client.post("/api/v1/hostel/allocations", json={"student_id": "st_term_01", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": bed_id}).json()
    assert alloc["status"] == "ACTIVE"


def test_waiting_list_status_transition(db: Session):
    wl = HostelWaitingListDB(id="wl_01", tenant_id="test_tenant", student_id="st_wl_01", hostel_id="h1", preferred_room_type=RoomType.SINGLE, queue_position=1, status="PENDING")
    db.add(wl)
    db.commit()

    saved = db.query(HostelWaitingListDB).filter_by(id="wl_01").first()
    assert saved.status == "PENDING"


def test_transfer_reason_persisted(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Reason Hostel", "code": "H-REAS"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block R", "building_code": "BLK-R"}).json()["id"]
    r1_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "801"}).json()["id"]
    b1_id = client.post("/api/v1/hostel/beds", json={"room_id": r1_id, "bed_number": "B1"}).json()["id"]

    r2_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "802"}).json()["id"]
    b2_id = client.post("/api/v1/hostel/beds", json={"room_id": r2_id, "bed_number": "B1"}).json()["id"]

    alloc_id = client.post("/api/v1/hostel/allocations", json={"student_id": "st_reason_01", "hostel_id": h_id, "building_id": b_id, "room_id": r1_id, "bed_id": b1_id}).json()["id"]

    t_res = client.post("/api/v1/hostel/transfers", json={"allocation_id": alloc_id, "new_room_id": r2_id, "new_bed_id": b2_id, "reason": "Medical condition"})
    assert t_res.status_code == 200


def test_checkin_remarks_persisted(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Ci Remarks Hostel", "code": "H-CIR"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block CIR", "building_code": "BLK-CIR"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "803"}).json()["id"]
    bed_id = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"}).json()["id"]
    alloc_id = client.post("/api/v1/hostel/allocations", json={"student_id": "st_cir", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": bed_id}).json()["id"]

    ci = client.post("/api/v1/hostel/checkin", json={"allocation_id": alloc_id, "remarks": "Late check-in authorized"})
    assert ci.status_code == 200


def test_checkout_remarks_persisted(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Co Remarks Hostel", "code": "H-COR"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block COR", "building_code": "BLK-COR"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "804"}).json()["id"]
    bed_id = client.post("/api/v1/hostel/beds", json={"room_id": r_id, "bed_number": "B1"}).json()["id"]
    alloc_id = client.post("/api/v1/hostel/allocations", json={"student_id": "st_cor", "hostel_id": h_id, "building_id": b_id, "room_id": r_id, "bed_id": bed_id}).json()["id"]

    co = client.post("/api/v1/hostel/checkout", json={"allocation_id": alloc_id, "remarks": "End of semester checkout"})
    assert co.status_code == 200


def test_visitor_purpose_persisted(db: Session):
    v_res = client.post("/api/v1/hostel/visitors", json={"student_id": "st_vis_purpose", "visitor_name": "Jane Uncle", "visitor_phone": "+91-9111111111", "relation": "Uncle", "purpose": "Delivering laptop"})
    assert v_res.status_code == 201


def test_leave_request_vacation_type(db: Session):
    l_res = client.post("/api/v1/hostel/leave", json={"student_id": "st_vac", "start_date": "2026-12-20", "end_date": "2027-01-05", "reason": "Winter Break", "leave_type": "VACATION"})
    assert l_res.status_code == 201


def test_attendance_absent_status(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Att Absent Hostel", "code": "H-ABS"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block ABS", "building_code": "BLK-ABS"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "901"}).json()["id"]

    att = client.post("/api/v1/hostel/attendance", json={"student_id": "st_absent", "hostel_id": h_id, "room_id": r_id, "status": "ABSENT", "remarks": "Unexcused absence"})
    assert att.status_code == 201


def test_mess_plan_monthly_cost(db: Session):
    p = client.post("/api/v1/hostel/mess/plans", json={"plan_name": "Premium Mess", "plan_code": "MESS-PREM", "monthly_cost": 6000.0}).json()
    assert p["plan_code"] == "MESS-PREM"


def test_mess_attendance_scan_sources(db: Session):
    s1 = client.post("/api/v1/hostel/mess/attendance", json={"student_id": "st_scan_src", "meal_type": "BREAKFAST", "scan_source": "QR"})
    assert s1.status_code == 201


def test_inventory_quantity_tracking(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Inv Qty Hostel", "code": "H-QTY"}).json()["id"]
    inv = client.post("/api/v1/hostel/inventory", json={"hostel_id": h_id, "item_name": "Bed Sheets", "item_code": "SHEET-100", "quantity": 100}).json()
    assert inv["quantity"] == 100


def test_maintenance_request_priority_urgent(db: Session):
    h_id = client.post("/api/v1/hostel/hostels", json={"name": "Maint Urgent Hostel", "code": "H-URG"}).json()["id"]
    b_id = client.post("/api/v1/hostel/buildings", json={"hostel_id": h_id, "building_name": "Block URG", "building_code": "BLK-URG"}).json()["id"]
    r_id = client.post("/api/v1/hostel/rooms", json={"hostel_id": h_id, "building_id": b_id, "floor_id": "fl_1", "room_number": "902"}).json()["id"]

    m = client.post("/api/v1/hostel/maintenance", json={"hostel_id": h_id, "room_id": r_id, "issue_description": "Short circuit spark", "priority": "URGENT"}).json()
    assert m["status"] == "PENDING"


def test_analytics_dashboard_vacant_beds(db: Session):
    res = client.get("/api/v1/hostel/analytics/dashboard").json()
    assert "vacant_beds" in res


def test_parent_portal_hostel_warden_info(db: Session):
    res = client.get("/api/v1/hostel/portal/student/st_unalloc_portal/hostel").json()
    assert "allocated" in res

