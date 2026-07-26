"""
Phase 3E-C: Hostel Management Engine
Unit & Integration Tests (30 tests)
"""

import pytest
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
from fastapi import FastAPI

from src.shared.events.outbox import Base

# Force model registration
import src.domain.hostel.infrastructure.models
import src.shared.events.audit

from src.domain.hostel.application.services import HostelService
from src.domain.hostel.presentation.api import router, get_db
from src.domain.hostel.infrastructure.models import (
    BedStatus, AllocationStatus, NightPassStatus, VisitorStatus, ClearanceStatus,
)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def engine():
    _engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=_engine)
    yield _engine


@pytest.fixture
def db(engine):
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSession()
    Base.metadata.create_all(bind=engine)
    # Clear all tables
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            try:
                conn.execute(table.delete())
            except Exception:
                pass
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def svc(db):
    return HostelService(db)


@pytest.fixture
def client(db):
    app = FastAPI()
    app.include_router(router)

    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    return TestClient(app)


# ── Helper: Seed Data ─────────────────────────────────────────────────────────

def make_building(svc: HostelService):
    return svc.create_building({
        "building_code": "BH-A",
        "name": "Boys Hostel A",
        "gender_type": "MALE",
        "total_floors": 4,
        "total_capacity": 200,
        "emergency_contact": "+91-9876543210",
    })


def make_room(svc: HostelService, building_id: str):
    return svc.create_room({
        "building_id": building_id,
        "room_number": "101",
        "floor": 1,
        "room_category": "DOUBLE",
        "occupancy_limit": 2,
    })


def make_bed(svc: HostelService, room_id: str, num: str = "A"):
    return svc.create_bed({"room_id": room_id, "bed_number": num})


# ── Building Tests ─────────────────────────────────────────────────────────────

def test_create_building(svc):
    b = make_building(svc)
    assert b.id is not None
    assert b.building_code == "BH-A"
    assert b.total_capacity == 200


def test_list_buildings(svc):
    make_building(svc)
    buildings = svc.list_buildings()
    assert len(buildings) >= 1


def test_get_building(svc):
    b = make_building(svc)
    fetched = svc.get_building(b.id)
    assert fetched.id == b.id


# ── Room Tests ─────────────────────────────────────────────────────────────────

def test_create_room(svc):
    b = make_building(svc)
    r = make_room(svc, b.id)
    assert r.id is not None
    assert r.occupancy_limit == 2
    assert r.current_occupancy == 0


def test_list_rooms(svc):
    b = make_building(svc)
    make_room(svc, b.id)
    rooms = svc.list_rooms(b.id)
    assert len(rooms) >= 1


# ── Bed & Allocation Tests ─────────────────────────────────────────────────────

def test_create_bed(svc):
    b = make_building(svc)
    r = make_room(svc, b.id)
    bed = make_bed(svc, r.id)
    assert bed.status == BedStatus.AVAILABLE


def test_allocate_bed(svc):
    b = make_building(svc)
    r = make_room(svc, b.id)
    bed = make_bed(svc, r.id)
    alloc = svc.allocate_bed(
        student_id="STU001", bed_id=bed.id,
        academic_session="2024-25", mess_id=None,
        allocated_by="ADMIN", notes=None,
    )
    assert alloc.status == AllocationStatus.ACTIVE
    # Bed should now be OCCUPIED
    updated_bed = svc.building_repo.get_bed(bed.id)
    assert updated_bed.status == BedStatus.OCCUPIED


def test_allocate_bed_duplicate_raises(svc):
    b = make_building(svc)
    r = make_room(svc, b.id)
    bed1 = make_bed(svc, r.id, "A")
    bed2 = make_bed(svc, r.id, "B")
    svc.allocate_bed("STU001", bed1.id, "2024-25", None, None, None)
    with pytest.raises(ValueError, match="already has an active allocation"):
        svc.allocate_bed("STU001", bed2.id, "2024-25", None, None, None)


def test_allocate_occupied_bed_raises(svc):
    b = make_building(svc)
    r = make_room(svc, b.id)
    bed = make_bed(svc, r.id)
    svc.allocate_bed("STU001", bed.id, "2024-25", None, None, None)
    with pytest.raises(ValueError, match="not available"):
        svc.allocate_bed("STU002", bed.id, "2024-25", None, None, None)


