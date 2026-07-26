import pytest
from datetime import date
from fastapi.testclient import TestClient
from src.main import app

from src.domain.transport.presentation.api import get_db
from src.shared.auth.tenant import TenantContext

client = TestClient(app)
TENANT_ID = "tenant_test"


def test_api_transport_full_workflow(db_session):
    token = TenantContext.set_tenant_id(TENANT_ID)

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        tenant_qs = f"?tenant_id={TENANT_ID}"

        # 1. Register Fleet Vehicle
        v_payload = {
            "campus_id": "campus_01",
            "registration_number": "KA-05-BUS-1122",
            "vehicle_type": "BUS",
            "seating_capacity": 45,
            "ownership_type": "OWNED",
            "chassis_number": "CH-1122",
            "engine_number": "ENG-1122",
        }
        r = client.post(f"/api/v1/transport/vehicles{tenant_qs}", json=v_payload)
        assert r.status_code == 201
        vehicle = r.json()
        vehicle_id = vehicle["id"]

        # List Fleet Vehicles
        r = client.get(f"/api/v1/transport/vehicles{tenant_qs}&campus_id=campus_01")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        # Get Vehicle details
        r = client.get(f"/api/v1/transport/vehicles/{vehicle_id}{tenant_qs}")
        assert r.status_code == 200

        # Log Maintenance
        maint_payload = {
            "service_date": "2026-07-01",
            "odometer_reading": 20000.0,
            "service_provider": "City Auto Services",
            "notes": "Full service",
            "tasks": [
                {"task_type": "OIL_CHANGE", "labor_cost": 1000.0, "parts_cost": 3000.0}
            ],
        }
        r = client.post(f"/api/v1/transport/vehicles/{vehicle_id}/maintenance{tenant_qs}", json=maint_payload)
        assert r.status_code == 201
        assert r.json()["total_cost"] == 4000.0

        # Upload Vehicle Document
        doc_payload = {
            "document_type": "PERMIT",
            "document_number": "PERMIT-2026-99",
            "valid_from": "2026-01-01",
            "valid_to": "2027-01-01",
            "issuer": "RTO Bangalore",
        }
        r = client.post(f"/api/v1/transport/vehicles/{vehicle_id}/documents{tenant_qs}", json=doc_payload)
        assert r.status_code == 201

        # 2. Create Route with Stops
        route_payload = {
            "campus_id": "campus_01",
            "route_name": "API Route 201",
            "start_location": "East Station",
            "end_location": "Main Campus",
            "stops": [
                {"stop_name": "Stop 1", "sequence_index": 1, "latitude": 12.95, "longitude": 77.55, "fare_stage_amount": 600.0},
                {"stop_name": "Stop 2", "sequence_index": 2, "latitude": 12.96, "longitude": 77.56, "fare_stage_amount": 800.0},
            ],
        }
        r = client.post(f"/api/v1/transport/routes{tenant_qs}", json=route_payload)
        assert r.status_code == 201
        route = r.json()
        route_id = route["id"]
        stop1_id = route["stops"][0]["id"]
        stop2_id = route["stops"][1]["id"]

        # List Routes
        r = client.get(f"/api/v1/transport/routes{tenant_qs}&campus_id=campus_01")
        assert r.status_code == 200
        assert len(r.json()) >= 1

        # Get Route details
        r = client.get(f"/api/v1/transport/routes/{route_id}{tenant_qs}")
        assert r.status_code == 200

        # 3. Assign Driver
        drv_payload = {
            "driver_id": "DRV-API-01",
            "driver_name": "Suresh Babu",
            "license_number": "DL-API-9988",
            "contact_number": "+91-9876500000",
        }
        r = client.post(f"/api/v1/transport/vehicles/{vehicle_id}/drivers{tenant_qs}", json=drv_payload)
        assert r.status_code == 201

        # Allocate Passenger
        pass_payload = {
            "route_id": route_id,
            "passenger_id": "STU-API-PASS-1",
            "boarding_stop_id": stop1_id,
            "dropping_stop_id": stop2_id,
            "passenger_type": "STUDENT",
            "seat_number": "Seat-05",
            "monthly_fare": 1400.0,
        }
        r = client.post(f"/api/v1/transport/allocations/passenger{tenant_qs}", json=pass_payload)
        assert r.status_code == 201
        assert r.json()["seat_number"] == "Seat-05"

        # 4. GPS Telemetry Ping & Latest Telemetry
        telem_payload = {
            "latitude": 12.955,
            "longitude": 77.555,
            "speed_kmh": 38.0,
            "ignition_on": True,
        }
        r = client.post(f"/api/v1/transport/vehicles/{vehicle_id}/telemetry{tenant_qs}", json=telem_payload)
        assert r.status_code == 201

        r = client.get(f"/api/v1/transport/vehicles/{vehicle_id}/telemetry/latest{tenant_qs}")
        assert r.status_code == 200
        assert r.json()["speed_kmh"] == 38.0

        # 5. Log Boarding Scan
        board_payload = {
            "passenger_id": "STU-API-PASS-1",
            "stop_id": stop1_id,
            "status": "BOARDED",
            "scan_source": "RFID",
            "scanned_by": "DRIVER-API-01",
            "device_id": "DEV-001",
        }
        r = client.post(f"/api/v1/transport/boarding/scan{tenant_qs}", json=board_payload)
        assert r.status_code == 201
        assert r.json()["scan_source"] == "RFID"

        # 6. Clearance & Analytics
        r = client.get(f"/api/v1/transport/clearance/STU-API-PASS-1{tenant_qs}")
        assert r.status_code == 200
        assert r.json()["is_cleared"] is False

        r = client.get(f"/api/v1/transport/analytics{tenant_qs}&campus_id=campus_01")
        assert r.status_code == 200
        assert r.json()["total_vehicles"] >= 1
    finally:
        app.dependency_overrides.clear()
        TenantContext.reset_tenant_id(token)
