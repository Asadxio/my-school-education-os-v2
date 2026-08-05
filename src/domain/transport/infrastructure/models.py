"""
Phase 3.3 — Milestone 9: Transport Management Engine
SQLAlchemy Domain Models (all inheriting BaseEntity for Multi-Tenant RLS, OCC, Soft Delete, Audit)
"""

import uuid
from datetime import datetime, date, UTC
from enum import Enum as PyEnum
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    Date, DateTime, Time, Enum as SQLEnum, ForeignKey, JSON, Text, Numeric
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base, BaseEntity


# ── M9 ENUMS ─────────────────────────────────────────────────────────────────

class VehicleStatus(str, PyEnum):
    ACTIVE = "ACTIVE"
    MAINTENANCE = "MAINTENANCE"
    INACTIVE = "INACTIVE"
    OUT_OF_SERVICE = "OUT_OF_SERVICE"


class VehicleType(str, PyEnum):
    BUS = "BUS"
    MINIBUS = "MINIBUS"
    VAN = "VAN"
    CAR = "CAR"


class TripType(str, PyEnum):
    PICKUP = "PICKUP"
    DROP = "DROP"
    SPECIAL = "SPECIAL"


class TripStatus(str, PyEnum):
    SCHEDULED = "SCHEDULED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class BoardingStatus(str, PyEnum):
    BOARDED = "BOARDED"
    DROPPED = "DROPPED"
    ABSENT = "ABSENT"


class ScanSource(str, PyEnum):
    RFID = "RFID"
    QR = "QR"
    MANUAL = "MANUAL"


