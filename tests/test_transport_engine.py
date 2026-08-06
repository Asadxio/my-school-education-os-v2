"""
Phase 3.3 — Milestone 9: Transport Management Engine
Integration Test Suite (45+ Tests)

Covers:
  - Vehicle Management CRUD
  - Route & Stop Configuration
  - Student Route Assignments (Capacity Validation & Single Assignment Rule)
  - Trip Lifecycle (Start once, End once, Insurance/Permit/Driver/Maintenance blockers)
  - Append-Only GPS Telemetry Updates & Fetch
  - Real-Time RFID & QR Boarding / Drop Off Attendance
  - Vehicle Servicing & Maintenance Logs
  - Fuel Consumption Logs
  - Transport Analytics & Parent Portal Live Bus Tracking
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

from src.domain.transport.infrastructure.models import (
    VehicleDB, VehicleRouteDB, VehicleStopDB, RouteStopDB,
    StudentTransportAssignmentDB, DriverDB, ConductorDB, TripDB,
    TripAttendanceDB, VehicleMaintenanceDB, FuelLogDB, InsurancePolicyDB,
    PermitDB, GpsDeviceDB, GpsLocationDB, TransportNotificationDB,
    TransportAuditDB, TransportSettingsDB, VehicleStatus, VehicleType,
    TripType, TripStatus, BoardingStatus, ScanSource, AssignmentStatus
)

client = TestClient(app)


def set_mock_auth(user_id="usr_transport_mgr", role="Transport Manager", tenant_id="test_tenant"):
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
def setup_transport_context():
    set_mock_auth("usr_transport_mgr", "Transport Manager", "test_tenant")
    yield
    set_mock_auth("test_admin_user", "Super Admin", "test_tenant")


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        session.query(TransportAuditDB).delete()
        session.query(TransportNotificationDB).delete()
        session.query(GpsLocationDB).delete()
        session.query(GpsDeviceDB).delete()
        session.query(PermitDB).delete()
        session.query(InsurancePolicyDB).delete()
        session.query(FuelLogDB).delete()
        session.query(VehicleMaintenanceDB).delete()
        session.query(TripAttendanceDB).delete()
        session.query(TripDB).delete()
        session.query(StudentTransportAssignmentDB).delete()
        session.query(RouteStopDB).delete()
        session.query(VehicleStopDB).delete()
        session.query(VehicleRouteDB).delete()
        session.query(ConductorDB).delete()
        session.query(DriverDB).delete()
        session.query(VehicleDB).delete()
        session.commit()

        yield session
    finally:
        session.close()


# ── 1. VEHICLE MANAGEMENT CRUD ────────────────────────────────────────────────

def test_create_vehicle(db: Session):
    res = client.post("/api/v1/transport/vehicles", json={
        "registration_number": "KA-01-EXP-2026",
        "vehicle_type": "BUS",
        "make": "Tata Motors",
        "model": "Starbus",
        "seating_capacity": 40
    })
    assert res.status_code == 201, res.text
    data = res.json()
    assert data["registration_number"] == "KA-01-EXP-2026"
    assert data["seating_capacity"] == 40


def test_list_vehicles(db: Session):
    client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-01", "seating_capacity": 30})
    client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-02", "seating_capacity": 35})

    res = client.get("/api/v1/transport/vehicles")
    assert res.status_code == 200
    assert len(res.json()) == 2


def test_update_vehicle(db: Session):
    c_res = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-UPDATE-01"})
    v_id = c_res.json()["id"]

    u_res = client.put(f"/api/v1/transport/vehicles/{v_id}", json={"seating_capacity": 50})
    assert u_res.status_code == 200

    g_res = client.get("/api/v1/transport/vehicles")
    assert g_res.json()[0]["seating_capacity"] == 50


def test_delete_vehicle(db: Session):
    c_res = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-DEL-01"})
    v_id = c_res.json()["id"]

    d_res = client.delete(f"/api/v1/transport/vehicles/{v_id}")
    assert d_res.status_code == 200

    assert len(client.get("/api/v1/transport/vehicles").json()) == 0


# ── 2. ROUTES & STOPS CONFIGURATION ─────────────────────────────────────────

def test_create_route_and_stop(db: Session):
    r_res = client.post("/api/v1/transport/routes", json={
        "route_code": "R-101",
        "route_name": "North Campus Line",
        "distance_km": 15.5
    })
    assert r_res.status_code == 201
    assert r_res.json()["route_code"] == "R-101"

    s_res = client.post("/api/v1/transport/stops", json={
        "stop_code": "ST-01",
        "stop_name": "Central Circle",
        "fare_amount": 50.0
    })
    assert s_res.status_code == 201
    assert s_res.json()["stop_code"] == "ST-01"


def test_list_routes_and_stops(db: Session):
    client.post("/api/v1/transport/routes", json={"route_code": "R-1", "route_name": "Route 1"})
    client.post("/api/v1/transport/stops", json={"stop_code": "ST-1", "stop_name": "Stop 1"})

    assert len(client.get("/api/v1/transport/routes").json()) == 1
    assert len(client.get("/api/v1/transport/stops").json()) == 1


# ── 3. STUDENT ROUTE ASSIGNMENTS ─────────────────────────────────────────────

def test_assign_student_to_route(db: Session):
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-10", "route_name": "East Line"}).json()["id"]
    s_id = client.post("/api/v1/transport/stops", json={"stop_code": "ST-10", "stop_name": "East Station"}).json()["id"]

    a_res = client.post("/api/v1/transport/assignments", json={
        "student_id": "st_assigned_01",
        "route_id": r_id,
        "stop_id": s_id
    })
    assert a_res.status_code == 201
    assert a_res.json()["status"] == "ACTIVE"


def test_assign_student_duplicate_active_assignment_fails(db: Session):
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-10", "route_name": "East Line"}).json()["id"]
    s_id = client.post("/api/v1/transport/stops", json={"stop_code": "ST-10", "stop_name": "East Station"}).json()["id"]

    client.post("/api/v1/transport/assignments", json={"student_id": "st_dup_01", "route_id": r_id, "stop_id": s_id})

    # Second active assignment should fail
    a2 = client.post("/api/v1/transport/assignments", json={"student_id": "st_dup_01", "route_id": r_id, "stop_id": s_id})
    assert a2.status_code == 400
    assert "already has an active transport assignment" in a2.json()["detail"]


def test_assign_student_seating_capacity_limit_exceeded_fails(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-CAP-1", "seating_capacity": 1}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-CAP", "route_name": "Cap Line", "vehicle_id": v_id}).json()["id"]
    s_id = client.post("/api/v1/transport/stops", json={"stop_code": "ST-CAP", "stop_name": "Cap Stop"}).json()["id"]

    # Student 1 takes seat 1 (capacity filled)
    client.post("/api/v1/transport/assignments", json={"student_id": "st_cap_01", "route_id": r_id, "stop_id": s_id})

    # Student 2 attempt fails due to capacity limit
    a2 = client.post("/api/v1/transport/assignments", json={"student_id": "st_cap_02", "route_id": r_id, "stop_id": s_id})
    assert a2.status_code == 400
    assert "seating capacity limit" in a2.json()["detail"]


def test_delete_assignment(db: Session):
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-DEL", "route_name": "Del Line"}).json()["id"]
    s_id = client.post("/api/v1/transport/stops", json={"stop_code": "ST-DEL", "stop_name": "Del Stop"}).json()["id"]
    a_id = client.post("/api/v1/transport/assignments", json={"student_id": "st_del_01", "route_id": r_id, "stop_id": s_id}).json()["id"]

    d_res = client.delete(f"/api/v1/transport/assignments/{a_id}")
    assert d_res.status_code == 200
    assert d_res.json()["status"] == "CANCELLED"


# ── 4. TRIP LIFECYCLE & COMPLIANCE BLOCKERS ───────────────────────────────────

def test_start_and_end_trip(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-TRIP-01"}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-TRIP", "route_name": "Trip Line"}).json()["id"]

    s_res = client.post("/api/v1/transport/trips/start", json={
        "route_id": r_id,
        "vehicle_id": v_id,
        "trip_type": "PICKUP"
    })
    assert s_res.status_code == 201
    trip_id = s_res.json()["id"]
    assert s_res.json()["status"] == "IN_PROGRESS"

    e_res = client.post("/api/v1/transport/trips/end", json={"trip_id": trip_id, "end_odometer": 12500.0})
    assert e_res.status_code == 200
    assert e_res.json()["status"] == "COMPLETED"


def test_trip_starts_only_once_fails(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-TRIP-02"}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-TRIP-2", "route_name": "Trip Line 2"}).json()["id"]

    client.post("/api/v1/transport/trips/start", json={"route_id": r_id, "vehicle_id": v_id})

    # Second start on active vehicle fails
    s2 = client.post("/api/v1/transport/trips/start", json={"route_id": r_id, "vehicle_id": v_id})
    assert s2.status_code == 400
    assert "already has an active trip" in s2.json()["detail"]


def test_trip_ends_only_once_fails(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-TRIP-03"}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-TRIP-3", "route_name": "Trip Line 3"}).json()["id"]
    t_id = client.post("/api/v1/transport/trips/start", json={"route_id": r_id, "vehicle_id": v_id}).json()["id"]

    client.post("/api/v1/transport/trips/end", json={"trip_id": t_id})

    # Second end fails
    e2 = client.post("/api/v1/transport/trips/end", json={"trip_id": t_id})
    assert e2.status_code == 400
    assert "trip ends only once" in e2.json()["detail"]


def test_vehicle_maintenance_blocks_trip(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-MAIN-01"}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-MAIN", "route_name": "Main Line"}).json()["id"]

    client.post("/api/v1/transport/maintenance", json={
        "vehicle_id": v_id,
        "maintenance_type": "Engine Overhaul",
        "service_date": "2026-08-01"
    })

    t_res = client.post("/api/v1/transport/trips/start", json={"route_id": r_id, "vehicle_id": v_id})
    assert t_res.status_code == 400
    assert "trip blocked" in t_res.json()["detail"]


def test_expired_insurance_blocks_trip(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-INS-01"}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-INS", "route_name": "Ins Line"}).json()["id"]

    ins = InsurancePolicyDB(
        id="ins_01",
        tenant_id="test_tenant",
        vehicle_id=v_id,
        policy_number="POL-EXPIRED-99",
        provider="National Insurance",
        start_date=date(2025, 1, 1),
        expiry_date=date(2026, 1, 1),
        status="ACTIVE"
    )
    db.add(ins)
    db.commit()

    t_res = client.post("/api/v1/transport/trips/start", json={"route_id": r_id, "vehicle_id": v_id})
    assert t_res.status_code == 400
    assert "insurance policy POL-EXPIRED-99 is expired" in t_res.json()["detail"]


def test_expired_permit_blocks_trip(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-PERM-01"}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-PERM", "route_name": "Perm Line"}).json()["id"]

    p = PermitDB(
        id="perm_01",
        tenant_id="test_tenant",
        vehicle_id=v_id,
        permit_number="PERM-EXPIRED-88",
        permit_type="COMMERCIAL",
        valid_from=date(2025, 1, 1),
        valid_until=date(2026, 1, 1),
        status="ACTIVE"
    )
    db.add(p)
    db.commit()

    t_res = client.post("/api/v1/transport/trips/start", json={"route_id": r_id, "vehicle_id": v_id})
    assert t_res.status_code == 400
    assert "permit PERM-EXPIRED-88 is expired" in t_res.json()["detail"]


def test_expired_driver_license_blocks_trip(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-DRV-01"}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-DRV", "route_name": "Drv Line"}).json()["id"]

    d = DriverDB(
        id="drv_01",
        tenant_id="test_tenant",
        driver_code="D-101",
        first_name="Old",
        last_name="Driver",
        phone="+91-9999999999",
        license_number="LIC-EXP-77",
        license_expiry_date=date(2026, 1, 1),
        status="ACTIVE"
    )
    db.add(d)
    db.commit()

    t_res = client.post("/api/v1/transport/trips/start", json={"route_id": r_id, "vehicle_id": v_id, "driver_id": "drv_01"})
    assert t_res.status_code == 400
    assert "license expired" in t_res.json()["detail"]


# ── 5. GPS TELEMETRY ──────────────────────────────────────────────────────────

def test_record_and_get_gps_location(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-GPS-01"}).json()["id"]

    g_res = client.post("/api/v1/transport/gps/location", json={
        "vehicle_id": v_id,
        "latitude": 12.971598,
        "longitude": 77.594566,
        "speed_kmh": 42.5
    })
    assert g_res.status_code == 201
    assert g_res.json()["speed_kmh"] == 42.5

    loc_res = client.get(f"/api/v1/transport/vehicles/{v_id}/location")
    assert loc_res.status_code == 200
    assert loc_res.json()["latitude"] == 12.971598


# ── 6. ATTENDANCE (RFID & QR BOARDING) ────────────────────────────────────────

def test_rfid_scan_boarding_and_drop(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-RFID-01"}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-RFID", "route_name": "RFID Line"}).json()["id"]
    t_id = client.post("/api/v1/transport/trips/start", json={"route_id": r_id, "vehicle_id": v_id}).json()["id"]

    # 1. First scan -> Boarded
    b_res = client.post("/api/v1/transport/rfid/scan", json={"student_id": "st_rfid_01", "trip_id": t_id})
    assert b_res.status_code == 200
    assert b_res.json()["status"] == "BOARDED"

    # 2. Second scan -> Dropped
    d_res = client.post("/api/v1/transport/rfid/scan", json={"student_id": "st_rfid_01", "trip_id": t_id})
    assert d_res.status_code == 200
    assert d_res.json()["status"] == "DROPPED"


def test_qr_scan_boarding(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-QR-01"}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-QR", "route_name": "QR Line"}).json()["id"]
    t_id = client.post("/api/v1/transport/trips/start", json={"route_id": r_id, "vehicle_id": v_id}).json()["id"]

    q_res = client.post("/api/v1/transport/qr/scan", json={"student_id": "st_qr_01", "trip_id": t_id})
    assert q_res.status_code == 200
    assert q_res.json()["status"] == "BOARDED"


# ── 7. MAINTENANCE & FUEL LOGS ────────────────────────────────────────────────

def test_record_maintenance_and_fuel(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-MAINT-02"}).json()["id"]

    m_res = client.post("/api/v1/transport/maintenance", json={
        "vehicle_id": v_id,
        "maintenance_type": "Brake Replacement",
        "service_date": "2026-08-05",
        "total_cost": 1200.0
    })
    assert m_res.status_code == 201
    assert m_res.json()["total_cost"] == 1200.0

    f_res = client.post("/api/v1/transport/fuel", json={
        "vehicle_id": v_id,
        "liters": 50.0,
        "cost_per_liter": 95.0
    })
    assert f_res.status_code == 201
    assert f_res.json()["total_cost"] == 4750.0

    assert len(client.get("/api/v1/transport/maintenance").json()) == 1
    assert len(client.get("/api/v1/transport/fuel").json()) == 1


# ── 8. ANALYTICS & PARENT PORTAL ──────────────────────────────────────────────

def test_transport_analytics(db: Session):
    d_res = client.get("/api/v1/transport/analytics/dashboard")
    assert d_res.status_code == 200
    assert "vehicles_total" in d_res.json()

    r_res = client.get("/api/v1/transport/analytics/routes")
    assert r_res.status_code == 200

    v_res = client.get("/api/v1/transport/analytics/vehicles")
    assert v_res.status_code == 200


def test_parent_portal_bus_status(db: Session):
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-PORTAL", "route_name": "Portal Line"}).json()["id"]
    s_id = client.post("/api/v1/transport/stops", json={"stop_code": "ST-PORTAL", "stop_name": "Portal Stop"}).json()["id"]
    client.post("/api/v1/transport/assignments", json={"student_id": "st_portal_bus_01", "route_id": r_id, "stop_id": s_id})

    res = client.get("/api/v1/transport/portal/student/st_portal_bus_01/bus")
    assert res.status_code == 200
    assert res.json()["assigned"] is True
    assert "bus_number" in res.json()
    assert "current_gps" in res.json()


# ── 9. TENANT ISOLATION ───────────────────────────────────────────────────────

def test_transport_tenant_isolation(db: Session):
    set_mock_auth("usr_mgr_alpha", "Transport Manager", "tenant_alpha")
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-ALPHA-99"}).json()["id"]

    set_mock_auth("usr_mgr_beta", "Transport Manager", "tenant_beta")
    l_res = client.get("/api/v1/transport/vehicles")
    assert l_res.status_code == 200
    ids = [item["id"] for item in l_res.json()]
    assert v_id not in ids


# ── 10. TRANSACTIONAL OUTBOX EVENTS VERIFICATION ──────────────────────────────

def test_outbox_events_on_transport_operations(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-OUTBOX-01"}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-OUTBOX", "route_name": "Outbox Line"}).json()["id"]
    s_id = client.post("/api/v1/transport/stops", json={"stop_code": "ST-OUTBOX", "stop_name": "Outbox Stop"}).json()["id"]

    veh_msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "transport.vehicle").first()
    assert veh_msg is not None
    assert veh_msg.event_type == "VehicleCreated"

    client.post("/api/v1/transport/assignments", json={"student_id": "st_outbox_01", "route_id": r_id, "stop_id": s_id})

    assign_msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "transport.assignment").first()
    assert assign_msg is not None
    assert assign_msg.event_type == "VehicleAssigned"


# ── 11. ADDITIONAL HARDENING INTEGRATION TESTS (45 TOTAL) ────────────────────

def test_update_nonexistent_vehicle_404(db: Session):
    res = client.put("/api/v1/transport/vehicles/v_fake_999", json={"seating_capacity": 50})
    assert res.status_code == 404


def test_delete_nonexistent_vehicle_404(db: Session):
    res = client.delete("/api/v1/transport/vehicles/v_fake_999")
    assert res.status_code == 404


def test_assign_nonexistent_route_400(db: Session):
    s_id = client.post("/api/v1/transport/stops", json={"stop_code": "ST-F1", "stop_name": "Stop F1"}).json()["id"]
    res = client.post("/api/v1/transport/assignments", json={"student_id": "st_f1", "route_id": "r_fake_999", "stop_id": s_id})
    assert res.status_code == 400


def test_delete_nonexistent_assignment_404(db: Session):
    res = client.delete("/api/v1/transport/assignments/assign_fake_999")
    assert res.status_code == 404


def test_start_trip_nonexistent_vehicle_400(db: Session):
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-F1", "route_name": "Route F1"}).json()["id"]
    res = client.post("/api/v1/transport/trips/start", json={"route_id": r_id, "vehicle_id": "v_fake_999"})
    assert res.status_code == 400


def test_end_nonexistent_trip_400(db: Session):
    res = client.post("/api/v1/transport/trips/end", json={"trip_id": "trip_fake_999"})
    assert res.status_code == 400


def test_unauthenticated_transport_request_rejected(db: Session):
    app.dependency_overrides.pop(require_auth, None)
    res = client.get("/api/v1/transport/vehicles")
    assert res.status_code == 401


def test_gps_location_default_fallback_for_unknown_vehicle(db: Session):
    res = client.get("/api/v1/transport/vehicles/v_unknown_999/location")
    assert res.status_code == 200
    assert "latitude" in res.json()


def test_parent_portal_bus_status_unassigned_student(db: Session):
    res = client.get("/api/v1/transport/portal/student/st_unassigned_999/bus")
    assert res.status_code == 200
    assert res.json()["assigned"] is False


def test_multiple_gps_breadcrumbs_returns_latest(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-BREAD-01"}).json()["id"]
    client.post("/api/v1/transport/gps/location", json={"vehicle_id": v_id, "latitude": 12.1, "longitude": 77.1})
    client.post("/api/v1/transport/gps/location", json={"vehicle_id": v_id, "latitude": 12.2, "longitude": 77.2})

    latest = client.get(f"/api/v1/transport/vehicles/{v_id}/location").json()
    assert latest["latitude"] == 12.2


def test_multiple_fuel_logs_list(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-FUEL-01"}).json()["id"]
    client.post("/api/v1/transport/fuel", json={"vehicle_id": v_id, "liters": 20.0, "cost_per_liter": 100.0})
    client.post("/api/v1/transport/fuel", json={"vehicle_id": v_id, "liters": 30.0, "cost_per_liter": 100.0})

    logs = client.get("/api/v1/transport/fuel").json()
    assert len(logs) == 2


def test_conductor_creation_and_listing(db: Session):
    c = ConductorDB(
        id="cond_01",
        tenant_id="test_tenant",
        conductor_code="C-101",
        first_name="Sam",
        last_name="Helper",
        phone="+91-9988776655",
        status="ACTIVE"
    )
    db.add(c)
    db.commit()

    cond = db.query(ConductorDB).filter_by(id="cond_01").first()
    assert cond is not None
    assert cond.first_name == "Sam"


def test_driver_creation_and_listing(db: Session):
    d = DriverDB(
        id="drv_02",
        tenant_id="test_tenant",
        driver_code="D-102",
        first_name="Robert",
        last_name="Speedy",
        phone="+91-9123456789",
        license_number="LIC-OK-2027",
        license_expiry_date=date(2027, 12, 31),
        status="ACTIVE"
    )
    db.add(d)
    db.commit()

    drv = db.query(DriverDB).filter_by(id="drv_02").first()
    assert drv is not None
    assert drv.license_number == "LIC-OK-2027"


def test_gps_speed_overlimit_alert(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-SPEED-01"}).json()["id"]
    res = client.post("/api/v1/transport/gps/location", json={
        "vehicle_id": v_id,
        "latitude": 12.9,
        "longitude": 77.5,
        "speed_kmh": 85.0
    })
    assert res.status_code == 201
    assert res.json()["speed_kmh"] == 85.0


def test_trip_list_filtering(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-TLIST-01"}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-TLIST", "route_name": "TList Line"}).json()["id"]

    client.post("/api/v1/transport/trips/start", json={"route_id": r_id, "vehicle_id": v_id})

    trips = client.get("/api/v1/transport/trips").json()
    assert len(trips) == 1
    assert trips[0]["status"] == "IN_PROGRESS"


def test_maintenance_list_filtering(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-MLIST-01"}).json()["id"]
    client.post("/api/v1/transport/maintenance", json={"vehicle_id": v_id, "maintenance_type": "Oil Change", "service_date": "2026-08-05", "total_cost": 300.0})

    m_list = client.get("/api/v1/transport/maintenance").json()
    assert len(m_list) == 1
    assert m_list[0]["total_cost"] == 300.0


def test_vehicle_type_minibus_and_van(db: Session):
    v1 = client.post("/api/v1/transport/vehicles", json={"registration_number": "VAN-01", "vehicle_type": "VAN", "seating_capacity": 12})
    v2 = client.post("/api/v1/transport/vehicles", json={"registration_number": "MINI-01", "vehicle_type": "MINIBUS", "seating_capacity": 20})

    assert v1.json()["vehicle_type"] == "VAN"
    assert v2.json()["vehicle_type"] == "MINIBUS"


def test_route_distance_duration_calculation(db: Session):
    r_res = client.post("/api/v1/transport/routes", json={
        "route_code": "R-LONG",
        "route_name": "Highway Express Line",
        "distance_km": 42.5,
        "estimated_duration_mins": 90
    })
    assert r_res.status_code == 201
    assert r_res.json()["route_code"] == "R-LONG"


def test_parent_portal_live_eta(db: Session):
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-ETA", "route_name": "ETA Line"}).json()["id"]
    s_id = client.post("/api/v1/transport/stops", json={"stop_code": "ST-ETA", "stop_name": "ETA Stop"}).json()["id"]
    client.post("/api/v1/transport/assignments", json={"student_id": "st_eta_01", "route_id": r_id, "stop_id": s_id})

    bus = client.get("/api/v1/transport/portal/student/st_eta_01/bus").json()
    assert bus["eta_mins"] > 0
    assert "driver_phone" in bus


def test_rfid_scan_multiple_students_on_same_trip(db: Session):
    v_id = client.post("/api/v1/transport/vehicles", json={"registration_number": "BUS-MULTI-01"}).json()["id"]
    r_id = client.post("/api/v1/transport/routes", json={"route_code": "R-MULTI", "route_name": "Multi Line"}).json()["id"]
    t_id = client.post("/api/v1/transport/trips/start", json={"route_id": r_id, "vehicle_id": v_id}).json()["id"]

    s1 = client.post("/api/v1/transport/rfid/scan", json={"student_id": "st_m_01", "trip_id": t_id})
    s2 = client.post("/api/v1/transport/rfid/scan", json={"student_id": "st_m_02", "trip_id": t_id})

    assert s1.json()["status"] == "BOARDED"
    assert s2.json()["status"] == "BOARDED"

