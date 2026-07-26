from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from src.domain.transport.application.services import TransportService
from src.domain.transport.presentation.schemas import (
    VehicleRegisterSchema, VehicleResponseSchema,
    MaintenanceCreateSchema, VehicleDocumentCreateSchema,
    RouteCreateSchema, RouteResponseSchema,
    DriverAssignSchema, PassengerAllocateSchema, PassengerAllocationResponseSchema,
    TelemetryPingSchema, TelemetryResponseSchema,
    BoardingScanSchema, BoardingLogResponseSchema,
)
from src.shared.domain.enums import VehicleStatus, BoardingStatus
from src.shared.events.outbox import SessionLocal

router = APIRouter(prefix="/api/v1/transport", tags=["Transport Management Engine"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ════════════════════════════════════════════════════════════
# 1. Fleet & Maintenance Management (CTO #1, #2, #11)
# ════════════════════════════════════════════════════════════

@router.post("/vehicles", response_model=VehicleResponseSchema, status_code=status.HTTP_201_CREATED)
def register_vehicle(
    req: VehicleRegisterSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    return svc.register_vehicle(
        tenant_id=tenant_id, campus_id=req.campus_id,
        registration_number=req.registration_number, vehicle_type=req.vehicle_type,
        seating_capacity=req.seating_capacity, ownership_type=req.ownership_type,
        chassis_number=req.chassis_number, engine_number=req.engine_number,
        purchase_date=req.purchase_date, purchase_cost=req.purchase_cost,
        depreciation_class=req.depreciation_class,
    )


@router.get("/vehicles", response_model=List[VehicleResponseSchema])
def list_fleet(
    campus_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    return svc.fleet_repo.list_fleet(tenant_id, campus_id)


@router.get("/vehicles/{vehicle_id}", response_model=VehicleResponseSchema)
def get_vehicle(
    vehicle_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    vehicle = svc.fleet_repo.get_vehicle_by_id(vehicle_id, tenant_id)
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    return vehicle


@router.post("/vehicles/{vehicle_id}/maintenance", status_code=status.HTTP_201_CREATED)
def log_maintenance(
    vehicle_id: str,
    req: MaintenanceCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    tasks_dicts = [t.model_dump() for t in req.tasks] if req.tasks else None
    maint = svc.log_maintenance(
        tenant_id, vehicle_id, req.service_date, req.odometer_reading,
        req.service_provider, req.notes, tasks_dicts
    )
    return {"id": maint.id, "total_cost": maint.total_cost, "task_count": len(maint.tasks)}


@router.post("/vehicles/{vehicle_id}/documents", status_code=status.HTTP_201_CREATED)
def upload_vehicle_document(
    vehicle_id: str,
    req: VehicleDocumentCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    doc = svc.upload_vehicle_document(
        tenant_id, vehicle_id, req.document_type, req.document_number,
        req.valid_from, req.valid_to, req.issuer, req.file_key
    )
    return {"id": doc.id, "document_type": doc.document_type, "valid_to": str(doc.valid_to)}


# ════════════════════════════════════════════════════════════
# 2. Routes & Stops (CTO #4)
# ════════════════════════════════════════════════════════════

@router.post("/routes", response_model=RouteResponseSchema, status_code=status.HTTP_201_CREATED)
def create_route(
    req: RouteCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    stops_dicts = [s.model_dump() for s in req.stops]
    return svc.create_route(
        tenant_id, req.campus_id, req.route_name, req.start_location, req.end_location, stops_dicts
    )


@router.get("/routes", response_model=List[RouteResponseSchema])
def list_routes(
    campus_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    return svc.route_repo.list_routes(tenant_id, campus_id)


@router.get("/routes/{route_id}", response_model=RouteResponseSchema)
def get_route(
    route_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    route = svc.route_repo.get_route_by_id(route_id, tenant_id)
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    return route


# ════════════════════════════════════════════════════════════
# 3. Driver & Passenger Allocations (CTO #5, #10)
# ════════════════════════════════════════════════════════════

@router.post("/vehicles/{vehicle_id}/drivers", status_code=status.HTTP_201_CREATED)
def assign_driver(
    vehicle_id: str,
    req: DriverAssignSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    alloc = svc.assign_driver(
        tenant_id=tenant_id, vehicle_id=vehicle_id, driver_id=req.driver_id,
        driver_name=req.driver_name, license_number=req.license_number,
        contact_number=req.contact_number, helper_name=req.helper_name,
        driving_license_expiry=req.driving_license_expiry,
        medical_certificate_expiry=req.medical_certificate_expiry,
        police_verification_date=req.police_verification_date,
    )
    return {"id": alloc.id, "driver_name": alloc.driver_name, "license_number": alloc.license_number}


@router.post("/allocations/passenger", response_model=PassengerAllocationResponseSchema,
             status_code=status.HTTP_201_CREATED)
def allocate_passenger(
    req: PassengerAllocateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    return svc.allocate_passenger(
        tenant_id=tenant_id, route_id=req.route_id, passenger_id=req.passenger_id,
        boarding_stop_id=req.boarding_stop_id, dropping_stop_id=req.dropping_stop_id,
        passenger_type=req.passenger_type, seat_number=req.seat_number,
        monthly_fare=req.monthly_fare, emergency_contact=req.emergency_contact,
    )


# ════════════════════════════════════════════════════════════
# 4. Live GPS Telemetry & Boarding Telemetry (CTO #3, #6)
# ════════════════════════════════════════════════════════════

@router.post("/vehicles/{vehicle_id}/telemetry", response_model=TelemetryResponseSchema,
             status_code=status.HTTP_201_CREATED)
def ingest_telemetry(
    vehicle_id: str,
    req: TelemetryPingSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    return svc.ingest_telemetry(tenant_id, vehicle_id, req.model_dump())


@router.get("/vehicles/{vehicle_id}/telemetry/latest", response_model=TelemetryResponseSchema)
def get_latest_telemetry(
    vehicle_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    telem = svc.telemetry_repo.get_latest_telemetry(vehicle_id, tenant_id)
    if not telem:
        raise HTTPException(status_code=404, detail="No telemetry pings found for vehicle")
    return telem


@router.post("/boarding/scan", response_model=BoardingLogResponseSchema, status_code=status.HTTP_201_CREATED)
def log_boarding_scan(
    req: BoardingScanSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    return svc.log_boarding_scan(
        tenant_id=tenant_id, passenger_id=req.passenger_id, stop_id=req.stop_id,
        status=req.status, scan_source=req.scan_source,
        scanned_by=req.scanned_by, device_id=req.device_id,
    )


# ════════════════════════════════════════════════════════════
# 5. Clearance & Analytics (CTO #7, #9)
# ════════════════════════════════════════════════════════════

@router.get("/clearance/{passenger_id}")
def check_transport_clearance(
    passenger_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    return svc.check_clearance(passenger_id, tenant_id)


@router.get("/analytics")
def get_transport_analytics(
    campus_id: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    svc = TransportService(db)
    return svc.get_analytics(tenant_id, campus_id)
