from typing import List, Optional, Dict, Any
from datetime import date, datetime, time
from pydantic import BaseModel
from src.shared.domain.enums import (
    VehicleType, VehicleStatus, OwnershipType, PassengerType,
    BoardingStatus, ScanSource,
)


# ── Request Schemas ───────────────────────────────────────────

class VehicleRegisterSchema(BaseModel):
    campus_id: str
    registration_number: str
    vehicle_type: VehicleType = VehicleType.BUS
    seating_capacity: int = 40
    ownership_type: OwnershipType = OwnershipType.OWNED
    chassis_number: Optional[str] = None
    engine_number: Optional[str] = None
    purchase_date: Optional[date] = None
    purchase_cost: Optional[float] = None
    depreciation_class: Optional[str] = None

class MaintenanceTaskSchema(BaseModel):
    task_type: str
    labor_cost: float = 0.0
    parts_cost: float = 0.0
    vendor: Optional[str] = None
    invoice_reference: Optional[str] = None
    next_due_date: Optional[date] = None

class MaintenanceCreateSchema(BaseModel):
    service_date: date
    odometer_reading: float
    service_provider: Optional[str] = None
    notes: Optional[str] = None
    tasks: Optional[List[MaintenanceTaskSchema]] = None

class VehicleDocumentCreateSchema(BaseModel):
    document_type: str
    document_number: str
    valid_from: date
    valid_to: date
    issuer: Optional[str] = None
    file_key: Optional[str] = None

class RouteStopCreateSchema(BaseModel):
    stop_name: str
    sequence_index: int
    latitude: float
    longitude: float
    pickup_time: Optional[time] = None
    dropoff_time: Optional[time] = None
    fare_stage_amount: float = 0.0

class RouteCreateSchema(BaseModel):
    campus_id: str
    route_name: str
    start_location: str
    end_location: str
    stops: List[RouteStopCreateSchema]

class DriverAssignSchema(BaseModel):
    driver_id: str
    driver_name: str
    license_number: str
    contact_number: str
    helper_name: Optional[str] = None
    driving_license_expiry: Optional[date] = None
    medical_certificate_expiry: Optional[date] = None
    police_verification_date: Optional[date] = None

class PassengerAllocateSchema(BaseModel):
    route_id: str
    passenger_id: str
    boarding_stop_id: str
    dropping_stop_id: str
    passenger_type: PassengerType = PassengerType.STUDENT
    seat_number: Optional[str] = None
    monthly_fare: float = 0.0
    emergency_contact: Optional[str] = None

class TelemetryPingSchema(BaseModel):
    latitude: float
    longitude: float
    speed_kmh: float = 0.0
    ignition_on: bool = True

class BoardingScanSchema(BaseModel):
    passenger_id: str
    stop_id: str
    status: BoardingStatus = BoardingStatus.BOARDED
    scan_source: ScanSource = ScanSource.RFID
    scanned_by: Optional[str] = None
    device_id: Optional[str] = None


# ── Response Schemas ──────────────────────────────────────────

class VehicleResponseSchema(BaseModel):
    id: str
    tenant_id: str
    campus_id: str
    registration_number: str
    vehicle_type: VehicleType
    seating_capacity: int
    status: VehicleStatus
    ownership_type: OwnershipType
    model_config = {"from_attributes": True}

class RouteStopResponseSchema(BaseModel):
    id: str
    stop_name: str
    sequence_index: int
    latitude: float
    longitude: float
    fare_stage_amount: float
    model_config = {"from_attributes": True}

class RouteResponseSchema(BaseModel):
    id: str
    tenant_id: str
    campus_id: str
    route_name: str
    start_location: str
    end_location: str
    total_distance_km: float
    estimated_duration_mins: int
    active_version: int
    stops: List[RouteStopResponseSchema] = []
    model_config = {"from_attributes": True}

class PassengerAllocationResponseSchema(BaseModel):
    id: str
    route_id: str
    passenger_id: str
    passenger_type: PassengerType
    boarding_stop_id: str
    dropping_stop_id: str
    seat_number: Optional[str]
    monthly_fare: float
    subscription_status: str
    model_config = {"from_attributes": True}

class TelemetryResponseSchema(BaseModel):
    id: str
    vehicle_id: str
    latitude: float
    longitude: float
    speed_kmh: float
    ignition_on: bool
    ping_timestamp: datetime
    model_config = {"from_attributes": True}

class BoardingLogResponseSchema(BaseModel):
    id: str
    passenger_id: str
    stop_id: str
    status: BoardingStatus
    scan_source: ScanSource
    scanned_at: datetime
    model_config = {"from_attributes": True}