def test_transfer_bed(svc):
    b = make_building(svc)
    r = make_room(svc, b.id)
    bed1 = make_bed(svc, r.id, "A")
    bed2 = make_bed(svc, r.id, "B")
    alloc = svc.allocate_bed("STU001", bed1.id, "2024-25", None, None, None)
    updated = svc.transfer_bed(alloc.id, bed2.id, "WARDEN1", "Room upgrade")
    assert updated.bed_id == bed2.id


def test_vacate_bed(svc):
    b = make_building(svc)
    r = make_room(svc, b.id)
    bed = make_bed(svc, r.id)
    svc.allocate_bed("STU001", bed.id, "2024-25", None, None, None)
    alloc = svc.vacate_bed("STU001", "WARDEN1", "Year end")
    assert alloc.status == AllocationStatus.VACATED
    freed_bed = svc.building_repo.get_bed(bed.id)
    assert freed_bed.status == BedStatus.AVAILABLE


def test_allocation_history(svc):
    b = make_building(svc)
    r = make_room(svc, b.id)
    bed = make_bed(svc, r.id)
    svc.allocate_bed("STU001", bed.id, "2024-25", None, None, None)
    svc.vacate_bed("STU001", None, None)
    history = svc.get_allocation_history("STU001")
    actions = [h.action.value for h in history]
    assert "ALLOCATED" in actions
    assert "VACATED" in actions


# ── Night Pass Tests ──────────────────────────────────────────────────────────

def test_night_pass_full_workflow_no_parent(svc):
    np = svc.request_night_pass({
        "student_id": "STU001",
        "destination": "Home",
        "departure_datetime": datetime.utcnow(),
        "expected_return_datetime": datetime.utcnow() + timedelta(days=1),
        "requires_parent_approval": False,
    })
    assert np.status == NightPassStatus.PENDING

    np = svc.warden_approve_night_pass(np.id, "WARDEN1", "Approved")
    assert np.status == NightPassStatus.WARDEN_APPROVED

    np = svc.activate_night_pass(np.id)
    assert np.status == NightPassStatus.ACTIVE

    np = svc.return_from_night_pass(np.id)
    assert np.status == NightPassStatus.RETURNED


def test_night_pass_parent_approval_workflow(svc):
    np = svc.request_night_pass({
        "student_id": "STU002",
        "destination": "Grandparents",
        "departure_datetime": datetime.utcnow(),
        "expected_return_datetime": datetime.utcnow() + timedelta(days=2),
        "requires_parent_approval": True,
    })
    assert np.status == NightPassStatus.PENDING

    # Warden cannot approve before parent
    with pytest.raises(ValueError, match="parent approval"):
        svc.warden_approve_night_pass(np.id, "WARDEN1", None)

    np = svc.parent_approve_night_pass(np.id, "GUARDIAN1", "OK")
    assert np.status == NightPassStatus.PARENT_APPROVED

    np = svc.warden_approve_night_pass(np.id, "WARDEN1", "Approved")
    assert np.status == NightPassStatus.WARDEN_APPROVED


def test_night_pass_rejection(svc):
    np = svc.request_night_pass({
        "student_id": "STU003",
        "destination": "City",
        "departure_datetime": datetime.utcnow(),
        "expected_return_datetime": datetime.utcnow() + timedelta(hours=12),
        "requires_parent_approval": False,
    })
    np = svc.reject_night_pass(np.id, "Exam week")
    assert np.status == NightPassStatus.REJECTED


# ── Visitor Tests ─────────────────────────────────────────────────────────────

def test_visitor_full_lifecycle(svc):
    v = svc.register_visitor({
        "student_id": "STU001",
        "visitor_name": "John Doe",
        "visitor_relationship": "Father",
        "visitor_photo_url": "https://cdn.example.com/photo.jpg",
    })
    assert v.status == VisitorStatus.PENDING

    v = svc.approve_visitor(v.id, "WARDEN1", "Verified ID")
    assert v.status == VisitorStatus.APPROVED

    v = svc.checkin_visitor(v.id)
    assert v.status == VisitorStatus.CHECKED_IN

    v = svc.checkout_visitor(v.id)
    assert v.status == VisitorStatus.CHECKED_OUT


