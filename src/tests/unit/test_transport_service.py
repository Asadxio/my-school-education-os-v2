import pytest
from datetime import date, datetime
from src.domain.transport.application.services import TransportService
from src.shared.domain.enums import (
    VehicleType, VehicleStatus, OwnershipType, PassengerType,
    BoardingStatus, ScanSource,
)
from src.shared.auth.tenant import TenantContext


TENANT_ID = "tenant_test"
CAMPUS_ID = "campus_01"


@pytest.fixture(autouse=True)
def set_tenant_context():
    """Set TenantContext for unit tests so global ORM event filter scopes queries correctly."""
    token = TenantContext.set_tenant_id(TENANT_ID)
    yield
    TenantContext.reset_tenant_id(token)


def test_fleet_registration_maintenance_and_documents(db_session):
    service = TransportService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    # 1. Register Vehicle (with asset lifecycle metadata — CTO #1)
    v = service.register_vehicle(
        tenant_id=tenant_id, campus_id=campus_id,
        registration_number="KA-01-BUS-9901", vehicle_type=VehicleType.BUS,
        seating_capacity=50, ownership_type=OwnershipType.OWNED,
        chassis_number="CHASSIS-9901", engine_number="ENGINE-9901",
        purchase_date=date(2025, 6, 1), purchase_cost=3500000.0,
        depreciation_class="HEAVY_VEHICLE",
    )
    assert v.id is not None
    assert v.registration_number == "KA-01-BUS-9901"
    assert v.chassis_number == "CHASSIS-9901"

    # 2. Log Vehicle Maintenance (with line-item tasks — CTO #2)
    maint = service.log_maintenance(
        tenant_id=tenant_id, vehicle_id=v.id, service_date=date(2026, 7, 1),
        odometer_reading=15000.0, service_provider="Tata Motors Care",
        notes="Scheduled 15,000 km servicing",
        tasks=[
            {"task_type": "ENGINE_OIL_CHANGE", "labor_cost": 1500.0, "parts_cost": 4500.0},
            {"task_type": "BRAKE_PAD_REPLACEMENT", "labor_cost": 2000.0, "parts_cost": 6000.0},
        ],
    )
    assert maint.id is not None
    assert maint.total_cost == 14000.0  # (1500+4500) + (2000+6000)
    assert len(maint.tasks) == 2

    # 3. Upload Compliance Documents (CTO #11)
    doc = service.upload_vehicle_document(
        tenant_id=tenant_id, vehicle_id=v.id, document_type="INSURANCE",
        document_number="INS-POLICY-2026", valid_from=date(2026, 1, 1),
        valid_to=date(2027, 1, 1), issuer="HDFC ERGO",
    )
    assert doc.id is not None
    assert doc.document_type == "INSURANCE"


def test_routes_stops_immutable_versioning_and_driver_assign(db_session):
    service = TransportService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    v = service.register_vehicle(tenant_id, campus_id, "KA-01-BUS-9902")

    # 1. Create Route with Stops (and immutable RouteVersionModel — CTO #4)
    route = service.create_route(
        tenant_id=tenant_id, campus_id=campus_id,
        route_name="Route 101 - North Campus",
        start_location="Central Station", end_location="North Campus Gate 1",
        stops=[
            {"stop_name": "Stop 1 - Central Circle", "sequence_index": 1, "latitude": 12.971, "longitude": 77.594, "fare_stage_amount": 500.0},
            {"stop_name": "Stop 2 - Market Road", "sequence_index": 2, "latitude": 12.981, "longitude": 77.604, "fare_stage_amount": 750.0},
            {"stop_name": "Stop 3 - Campus Gate", "sequence_index": 3, "latitude": 12.991, "longitude": 77.614, "fare_stage_amount": 1000.0},
        ],
    )
    assert route.id is not None
    assert route.total_distance_km > 0.0
    assert len(route.stops) == 3
    assert len(route.versions) == 1
    assert route.versions[0].version == 1

    # 2. Assign Driver (with compliance tracking — CTO #10)
    driver_alloc = service.assign_driver(
        tenant_id=tenant_id, vehicle_id=v.id, driver_id="DRV-01",
        driver_name="Rajesh Kumar", license_number="DL-KA-2020-00123",
        contact_number="+91-9876543210", helper_name="Suresh",
        driving_license_expiry=date(2028, 5, 10),
        medical_certificate_expiry=date(2027, 2, 1),
        police_verification_date=date(2025, 12, 1),
    )
    assert driver_alloc.id is not None
    assert driver_alloc.driver_name == "Rajesh Kumar"


def test_passenger_seat_allocation_telemetry_boarding_and_analytics(db_session):
    service = TransportService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    v = service.register_vehicle(tenant_id, campus_id, "KA-01-BUS-9903", seating_capacity=40)
    route = service.create_route(
        tenant_id, campus_id, "Route 102", "South Station", "South Campus Gate",
        [{"stop_name": "Stop A", "sequence_index": 1, "latitude": 12.90, "longitude": 77.50}],
    )
    stop_id = route.stops[0].id

    # 1. Allocate Passenger Seat (CTO #5)
    pass_alloc = service.allocate_passenger(
        tenant_id=tenant_id, route_id=route.id, passenger_id="STU-PASS-100",
        boarding_stop_id=stop_id, dropping_stop_id=stop_id,
        passenger_type=PassengerType.STUDENT, seat_number="Seat-12A",
        monthly_fare=1500.0, emergency_contact="+91-9999988888",
    )
    assert pass_alloc.id is not None
    assert pass_alloc.seat_number == "Seat-12A"

    # 2. Ingest GPS Telemetry Ping (CTO #3)
    telem = service.ingest_telemetry(
        tenant_id=tenant_id, vehicle_id=v.id,
        raw_payload={"latitude": 12.901, "longitude": 77.501, "speed_kmh": 42.5, "ignition_on": True},
    )
    assert telem.id is not None
    assert telem.speed_kmh == 42.5

    # 3. Log Audit-Grade Bus Boarding Scan (CTO #6)
    scan = service.log_boarding_scan(
        tenant_id=tenant_id, passenger_id="STU-PASS-100", stop_id=stop_id,
        status=BoardingStatus.BOARDED, scan_source=ScanSource.RFID,
        scanned_by="DRIVER-DEVICE-01", device_id="DEV-SCAN-101",
    )
    assert scan.id is not None
    assert scan.scan_source == ScanSource.RFID

    # 4. Check Transport Clearance (CTO #9)
    clearance_active = service.check_clearance("STU-PASS-100", tenant_id)
    assert clearance_active["is_cleared"] is False  # Active subscription blocks clearance

    # 5. Transport Analytics Verification (CTO #7)
    analytics = service.get_analytics(tenant_id, campus_id)
    assert analytics["total_vehicles"] >= 1
    assert analytics["total_subscribed_passengers"] >= 1
