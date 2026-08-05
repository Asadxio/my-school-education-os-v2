"""
Phase 3.3 — Milestone 9: Transport Management Engine
REST API Router (/api/v1/transport)

RBAC Protected:
  - Super Admin, Admin, Transport Manager, Principal, Driver, Teacher, Parent, Student
Tenant Resolution:
  - Exclusively resolved via TenantContext / JWT claims (never accepted from request body)
"""

from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.unit_of_work import UnitOfWork

from src.domain.transport.application.transport_service import (
    VehicleService, RouteService, StopService, AssignmentService,
    TripService, GpsService, AttendanceService, MaintenanceService,
    FuelService, AnalyticsService, ParentPortalService
)

router = APIRouter(prefix="/api/v1/transport", tags=["Transport Management Engine V1"])


def get_uow() -> UnitOfWork:
    return UnitOfWork()


def get_current_claims(claims: dict = Depends(require_auth)) -> dict:
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    if tenant_id:
        TenantContext.set_tenant_id(tenant_id)
    user_id = claims.get("sub") or claims.get("user_id") or UserContext.get_user_id()
    if user_id:
        UserContext.set_user_id(user_id)
    return claims


# ── SCHEMAS ───────────────────────────────────────────────────────────────────

class CreateVehicleRequest(BaseModel):
    registration_number: str
    vehicle_type: str = "BUS"
    make: Optional[str] = None
    model: Optional[str] = None
    seating_capacity: int = 40
    chassis_number: Optional[str] = None
    engine_number: Optional[str] = None
    purchase_date: Optional[date] = None


class CreateRouteRequest(BaseModel):
    route_code: str
    route_name: str
    start_point: Optional[str] = None
    end_point: Optional[str] = None
    distance_km: float = 0.0
    estimated_duration_mins: int = 45
    vehicle_id: Optional[str] = None
    driver_id: Optional[str] = None
    conductor_id: Optional[str] = None


class CreateStopRequest(BaseModel):
    stop_code: str
    stop_name: str
    location_lat: Optional[float] = None
    location_lng: Optional[float] = None
    fare_amount: float = 0.0


class AssignStudentRequest(BaseModel):
    student_id: str
    route_id: str
    stop_id: str


class StartTripRequest(BaseModel):
    route_id: str
    vehicle_id: str
    driver_id: Optional[str] = None
    trip_type: str = "PICKUP"


class EndTripRequest(BaseModel):
    trip_id: str
    end_odometer: Optional[float] = None


class RecordGpsLocationRequest(BaseModel):
    vehicle_id: str
    latitude: float
    longitude: float
    speed_kmh: float = 0.0
    heading: float = 0.0
    ignition_on: bool = True


class RfidScanRequest(BaseModel):
    student_id: str
    trip_id: str
    stop_id: Optional[str] = None


class QrScanRequest(BaseModel):
    student_id: str
    trip_id: str
    stop_id: Optional[str] = None


class RecordMaintenanceRequest(BaseModel):
    vehicle_id: str
    maintenance_type: str
    service_date: date
    odometer_reading: float = 0.0
    total_cost: float = 0.0
    service_provider: Optional[str] = None


class RecordFuelRequest(BaseModel):
    vehicle_id: str
    liters: float
    cost_per_liter: float
    odometer_reading: float = 0.0
    fuel_station: Optional[str] = None


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

# 1. VEHICLES

@router.post("/vehicles", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: CreateVehicleRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager", "Principal"]))
):
    svc = VehicleService(uow)
    return svc.create_vehicle(
        registration_number=payload.registration_number,
        vehicle_type=payload.vehicle_type,
        make=payload.make,
        model=payload.model,
        seating_capacity=payload.seating_capacity,
        chassis_number=payload.chassis_number,
        engine_number=payload.engine_number,
        purchase_date=payload.purchase_date
    )