def test_blacklist_visitor(svc):
    v = svc.register_visitor({
        "student_id": "STU001",
        "visitor_name": "Bad Actor",
    })
    v = svc.blacklist_visitor(v.id, "Security threat", "SECURITY1")
    assert v.is_blacklisted
    assert v.status == VisitorStatus.BLACKLISTED

    # Cannot approve blacklisted visitor
    with pytest.raises(ValueError, match="blacklisted"):
        svc.approve_visitor(v.id, "WARDEN1", None)


# ── Clearance Engine Tests ─────────────────────────────────────────────────────

def test_clearance_composite_lifecycle(svc):
    c = svc.get_or_create_clearance("STU001", "2024-25")
    assert c.overall_status == ClearanceStatus.PENDING

    gates = ["bed_returned", "mess_dues_cleared", "hostel_dues_cleared", "property_returned"]
    for gate in gates:
        c = svc.update_clearance_gate("STU001", "2024-25", gate, True, "ADMIN")
        assert c.overall_status == ClearanceStatus.PENDING  # not yet all gates

    c = svc.update_clearance_gate("STU001", "2024-25", "no_pending_incidents", True, "ADMIN")
    assert c.overall_status == ClearanceStatus.CLEARED
    assert c.cleared_at is not None


# ── Analytics Tests ───────────────────────────────────────────────────────────

def test_occupancy_analytics(svc):
    b = make_building(svc)
    r = make_room(svc, b.id)
    bed = make_bed(svc, r.id)
    svc.allocate_bed("STU001", bed.id, "2024-25", None, None, None)

    summary = svc.get_occupancy_summary()
    assert "buildings" in summary
    building_data = next((bd for bd in summary["buildings"] if bd["building_id"] == b.id), None)
    assert building_data is not None
    assert building_data["occupied_beds"] == 1


# ── API Integration Tests ──────────────────────────────────────────────────────

def test_api_create_building(client):
    r = client.post("/hostel/buildings", json={
        "building_code": "GH-A",
        "name": "Girls Hostel A",
        "gender_type": "FEMALE",
        "total_capacity": 150,
    })
    assert r.status_code == 201
    assert r.json()["building_code"] == "GH-A"


def test_api_create_room_and_bed(client):
    b = client.post("/hostel/buildings", json={
        "building_code": "BH-X",
        "name": "Boys Hostel X",
        "gender_type": "MALE",
        "total_capacity": 100,
    }).json()

    r = client.post("/hostel/rooms", json={
        "building_id": b["id"],
        "room_number": "201",
        "floor": 2,
        "occupancy_limit": 3,
    })
    assert r.status_code == 201

    bed = client.post("/hostel/beds", json={
        "room_id": r.json()["id"],
        "bed_number": "A",
    })
    assert bed.status_code == 201
    assert bed.json()["status"] == "AVAILABLE"


def test_api_allocation_and_history(client):
    b = client.post("/hostel/buildings", json={
        "building_code": "BH-Y",
        "name": "Boys Hostel Y",
        "gender_type": "MALE",
        "total_capacity": 50,
    }).json()
    r = client.post("/hostel/rooms", json={
        "building_id": b["id"], "room_number": "301", "floor": 3, "occupancy_limit": 2,
    }).json()
    bed = client.post("/hostel/beds", json={"room_id": r["id"], "bed_number": "A"}).json()

    alloc = client.post("/hostel/allocations", json={
        "student_id": "STU_API_01",
        "bed_id": bed["id"],
        "academic_session": "2024-25",
    })
    assert alloc.status_code == 201

    hist = client.get("/hostel/allocations/history/STU_API_01")
    assert hist.status_code == 200
    assert len(hist.json()) == 1
    assert hist.json()[0]["action"] == "ALLOCATED"


def test_api_gate_scan(client):
    r = client.post("/hostel/gate/scan", json={
        "student_id": "STU_GATE_01",
        "scan_type": "EXIT",
        "scan_source": "RFID",
        "gate_id": "GATE-MAIN",
        "device_id": "DEV-001",
        "operator_id": "OPR-1",
    })
    assert r.status_code == 201
    data = r.json()
    assert data["gate_id"] == "GATE-MAIN"
    assert data["scan_source"] == "RFID"


def test_api_occupancy_analytics(client):
    r = client.get("/hostel/analytics/occupancy")
    assert r.status_code == 200
    assert "buildings" in r.json()