class AssignmentStatus(str, PyEnum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    CANCELLED = "CANCELLED"


# ── VEHICLE & FLEET MANAGEMENT ───────────────────────────────────────────────

class VehicleDB(BaseEntity):
    """Fleet vehicle master entity."""
    __tablename__ = "transport_vehicles_v2"

    registration_number = Column(String(50), nullable=False, unique=True, index=True)
    vehicle_type = Column(SQLEnum(VehicleType), default=VehicleType.BUS, nullable=False)
    make = Column(String(100), nullable=True)
    model = Column(String(100), nullable=True)
    seating_capacity = Column(Integer, default=40, nullable=False)
    current_status = Column(SQLEnum(VehicleStatus), default=VehicleStatus.ACTIVE, nullable=False)
    chassis_number = Column(String(100), nullable=True)
    engine_number = Column(String(100), nullable=True)
    purchase_date = Column(Date, nullable=True)
    notes = Column(Text, nullable=True)


class DriverDB(BaseEntity):
    """Transport driver record."""
    __tablename__ = "transport_drivers"

    driver_code = Column(String(50), nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    phone = Column(String(30), nullable=False, index=True)
    license_number = Column(String(50), nullable=False, index=True)
    license_expiry_date = Column(Date, nullable=False)
    status = Column(String(50), default="ACTIVE", nullable=False)


class ConductorDB(BaseEntity):
    """Transport conductor / helper record."""
    __tablename__ = "transport_conductors"

    conductor_code = Column(String(50), nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    phone = Column(String(30), nullable=False)
    employee_id = Column(String(50), nullable=True)
    status = Column(String(50), default="ACTIVE", nullable=False)


# ── ROUTES & STOPS ────────────────────────────────────────────────────────────

class VehicleRouteDB(BaseEntity):
    """Transport route master."""
    __tablename__ = "transport_routes_v2"

    route_code = Column(String(50), nullable=False, index=True)
    route_name = Column(String(200), nullable=False, index=True)
    start_point = Column(String(200), nullable=True)
    end_point = Column(String(200), nullable=True)
    distance_km = Column(Numeric(8, 2), default=0.0, nullable=False)
    estimated_duration_mins = Column(Integer, default=45, nullable=False)
    vehicle_id = Column(String, ForeignKey("transport_vehicles_v2.id"), nullable=True, index=True)
    driver_id = Column(String, ForeignKey("transport_drivers.id"), nullable=True, index=True)
    conductor_id = Column(String, ForeignKey("transport_conductors.id"), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)


class VehicleStopDB(BaseEntity):
    """Transport stop master."""
    __tablename__ = "transport_stops_v2"

    stop_code = Column(String(50), nullable=False, index=True)
    stop_name = Column(String(200), nullable=False, index=True)
    location_lat = Column(Numeric(10, 6), nullable=True)
    location_lng = Column(Numeric(10, 6), nullable=True)
    pickup_time = Column(Time, nullable=True)
    drop_time = Column(Time, nullable=True)
    fare_amount = Column(Numeric(10, 2), default=0.0, nullable=False)


class RouteStopDB(BaseEntity):
    """Junction mapping routes to stops in order sequence."""
    __tablename__ = "transport_route_stops_v2"

    route_id = Column(String, ForeignKey("transport_routes_v2.id"), nullable=False, index=True)
    stop_id = Column(String, ForeignKey("transport_stops_v2.id"), nullable=False, index=True)
    stop_sequence = Column(Integer, default=1, nullable=False)
    estimated_arrival_time = Column(Time, nullable=True)


class StudentTransportAssignmentDB(BaseEntity):
    """Student transport route/stop assignment."""
    __tablename__ = "transport_assignments_v2"

    student_id = Column(String, nullable=False, index=True)
    route_id = Column(String, ForeignKey("transport_routes_v2.id"), nullable=False, index=True)
    stop_id = Column(String, ForeignKey("transport_stops_v2.id"), nullable=False, index=True)
    pickup_stop_id = Column(String, ForeignKey("transport_stops_v2.id"), nullable=True)
    drop_stop_id = Column(String, ForeignKey("transport_stops_v2.id"), nullable=True)
    status = Column(SQLEnum(AssignmentStatus), default=AssignmentStatus.ACTIVE, nullable=False)
    start_date = Column(Date, default=lambda: date.today(), nullable=False)
    end_date = Column(Date, nullable=True)


# ── TRIPS & BOARDING ATTENDANCE ───────────────────────────────────────────────

class TripDB(BaseEntity):
    """Live trip execution instance."""
    __tablename__ = "transport_trips_v2"

    trip_code = Column(String(50), nullable=False, index=True)
    route_id = Column(String, ForeignKey("transport_routes_v2.id"), nullable=False, index=True)
    vehicle_id = Column(String, ForeignKey("transport_vehicles_v2.id"), nullable=False, index=True)
    driver_id = Column(String, ForeignKey("transport_drivers.id"), nullable=True, index=True)
    conductor_id = Column(String, ForeignKey("transport_conductors.id"), nullable=True)
    trip_type = Column(SQLEnum(TripType), default=TripType.PICKUP, nullable=False)
    status = Column(SQLEnum(TripStatus), default=TripStatus.SCHEDULED, nullable=False)
    start_time = Column(DateTime, nullable=True)
    end_time = Column(DateTime, nullable=True)
    start_odometer = Column(Numeric(10, 2), nullable=True)
    end_odometer = Column(Numeric(10, 2), nullable=True)


class TripAttendanceDB(BaseEntity):
    """Real-time student boarding & drop log."""
    __tablename__ = "transport_trip_attendance_v2"

    trip_id = Column(String, ForeignKey("transport_trips_v2.id"), nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    stop_id = Column(String, ForeignKey("transport_stops_v2.id"), nullable=True)
    boarding_time = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    drop_time = Column(DateTime, nullable=True)
    boarding_status = Column(SQLEnum(BoardingStatus), default=BoardingStatus.BOARDED, nullable=False)
    scan_source = Column(SQLEnum(ScanSource), default=ScanSource.RFID, nullable=False)


# ── MAINTENANCE, FUEL, COMPLIANCE ─────────────────────────────────────────────

class VehicleMaintenanceDB(BaseEntity):
    """Vehicle servicing log."""
    __tablename__ = "transport_maintenances_v2"

    vehicle_id = Column(String, ForeignKey("transport_vehicles_v2.id"), nullable=False, index=True)
    maintenance_type = Column(String(100), nullable=False)
    service_date = Column(Date, nullable=False)
    odometer_reading = Column(Numeric(10, 2), default=0.0, nullable=False)
    total_cost = Column(Numeric(12, 2), default=0.0, nullable=False)
    service_provider = Column(String(200), nullable=True)
    status = Column(String(50), default="COMPLETED", nullable=False)
    notes = Column(Text, nullable=True)


class FuelLogDB(BaseEntity):
    """Vehicle fuel refilling log."""
    __tablename__ = "transport_fuel_logs_v2"

    vehicle_id = Column(String, ForeignKey("transport_vehicles_v2.id"), nullable=False, index=True)
    fuel_date = Column(Date, default=lambda: date.today(), nullable=False)
    liters = Column(Numeric(8, 2), nullable=False)
    cost_per_liter = Column(Numeric(8, 2), nullable=False)
    total_cost = Column(Numeric(12, 2), nullable=False)
    odometer_reading = Column(Numeric(10, 2), default=0.0, nullable=False)
    fuel_station = Column(String(200), nullable=True)
    filled_by = Column(String(100), nullable=True)


class InsurancePolicyDB(BaseEntity):
    """Vehicle insurance policy record."""
    __tablename__ = "transport_insurance_policies"

    vehicle_id = Column(String, ForeignKey("transport_vehicles_v2.id"), nullable=False, index=True)
    policy_number = Column(String(100), nullable=False, index=True)
    provider = Column(String(200), nullable=False)
    start_date = Column(Date, nullable=False)
    expiry_date = Column(Date, nullable=False, index=True)
    premium_amount = Column(Numeric(12, 2), default=0.0, nullable=False)
    coverage_amount = Column(Numeric(12, 2), default=0.0, nullable=False)
    status = Column(String(50), default="ACTIVE", nullable=False)


class PermitDB(BaseEntity):
    """Vehicle transport permit compliance record."""
    __tablename__ = "transport_permits"

    vehicle_id = Column(String, ForeignKey("transport_vehicles_v2.id"), nullable=False, index=True)
    permit_number = Column(String(100), nullable=False, index=True)
    permit_type = Column(String(100), nullable=False)
    valid_from = Column(Date, nullable=False)
    valid_until = Column(Date, nullable=False, index=True)
    issuing_authority = Column(String(200), nullable=True)
    status = Column(String(50), default="ACTIVE", nullable=False)


# ── GPS TELEMETRY & NOTIFICATIONS ─────────────────────────────────────────────

class GpsDeviceDB(BaseEntity):
    """GPS tracking device hardware unit."""
    __tablename__ = "transport_gps_devices"

    device_imei = Column(String(100), nullable=False, unique=True, index=True)
    device_model = Column(String(100), nullable=True)
    vehicle_id = Column(String, ForeignKey("transport_vehicles_v2.id"), nullable=True, index=True)
    sim_number = Column(String(50), nullable=True)
    status = Column(String(50), default="ACTIVE", nullable=False)


class GpsLocationDB(BaseEntity):
    """Append-only telemetry log for vehicle GPS locations."""
    __tablename__ = "transport_gps_locations_v2"

    device_id = Column(String, ForeignKey("transport_gps_devices.id"), nullable=True, index=True)
    vehicle_id = Column(String, ForeignKey("transport_vehicles_v2.id"), nullable=False, index=True)
    latitude = Column(Numeric(10, 6), nullable=False)
    longitude = Column(Numeric(10, 6), nullable=False)
    speed_kmh = Column(Numeric(5, 2), default=0.0, nullable=False)
    heading = Column(Numeric(5, 2), default=0.0, nullable=False)
    ignition_on = Column(Boolean, default=True, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False, index=True)


class TransportNotificationDB(BaseEntity):
    """Transport event notifications."""
    __tablename__ = "transport_notifications_v2"

    recipient_id = Column(String, nullable=False, index=True)
    student_id = Column(String, nullable=True, index=True)
    trip_id = Column(String, nullable=True)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    notification_type = Column(String(50), default="INFO", nullable=False)
    is_read = Column(Boolean, default=False, nullable=False)


class TransportAuditDB(BaseEntity):
    """Immutable audit trail for all transport actions."""
    __tablename__ = "transport_audits_v2"

    event_type = Column(String(100), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    entity_name = Column(String(100), nullable=False)
    entity_id = Column(String, nullable=False)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


class TransportSettingsDB(BaseEntity):
    """Tenant transport domain settings."""
    __tablename__ = "transport_settings_v2"

    speed_limit_kmh = Column(Numeric(5, 2), default=60.0, nullable=False)
    near_stop_radius_meters = Column(Integer, default=500, nullable=False)
    enable_parent_notifications = Column(Boolean, default=True, nullable=False)
    require_rfid_boarding = Column(Boolean, default=True, nullable=False)