@router.get("/vehicles", response_model=List[dict])
def list_vehicles(
    status_filter: Optional[str] = Query(None, alias="status"),
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = VehicleService(uow)
    return svc.list_vehicles(status_filter)


@router.put("/vehicles/{id}", response_model=dict)
def update_vehicle(
    id: str,
    payload: dict,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager"]))
):
    svc = VehicleService(uow)
    try:
        return svc.update_vehicle(id, payload)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/vehicles/{id}", response_model=dict)
def delete_vehicle(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager"]))
):
    svc = VehicleService(uow)
    try:
        return svc.delete_vehicle(id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# 2. ROUTES & STOPS

@router.post("/routes", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_route(
    payload: CreateRouteRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager"]))
):
    svc = RouteService(uow)
    return svc.create_route(
        route_code=payload.route_code,
        route_name=payload.route_name,
        start_point=payload.start_point,
        end_point=payload.end_point,
        distance_km=payload.distance_km,
        estimated_duration_mins=payload.estimated_duration_mins,
        vehicle_id=payload.vehicle_id,
        driver_id=payload.driver_id,
        conductor_id=payload.conductor_id
    )


@router.get("/routes", response_model=List[dict])
def list_routes(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = RouteService(uow)
    return svc.list_routes()


@router.post("/stops", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_stop(
    payload: CreateStopRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager"]))
):
    svc = StopService(uow)
    return svc.create_stop(
        stop_code=payload.stop_code,
        stop_name=payload.stop_name,
        location_lat=payload.location_lat,
        location_lng=payload.location_lng,
        fare_amount=payload.fare_amount
    )


@router.get("/stops", response_model=List[dict])
def list_stops(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = StopService(uow)
    return svc.list_stops()


# 3. STUDENT ROUTE ASSIGNMENTS

@router.post("/assignments", response_model=dict, status_code=status.HTTP_201_CREATED)
def assign_student(
    payload: AssignStudentRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager"]))
):
    svc = AssignmentService(uow)
    try:
        return svc.assign_student(
            student_id=payload.student_id,
            route_id=payload.route_id,
            stop_id=payload.stop_id
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/assignments/{id}", response_model=dict)
def delete_assignment(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager"]))
):
    svc = AssignmentService(uow)
    try:
        return svc.delete_assignment(id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# 4. TRIPS

@router.post("/trips/start", response_model=dict, status_code=status.HTTP_201_CREATED)
def start_trip(
    payload: StartTripRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager", "Driver"]))
):
    svc = TripService(uow)
    try:
        return svc.start_trip(
            route_id=payload.route_id,
            vehicle_id=payload.vehicle_id,
            driver_id=payload.driver_id,
            trip_type=payload.trip_type
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/trips/end", response_model=dict)
def end_trip(
    payload: EndTripRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager", "Driver"]))
):
    svc = TripService(uow)
    try:
        return svc.end_trip(
            trip_id=payload.trip_id,
            end_odometer=payload.end_odometer
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/trips", response_model=List[dict])
def list_trips(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = TripService(uow)
    return svc.list_trips()


# 5. GPS TELEMETRY

@router.post("/gps/location", response_model=dict, status_code=status.HTTP_201_CREATED)
def record_gps_location(
    payload: RecordGpsLocationRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = GpsService(uow)
    return svc.record_location(
        vehicle_id=payload.vehicle_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        speed_kmh=payload.speed_kmh,
        heading=payload.heading,
        ignition_on=payload.ignition_on
    )


@router.get("/vehicles/{id}/location", response_model=dict)
def get_vehicle_location(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = GpsService(uow)
    return svc.get_vehicle_location(id)


# 6. ATTENDANCE (RFID / QR)

@router.post("/rfid/scan", response_model=dict)
def scan_rfid(
    payload: RfidScanRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = AttendanceService(uow)
    return svc.scan_rfid(
        student_id=payload.student_id,
        trip_id=payload.trip_id,
        stop_id=payload.stop_id
    )


@router.post("/qr/scan", response_model=dict)
def scan_qr(
    payload: QrScanRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = AttendanceService(uow)
    return svc.scan_qr(
        student_id=payload.student_id,
        trip_id=payload.trip_id,
        stop_id=payload.stop_id
    )


# 7. MAINTENANCE & FUEL

@router.post("/maintenance", response_model=dict, status_code=status.HTTP_201_CREATED)
def record_maintenance(
    payload: RecordMaintenanceRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager"]))
):
    svc = MaintenanceService(uow)
    return svc.record_maintenance(
        vehicle_id=payload.vehicle_id,
        maintenance_type=payload.maintenance_type,
        service_date=payload.service_date,
        odometer_reading=payload.odometer_reading,
        total_cost=payload.total_cost,
        service_provider=payload.service_provider
    )


@router.get("/maintenance", response_model=List[dict])
def list_maintenances(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = MaintenanceService(uow)
    return svc.list_maintenances()


@router.post("/fuel", response_model=dict, status_code=status.HTTP_201_CREATED)
def record_fuel(
    payload: RecordFuelRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager", "Driver"]))
):
    svc = FuelService(uow)
    return svc.record_fuel(
        vehicle_id=payload.vehicle_id,
        liters=payload.liters,
        cost_per_liter=payload.cost_per_liter,
        odometer_reading=payload.odometer_reading,
        fuel_station=payload.fuel_station
    )


@router.get("/fuel", response_model=List[dict])
def list_fuel(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = FuelService(uow)
    return svc.list_fuel_logs()


# 8. ANALYTICS

@router.get("/analytics/dashboard", response_model=dict)
def get_analytics_dashboard(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager", "Principal"]))
):
    svc = AnalyticsService(uow)
    return svc.get_dashboard_analytics()


@router.get("/analytics/routes", response_model=dict)
def get_analytics_routes(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager", "Principal"]))
):
    svc = AnalyticsService(uow)
    return svc.get_routes_analytics()


@router.get("/analytics/vehicles", response_model=dict)
def get_analytics_vehicles(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Transport Manager", "Principal"]))
):
    svc = AnalyticsService(uow)
    return svc.get_vehicles_analytics()


# 9. PARENT PORTAL BUS STATUS

@router.get("/portal/student/{id}/bus", response_model=dict)
def get_parent_portal_bus_status(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ParentPortalService(uow)
    return svc.get_student_bus_status(id)
