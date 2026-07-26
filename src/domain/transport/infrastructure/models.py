import uuid
from datetime import datetime, date
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    Date, DateTime, Time, Enum as SQLEnum, ForeignKey, JSON, Text,
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base
from src.shared.domain.enums import (
    VehicleType, VehicleStatus, OwnershipType, PassengerType,
    BoardingStatus, ScanSource,
)


# ─────────────────────────────────────────────────────────────
# 1. VehicleModel (CTO #1 — asset lifecycle metadata)
# ─────────────────────────────────────────────────────────────
class VehicleModel(Base):
    """Fleet vehicle master record."""
    __tablename__ = "transport_vehicles"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=False, index=True)
    registration_number = Column(String, nullable=False, unique=True, index=True)  # e.g. KA-01-AB-1234
    vehicle_type = Column(SQLEnum(VehicleType), nullable=False, default=VehicleType.BUS)
    seating_capacity = Column(Integer, nullable=False, default=40)
    status = Column(SQLEnum(VehicleStatus), nullable=False, default=VehicleStatus.ACTIVE)
    ownership_type = Column(SQLEnum(OwnershipType), nullable=False, default=OwnershipType.OWNED)  # CTO #1
    chassis_number = Column(String, nullable=True)                              # CTO #1
    engine_number = Column(String, nullable=True)                               # CTO #1
    purchase_date = Column(Date, nullable=True)                                 # CTO #1
    purchase_cost = Column(Float, nullable=True)                                # CTO #1
    depreciation_class = Column(String, nullable=True)                          # CTO #1
    registration_expiry = Column(Date, nullable=True)
    fitness_expiry = Column(Date, nullable=True)
    insurance_expiry = Column(Date, nullable=True)

    maintenances = relationship("VehicleMaintenanceModel", back_populates="vehicle",
                                cascade="all, delete-orphan", lazy="select")
    documents = relationship("VehicleDocumentModel", back_populates="vehicle",
                             cascade="all, delete-orphan", lazy="select")
    driver_allocations = relationship("DriverAllocationModel", back_populates="vehicle",
                                      cascade="all, delete-orphan", lazy="select")
    telemetries = relationship("VehicleTelemetryModel", back_populates="vehicle",
                               cascade="all, delete-orphan", lazy="select")


# ─────────────────────────────────────────────────────────────
# 2. Maintenance Models (CTO #2 — normalized maintenance ledger)
# ─────────────────────────────────────────────────────────────
class VehicleMaintenanceModel(Base):
    """Maintenance log header for vehicle servicing."""
    __tablename__ = "transport_maintenance_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    vehicle_id = Column(String, ForeignKey("transport_vehicles.id"), nullable=False, index=True)
    service_date = Column(Date, nullable=False)
    odometer_reading = Column(Float, nullable=False)
    total_cost = Column(Float, nullable=False, default=0.0)
    service_provider = Column(String, nullable=True)
    notes = Column(Text, nullable=True)

    vehicle = relationship("VehicleModel", back_populates="maintenances")
    tasks = relationship("VehicleMaintenanceTaskModel", back_populates="maintenance",
                          cascade="all, delete-orphan", lazy="joined")


class VehicleMaintenanceTaskModel(Base):
    """Normalized line-item maintenance task (CTO #2)."""
    __tablename__ = "transport_maintenance_tasks"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    maintenance_id = Column(String, ForeignKey("transport_maintenance_logs.id"), nullable=False, index=True)
    task_type = Column(String, nullable=False)      # OIL_CHANGE, TIRE_ROTATION, BRAKE_INSPECTION
    labor_cost = Column(Float, nullable=False, default=0.0)
    parts_cost = Column(Float, nullable=False, default=0.0)
    vendor = Column(String, nullable=True)
    invoice_reference = Column(String, nullable=True)
    next_due_date = Column(Date, nullable=True)

    maintenance = relationship("VehicleMaintenanceModel", back_populates="tasks")


# ─────────────────────────────────────────────────────────────
# 3. VehicleDocumentModel (CTO #11 — document tracking)
# ─────────────────────────────────────────────────────────────
class VehicleDocumentModel(Base):
    """Vehicle legal & compliance documents (Insurance, Permit, Fitness, Pollution) (CTO #11)."""
    __tablename__ = "transport_documents"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    vehicle_id = Column(String, ForeignKey("transport_vehicles.id"), nullable=False, index=True)
    document_type = Column(String, nullable=False)   # INSURANCE, PERMIT, FITNESS, POLLUTION
    document_number = Column(String, nullable=False)
    issuer = Column(String, nullable=True)
    valid_from = Column(Date, nullable=False)
    valid_to = Column(Date, nullable=False)
    file_key = Column(String, nullable=True)

    vehicle = relationship("VehicleModel", back_populates="documents")


# ─────────────────────────────────────────────────────────────
# 4. Route & Versioning Models (CTO #4 — immutable route versioning)
# ─────────────────────────────────────────────────────────────
class TransportRouteModel(Base):
    """Route master record."""
    __tablename__ = "transport_routes"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=False, index=True)
    route_name = Column(String, nullable=False, index=True)
    start_location = Column(String, nullable=False)
    end_location = Column(String, nullable=False)
    total_distance_km = Column(Float, nullable=False, default=0.0)
    estimated_duration_mins = Column(Integer, nullable=False, default=30)
    active_version = Column(Integer, nullable=False, default=1)

    stops = relationship("RouteStopModel", back_populates="route",
                         cascade="all, delete-orphan", lazy="joined")
    versions = relationship("RouteVersionModel", back_populates="route",
                            cascade="all, delete-orphan", lazy="select")
    allocations = relationship("TransportAllocationModel", back_populates="route",
                              cascade="all, delete-orphan", lazy="select")


class RouteStopModel(Base):
    """Ordered stop along a route with GPS coordinates & timings."""
    __tablename__ = "transport_stops"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    route_id = Column(String, ForeignKey("transport_routes.id"), nullable=False, index=True)
    stop_name = Column(String, nullable=False)
    sequence_index = Column(Integer, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    pickup_time = Column(Time, nullable=True)
    dropoff_time = Column(Time, nullable=True)
    fare_stage_amount = Column(Float, nullable=False, default=0.0)

    route = relationship("TransportRouteModel", back_populates="stops")


class RouteVersionModel(Base):
    """Immutable route version record (CTO #4)."""
    __tablename__ = "transport_route_versions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    route_id = Column(String, ForeignKey("transport_routes.id"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    route_snapshot = Column(JSON, nullable=False)  # JSON snapshot of route & stops
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    route = relationship("TransportRouteModel", back_populates="versions")


# ─────────────────────────────────────────────────────────────
# 5. DriverAllocationModel (CTO #10 — driver compliance)
# ─────────────────────────────────────────────────────────────
class DriverAllocationModel(Base):
    """Driver and helper route assignments with compliance tracking (CTO #10)."""
    __tablename__ = "transport_driver_allocations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    vehicle_id = Column(String, ForeignKey("transport_vehicles.id"), nullable=False, index=True)
    driver_id = Column(String, nullable=False, index=True)
    driver_name = Column(String, nullable=False)
    helper_name = Column(String, nullable=True)
    license_number = Column(String, nullable=False)
    driving_license_expiry = Column(Date, nullable=True)                        # CTO #10
    medical_certificate_expiry = Column(Date, nullable=True)                    # CTO #10
    police_verification_date = Column(Date, nullable=True)                      # CTO #10
    employment_status = Column(String, nullable=False, default="ACTIVE")        # CTO #10
    contact_number = Column(String, nullable=False)

    vehicle = relationship("VehicleModel", back_populates="driver_allocations")


# ─────────────────────────────────────────────────────────────
# 6. TransportAllocationModel (CTO #5 — passenger seat allocation)
# ─────────────────────────────────────────────────────────────
class TransportAllocationModel(Base):
    """Student and staff transport passenger subscriptions & seat assignments (CTO #5)."""
    __tablename__ = "transport_passenger_allocations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    route_id = Column(String, ForeignKey("transport_routes.id"), nullable=False, index=True)
    passenger_id = Column(String, nullable=False, index=True)       # Student ID / Staff ID
    passenger_type = Column(SQLEnum(PassengerType), nullable=False, default=PassengerType.STUDENT)
    boarding_stop_id = Column(String, nullable=False)               # CTO #5
    dropping_stop_id = Column(String, nullable=False)               # CTO #5
    seat_number = Column(String, nullable=True)
    pickup_sequence = Column(Integer, nullable=True)                 # CTO #5
    emergency_contact = Column(String, nullable=True)                # CTO #5
    monthly_fare = Column(Float, nullable=False, default=0.0)
    subscription_status = Column(String, nullable=False, default="ACTIVE")

    route = relationship("TransportRouteModel", back_populates="allocations")


# ─────────────────────────────────────────────────────────────
# 7. VehicleTelemetryModel & 8. TransportBoardingLogModel (CTO #6)
# ─────────────────────────────────────────────────────────────
class VehicleTelemetryModel(Base):
    """Live GPS position telemetry ping."""
    __tablename__ = "transport_telemetry"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    vehicle_id = Column(String, ForeignKey("transport_vehicles.id"), nullable=False, index=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    speed_kmh = Column(Float, nullable=False, default=0.0)
    ignition_on = Column(Boolean, nullable=False, default=True)
    heading_deg = Column(Float, nullable=True)
    ping_timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)

    vehicle = relationship("VehicleModel", back_populates="telemetries")


class TransportBoardingLogModel(Base):
    """Audit-grade passenger bus boarding/deboarding logs (CTO #6)."""
    __tablename__ = "transport_boarding_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    passenger_id = Column(String, nullable=False, index=True)
    stop_id = Column(String, nullable=False, index=True)
    status = Column(SQLEnum(BoardingStatus), nullable=False, default=BoardingStatus.BOARDED)
    scan_source = Column(SQLEnum(ScanSource), nullable=False, default=ScanSource.RFID)  # CTO #6
    scanned_by = Column(String, nullable=True)                                            # CTO #6
    device_id = Column(String, nullable=True)                                             # CTO #6
    scanned_at = Column(DateTime, default=datetime.utcnow, nullable=False)


# ─────────────────────────────────────────────────────────────
# 9. TransportAuditModel (CTO #14)
# ─────────────────────────────────────────────────────────────
class TransportAuditModel(Base):
    """Immutable audit log for all transport events."""
    __tablename__ = "transport_audits"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    event_type = Column(String, nullable=False)        # VEHICLE_ADDED, ROUTE_PUBLISHED, BOARDING_LOGGED
    user_id = Column(String, nullable=False)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
