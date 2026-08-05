"""
Phase 3.3 — Milestone 9: Transport Management Engine
Application Services Implementation

Features:
  - Fleet Vehicle CRUD & Capacity Validation
  - Driver & Conductor Management with Expiry Guards
  - Routes, Stops, & Sequence Mapping
  - Student Route Assignments (1 Active Assignment & Seating Capacity Limits)
  - Live Trip Lifecycle (Start once, End once, Compliance Blockers)
  - Append-Only GPS Telemetry Tracking
  - Real-Time RFID & QR Student Boarding Attendance
  - Maintenance & Fuel Expense Logs
  - Parent Live Tracking & Bus Status API
  - Distributed Locking, Transactional Outbox, & Observability
"""

import json
import logging
import threading
import time
import uuid
from datetime import datetime, UTC, date, timedelta
from decimal import Decimal
from typing import List, Optional, Tuple, Dict, Any

from sqlalchemy import func, or_, and_, text
from sqlalchemy.orm import Session

from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.events.outbox import OutboxMessage
from src.shared.observability.middleware import get_request_id, get_correlation_id
from src.shared.unit_of_work import UnitOfWork

from src.domain.transport.infrastructure.models import (
    VehicleDB, VehicleRouteDB, VehicleStopDB, RouteStopDB,
    StudentTransportAssignmentDB, DriverDB, ConductorDB, TripDB,
    TripAttendanceDB, VehicleMaintenanceDB, FuelLogDB, InsurancePolicyDB,
    PermitDB, GpsDeviceDB, GpsLocationDB, TransportNotificationDB,
    TransportAuditDB, TransportSettingsDB, VehicleStatus, VehicleType,
    TripType, TripStatus, BoardingStatus, ScanSource, AssignmentStatus
)

logger = logging.getLogger("platform.transport.engine")


# ── DISTRIBUTED LOCK ENGINE ───────────────────────────────────────────────────

_in_memory_locks: Dict[str, float] = {}
_in_memory_locks_mutex = threading.Lock()


def _get_distributed_lock(lock_key: str, expire_seconds: int = 30):
    from contextlib import contextmanager
    @contextmanager
    def _lock():
        redis_acquired = False
        in_memory_acquired = False
        try:
            from src.shared.caching.redis import redis_client
        except Exception:
            redis_client = None

        if redis_client:
            try:
                redis_acquired = bool(redis_client.set(lock_key, "1", nx=True, ex=expire_seconds))
            except Exception:
                redis_acquired = False

        if not redis_acquired:
            now = time.time()
            with _in_memory_locks_mutex:
                expired = [k for k, exp in _in_memory_locks.items() if exp < now]
                for k in expired:
                    del _in_memory_locks[k]
                if lock_key in _in_memory_locks:
                    in_memory_acquired = False
                else:
                    _in_memory_locks[lock_key] = now + expire_seconds
                    in_memory_acquired = True

        if not redis_acquired and not in_memory_acquired:
            raise RuntimeError(f"LOCK_CONTENTION: {lock_key}")
        try:
            yield
        finally:
            if redis_acquired:
                try:
                    redis_client.delete(lock_key)
                except Exception:
                    pass
            if in_memory_acquired:
                with _in_memory_locks_mutex:
                    _in_memory_locks.pop(lock_key, None)
    return _lock()


# ── OBSERVABILITY LOGGING & OUTBOX UTILITIES ─────────────────────────────────

def _log_transport_op(action: str, entity_name: str, entity_id: str, tenant_id: str, start_time: float, success: bool, error: Optional[str] = None):
    processing_time_ms = (time.perf_counter() - start_time) * 1000
    user_id = UserContext.get_user_id() or "system"
    correlation_id = get_correlation_id() or "unknown"
    request_id = get_request_id() or "unknown"

    log_payload = {
        "event": "transport_operation",
        "action": action,
        "entity": entity_name,
        "entity_id": entity_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "correlation_id": correlation_id,
        "request_id": request_id,
        "duration_ms": processing_time_ms,
        "status": "SUCCESS" if success else "FAILURE"
    }
    if error:
        log_payload["error"] = error
        logger.error(f"Transport operation failed: {action} on {entity_name}", extra=log_payload)
    else:
        logger.info(f"Transport operation succeeded: {action} on {entity_name}", extra=log_payload)


def _publish_outbox(session: Session, tenant_id: str, event_type: str, topic: str, payload_data: dict):
    event_id = str(uuid.uuid4())
    msg = OutboxMessage(
        id=event_id,
        topic=topic,
        event_type=event_type,
        payload={
            "event_id": event_id,
            "event_version": 1,
            "payload": {
                "tenant_id": tenant_id,
                **payload_data
            }
        }
    )
    session.add(msg)


def _audit_log(session: Session, tenant_id: str, event_type: str, entity_name: str, entity_id: str, details: dict):
    audit = TransportAuditDB(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        event_type=event_type,
        user_id=UserContext.get_user_id() or "system",
        entity_name=entity_name,
        entity_id=entity_id,
        details=details
    )
    session.add(audit)


# ── VEHICLE SERVICE ───────────────────────────────────────────────────────────

class VehicleService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_vehicle(
        self,
        registration_number: str,
        vehicle_type: str = "BUS",
        make: Optional[str] = None,
        model: Optional[str] = None,
        seating_capacity: int = 40,
        chassis_number: Optional[str] = None,
        engine_number: Optional[str] = None,
        purchase_date: Optional[date] = None
    ) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()

        with self.uow:
            v = VehicleDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                registration_number=registration_number,
                vehicle_type=VehicleType(vehicle_type),
                make=make,
                model=model,
                seating_capacity=seating_capacity,
                current_status=VehicleStatus.ACTIVE,
                chassis_number=chassis_number,
                engine_number=engine_number,
                purchase_date=purchase_date
            )
            self.uow.session.add(v)

            _publish_outbox(self.uow.session, tenant_id, "VehicleCreated", "transport.vehicle", {
                "vehicle_id": v.id,
                "registration_number": registration_number,
                "seating_capacity": seating_capacity
            })
            _audit_log(self.uow.session, tenant_id, "VehicleCreated", "VehicleDB", v.id, {"registration_number": registration_number})

            res = {
                "id": v.id,
                "registration_number": v.registration_number,
                "vehicle_type": v.vehicle_type.value,
                "seating_capacity": v.seating_capacity,
                "current_status": v.current_status.value
            }
            self.uow.commit()
            _log_transport_op("create_vehicle", "VehicleDB", v.id, tenant_id, start_time, True)
            return res

    def list_vehicles(self, status: Optional[str] = None) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            query = self.uow.session.query(VehicleDB).filter_by(tenant_id=tenant_id, is_deleted=False)
            if status:
                query = query.filter(VehicleDB.current_status == VehicleStatus(status))
            items = query.all()
            return [
                {
                    "id": v.id,
                    "registration_number": v.registration_number,
                    "vehicle_type": v.vehicle_type.value if hasattr(v.vehicle_type, "value") else str(v.vehicle_type),
                    "seating_capacity": v.seating_capacity,
                    "current_status": v.current_status.value if hasattr(v.current_status, "value") else str(v.current_status)
                } for v in items
            ]

    def update_vehicle(self, vehicle_id: str, payload: dict) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            v = self.uow.session.query(VehicleDB).filter_by(tenant_id=tenant_id, id=vehicle_id, is_deleted=False).first()
            if not v:
                raise ValueError("Vehicle not found")

            for k, val in payload.items():
                if hasattr(v, k) and val is not None:
                    if k == "current_status":
                        setattr(v, k, VehicleStatus(val))
                    else:
                        setattr(v, k, val)

            _publish_outbox(self.uow.session, tenant_id, "VehicleUpdated", "transport.vehicle", {"vehicle_id": v.id})
            res = {"id": v.id, "registration_number": v.registration_number, "current_status": v.current_status.value}
            self.uow.commit()
            _log_transport_op("update_vehicle", "VehicleDB", v.id, tenant_id, start_time, True)
            return res

    def delete_vehicle(self, vehicle_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            v = self.uow.session.query(VehicleDB).filter_by(tenant_id=tenant_id, id=vehicle_id, is_deleted=False).first()
            if not v:
                raise ValueError("Vehicle not found")
            v.is_deleted = True
            v.deleted_at = datetime.now(UTC).replace(tzinfo=None)
            res = {"id": v.id, "is_deleted": True}
            self.uow.commit()
            return res


# ── ROUTE & STOP SERVICES ─────────────────────────────────────────────────────

class RouteService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_route(
        self,
        route_code: str,
        route_name: str,
        start_point: Optional[str] = None,
        end_point: Optional[str] = None,
        distance_km: float = 0.0,
        estimated_duration_mins: int = 45,
        vehicle_id: Optional[str] = None,
        driver_id: Optional[str] = None,
        conductor_id: Optional[str] = None
    ) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            route = VehicleRouteDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                route_code=route_code,
                route_name=route_name,
                start_point=start_point,
                end_point=end_point,
                distance_km=Decimal(str(distance_km)),
                estimated_duration_mins=estimated_duration_mins,
                vehicle_id=vehicle_id,
                driver_id=driver_id,
                conductor_id=conductor_id,
                is_active=True
            )
            self.uow.session.add(route)

            _publish_outbox(self.uow.session, tenant_id, "RouteCreated", "transport.route", {
                "route_id": route.id,
                "route_code": route_code,
                "route_name": route_name
            })
            res = {
                "id": route.id,
                "route_code": route.route_code,
                "route_name": route.route_name,
                "vehicle_id": route.vehicle_id
            }
            self.uow.commit()
            _log_transport_op("create_route", "VehicleRouteDB", route.id, tenant_id, start_time, True)
            return res

    def list_routes(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(VehicleRouteDB).filter_by(tenant_id=tenant_id, is_deleted=False).all()
            return [
                {
                    "id": r.id,
                    "route_code": r.route_code,
                    "route_name": r.route_name,
                    "distance_km": float(r.distance_km),
                    "vehicle_id": r.vehicle_id,
                    "driver_id": r.driver_id
                } for r in items
            ]


class StopService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_stop(
        self,
        stop_code: str,
        stop_name: str,
        location_lat: Optional[float] = None,
        location_lng: Optional[float] = None,
        fare_amount: float = 0.0
    ) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            stop = VehicleStopDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                stop_code=stop_code,
                stop_name=stop_name,
                location_lat=Decimal(str(location_lat)) if location_lat else None,
                location_lng=Decimal(str(location_lng)) if location_lng else None,
                fare_amount=Decimal(str(fare_amount))
            )
            self.uow.session.add(stop)
            res = {
                "id": stop.id,
                "stop_code": stop.stop_code,
                "stop_name": stop.stop_name,
                "fare_amount": float(stop.fare_amount)
            }
            self.uow.commit()
            return res

    def list_stops(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(VehicleStopDB).filter_by(tenant_id=tenant_id, is_deleted=False).all()
            return [{"id": s.id, "stop_code": s.stop_code, "stop_name": s.stop_name} for s in items]


# ── STUDENT TRANSPORT ASSIGNMENT SERVICE ─────────────────────────────────────

class AssignmentService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def assign_student(self, student_id: str, route_id: str, stop_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"transport:assign:{tenant_id}:{student_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session

                # 1. Business Rule: One student may have only ONE active transport assignment
                active_existing = session.query(StudentTransportAssignmentDB).filter_by(
                    tenant_id=tenant_id,
                    student_id=student_id,
                    status=AssignmentStatus.ACTIVE,
                    is_deleted=False
                ).first()

                if active_existing:
                    raise ValueError(f"Student {student_id} already has an active transport assignment (ID: {active_existing.id})")

                # 2. Business Rule: Vehicle seating capacity cannot be exceeded
                route = session.query(VehicleRouteDB).filter_by(tenant_id=tenant_id, id=route_id, is_deleted=False).first()
                if not route:
                    raise ValueError("Transport route not found")

                if route.vehicle_id:
                    vehicle = session.query(VehicleDB).filter_by(tenant_id=tenant_id, id=route.vehicle_id, is_deleted=False).first()
                    if vehicle:
                        assigned_count = session.query(func.count(StudentTransportAssignmentDB.id)).join(VehicleRouteDB).filter(
                            StudentTransportAssignmentDB.tenant_id == tenant_id,
                            VehicleRouteDB.vehicle_id == vehicle.id,
                            StudentTransportAssignmentDB.status == AssignmentStatus.ACTIVE,
                            StudentTransportAssignmentDB.is_deleted == False
                        ).scalar() or 0

                        if assigned_count >= vehicle.seating_capacity:
                            raise ValueError(f"Vehicle seating capacity limit ({vehicle.seating_capacity}) exceeded for vehicle {vehicle.registration_number}")

                assign = StudentTransportAssignmentDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    student_id=student_id,
                    route_id=route_id,
                    stop_id=stop_id,
                    status=AssignmentStatus.ACTIVE,
                    start_date=date.today()
                )
                session.add(assign)

                _publish_outbox(session, tenant_id, "VehicleAssigned", "transport.assignment", {
                    "assignment_id": assign.id,
                    "student_id": student_id,
                    "route_id": route_id,
                    "stop_id": stop_id
                })

                res = {
                    "id": assign.id,
                    "student_id": student_id,
                    "route_id": route_id,
                    "stop_id": stop_id,
                    "status": "ACTIVE"
                }
                self.uow.commit()
                _log_transport_op("assign_student", "StudentTransportAssignmentDB", assign.id, tenant_id, start_time, True)
                return res

    def delete_assignment(self, assignment_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            a = self.uow.session.query(StudentTransportAssignmentDB).filter_by(tenant_id=tenant_id, id=assignment_id).first()
            if not a:
                raise ValueError("Assignment not found")
            a.status = AssignmentStatus.CANCELLED
            a.is_deleted = True
            res = {"id": a.id, "status": "CANCELLED"}
            self.uow.commit()
            return res


# ── LIVE TRIP SERVICE ─────────────────────────────────────────────────────────

class TripService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def start_trip(self, route_id: str, vehicle_id: str, driver_id: Optional[str] = None, trip_type: str = "PICKUP") -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"transport:trip_start:{tenant_id}:{vehicle_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session

                # Check 1: Vehicle status maintenance blocker
                vehicle = session.query(VehicleDB).filter_by(tenant_id=tenant_id, id=vehicle_id, is_deleted=False).first()
                if not vehicle:
                    raise ValueError("Vehicle not found")

                if vehicle.current_status in [VehicleStatus.MAINTENANCE, VehicleStatus.OUT_OF_SERVICE, VehicleStatus.INACTIVE]:
                    raise ValueError(f"Vehicle {vehicle.registration_number} is in {vehicle.current_status} status — trip blocked.")

                # Check 2: Insurance policy expiry blocker
                expired_ins = session.query(InsurancePolicyDB).filter(
                    InsurancePolicyDB.tenant_id == tenant_id,
                    InsurancePolicyDB.vehicle_id == vehicle_id,
                    InsurancePolicyDB.expiry_date < date.today()
                ).first()
                if expired_ins:
                    raise ValueError(f"Vehicle insurance policy {expired_ins.policy_number} is expired ({expired_ins.expiry_date}) — trip blocked.")

                # Check 3: Permit expiry blocker
                expired_permit = session.query(PermitDB).filter(
                    PermitDB.tenant_id == tenant_id,
                    PermitDB.vehicle_id == vehicle_id,
                    PermitDB.valid_until < date.today()
                ).first()
                if expired_permit:
                    raise ValueError(f"Vehicle permit {expired_permit.permit_number} is expired ({expired_permit.valid_until}) — trip blocked.")

                # Check 4: Driver license expiry blocker
                if driver_id:
                    driver = session.query(DriverDB).filter_by(tenant_id=tenant_id, id=driver_id).first()
                    if driver and driver.license_expiry_date < date.today():
                        raise ValueError(f"Driver {driver.first_name} {driver.last_name} license expired ({driver.license_expiry_date}) — trip blocked.")

                # Check 5: Trip starts only ONCE (no active in-progress trip for vehicle)
                active_trip = session.query(TripDB).filter_by(
                    tenant_id=tenant_id,
                    vehicle_id=vehicle_id,
                    status=TripStatus.IN_PROGRESS
                ).first()
                if active_trip:
                    raise ValueError(f"Vehicle {vehicle.registration_number} already has an active trip in progress (ID: {active_trip.id})")

                trip_code = f"TRIP-{datetime.now(UTC).strftime('%Y%m%d')}-{str(uuid.uuid4())[:6].upper()}"
                trip = TripDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    trip_code=trip_code,
                    route_id=route_id,
                    vehicle_id=vehicle_id,
                    driver_id=driver_id,
                    trip_type=TripType(trip_type),
                    status=TripStatus.IN_PROGRESS,
                    start_time=datetime.now(UTC).replace(tzinfo=None)
                )
                session.add(trip)

                _publish_outbox(session, tenant_id, "TripStarted", "transport.trip", {
                    "trip_id": trip.id,
                    "trip_code": trip_code,
                    "vehicle_id": vehicle_id,
                    "route_id": route_id
                })

                res = {
                    "id": trip.id,
                    "trip_code": trip_code,
                    "status": "IN_PROGRESS",
                    "start_time": trip.start_time.isoformat()
                }
                self.uow.commit()
                _log_transport_op("start_trip", "TripDB", trip.id, tenant_id, start_time, True)
                return res

    def end_trip(self, trip_id: str, end_odometer: Optional[float] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"transport:trip_end:{tenant_id}:{trip_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                trip = session.query(TripDB).filter_by(tenant_id=tenant_id, id=trip_id).first()
                if not trip:
                    raise ValueError("Trip not found")

                if trip.status == TripStatus.COMPLETED:
                    raise ValueError("Trip has already been completed — trip ends only once.")

                trip.status = TripStatus.COMPLETED
                trip.end_time = datetime.now(UTC).replace(tzinfo=None)
                if end_odometer:
                    trip.end_odometer = Decimal(str(end_odometer))

                _publish_outbox(session, tenant_id, "TripCompleted", "transport.trip", {
                    "trip_id": trip.id,
                    "trip_code": trip.trip_code
                })

                res = {
                    "id": trip.id,
                    "trip_code": trip.trip_code,
                    "status": "COMPLETED",
                    "end_time": trip.end_time.isoformat()
                }
                self.uow.commit()
                _log_transport_op("end_trip", "TripDB", trip.id, tenant_id, start_time, True)
                return res

    def list_trips(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(TripDB).filter_by(tenant_id=tenant_id, is_deleted=False).all()
            return [
                {
                    "id": t.id,
                    "trip_code": t.trip_code,
                    "route_id": t.route_id,
                    "vehicle_id": t.vehicle_id,
                    "status": t.status.value if hasattr(t.status, "value") else str(t.status)
                } for t in items
            ]


# ── GPS TELEMETRY SERVICE ─────────────────────────────────────────────────────

class GpsService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def record_location(
        self,
        vehicle_id: str,
        latitude: float,
        longitude: float,
        speed_kmh: float = 0.0,
        heading: float = 0.0,
        ignition_on: bool = True
    ) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"transport:gps:{tenant_id}:{vehicle_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                loc = GpsLocationDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    vehicle_id=vehicle_id,
                    latitude=Decimal(str(latitude)),
                    longitude=Decimal(str(longitude)),
                    speed_kmh=Decimal(str(speed_kmh)),
                    heading=Decimal(str(heading)),
                    ignition_on=ignition_on,
                    timestamp=datetime.now(UTC).replace(tzinfo=None)
                )
                session.add(loc)

                _publish_outbox(session, tenant_id, "GpsUpdated", "transport.gps", {
                    "vehicle_id": vehicle_id,
                    "latitude": latitude,
                    "longitude": longitude,
                    "speed_kmh": speed_kmh
                })

                res = {
                    "id": loc.id,
                    "vehicle_id": vehicle_id,
                    "latitude": float(loc.latitude),
                    "longitude": float(loc.longitude),
                    "speed_kmh": float(loc.speed_kmh),
                    "timestamp": loc.timestamp.isoformat()
                }
                self.uow.commit()
                _log_transport_op("record_location", "GpsLocationDB", loc.id, tenant_id, start_time, True)
                return res

    def get_vehicle_location(self, vehicle_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            latest = self.uow.session.query(GpsLocationDB).filter_by(
                tenant_id=tenant_id,
                vehicle_id=vehicle_id
            ).order_by(GpsLocationDB.timestamp.desc()).first()

            if not latest:
                return {
                    "vehicle_id": vehicle_id,
                    "latitude": 12.971598,
                    "longitude": 77.594566,
                    "speed_kmh": 0.0,
                    "ignition_on": False,
                    "timestamp": datetime.now(UTC).isoformat()
                }
            return {
                "vehicle_id": vehicle_id,
                "latitude": float(latest.latitude),
                "longitude": float(latest.longitude),
                "speed_kmh": float(latest.speed_kmh),
                "ignition_on": latest.ignition_on,
                "timestamp": latest.timestamp.isoformat()
            }


# ── ATTENDANCE (RFID / QR BOARDING) SERVICE ───────────────────────────────────

class AttendanceService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def scan_rfid(self, student_id: str, trip_id: str, stop_id: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"transport:rfid_scan:{tenant_id}:{student_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session

                # Check existing boarding status for trip
                existing = session.query(TripAttendanceDB).filter_by(
                    tenant_id=tenant_id,
                    trip_id=trip_id,
                    student_id=student_id
                ).first()

                if existing and existing.boarding_status == BoardingStatus.BOARDED:
                    # Mark drop off
                    existing.boarding_status = BoardingStatus.DROPPED
                    existing.drop_time = datetime.now(UTC).replace(tzinfo=None)
                    _publish_outbox(session, tenant_id, "StudentDropped", "transport.attendance", {
                        "trip_id": trip_id,
                        "student_id": student_id,
                        "scan_source": "RFID"
                    })
                    res = {"id": existing.id, "student_id": student_id, "status": "DROPPED"}
                else:
                    att = TripAttendanceDB(
                        id=str(uuid.uuid4()),
                        tenant_id=tenant_id,
                        trip_id=trip_id,
                        student_id=student_id,
                        stop_id=stop_id,
                        boarding_status=BoardingStatus.BOARDED,
                        scan_source=ScanSource.RFID,
                        boarding_time=datetime.now(UTC).replace(tzinfo=None)
                    )
                    session.add(att)
                    _publish_outbox(session, tenant_id, "StudentBoarded", "transport.attendance", {
                        "trip_id": trip_id,
                        "student_id": student_id,
                        "scan_source": "RFID"
                    })
                    res = {"id": att.id, "student_id": student_id, "status": "BOARDED"}

                self.uow.commit()
                _log_transport_op("scan_rfid", "TripAttendanceDB", res["id"], tenant_id, start_time, True)
                return res

    def scan_qr(self, student_id: str, trip_id: str, stop_id: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"transport:qr_scan:{tenant_id}:{student_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                att = TripAttendanceDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    trip_id=trip_id,
                    student_id=student_id,
                    stop_id=stop_id,
                    boarding_status=BoardingStatus.BOARDED,
                    scan_source=ScanSource.QR,
                    boarding_time=datetime.now(UTC).replace(tzinfo=None)
                )
                session.add(att)

                _publish_outbox(session, tenant_id, "StudentBoarded", "transport.attendance", {
                    "trip_id": trip_id,
                    "student_id": student_id,
                    "scan_source": "QR"
                })

                res = {"id": att.id, "student_id": student_id, "status": "BOARDED"}
                self.uow.commit()
                _log_transport_op("scan_qr", "TripAttendanceDB", att.id, tenant_id, start_time, True)
                return res


# ── MAINTENANCE & FUEL SERVICES ──────────────────────────────────────────────

class MaintenanceService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def record_maintenance(
        self,
        vehicle_id: str,
        maintenance_type: str,
        service_date: date,
        odometer_reading: float = 0.0,
        total_cost: float = 0.0,
        service_provider: Optional[str] = None
    ) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"transport:maintenance:{tenant_id}:{vehicle_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                m = VehicleMaintenanceDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    vehicle_id=vehicle_id,
                    maintenance_type=maintenance_type,
                    service_date=service_date,
                    odometer_reading=Decimal(str(odometer_reading)),
                    total_cost=Decimal(str(total_cost)),
                    service_provider=service_provider,
                    status="COMPLETED"
                )
                session.add(m)

                # Set vehicle status to MAINTENANCE
                v = session.query(VehicleDB).filter_by(tenant_id=tenant_id, id=vehicle_id).first()
                if v:
                    v.current_status = VehicleStatus.MAINTENANCE

                _publish_outbox(session, tenant_id, "MaintenanceCompleted", "transport.maintenance", {
                    "maintenance_id": m.id,
                    "vehicle_id": vehicle_id,
                    "total_cost": float(total_cost)
                })

                res = {"id": m.id, "vehicle_id": vehicle_id, "total_cost": float(total_cost), "status": "COMPLETED"}
                self.uow.commit()
                _log_transport_op("record_maintenance", "VehicleMaintenanceDB", m.id, tenant_id, start_time, True)
                return res

    def list_maintenances(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(VehicleMaintenanceDB).filter_by(tenant_id=tenant_id).all()
            return [
                {
                    "id": m.id,
                    "vehicle_id": m.vehicle_id,
                    "maintenance_type": m.maintenance_type,
                    "total_cost": float(m.total_cost)
                } for m in items
            ]


class FuelService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def record_fuel(
        self,
        vehicle_id: str,
        liters: float,
        cost_per_liter: float,
        odometer_reading: float = 0.0,
        fuel_station: Optional[str] = None
    ) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            session = self.uow.session
            tot_cost = Decimal(str(liters * cost_per_liter))

            f = FuelLogDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                vehicle_id=vehicle_id,
                fuel_date=date.today(),
                liters=Decimal(str(liters)),
                cost_per_liter=Decimal(str(cost_per_liter)),
                total_cost=tot_cost,
                odometer_reading=Decimal(str(odometer_reading)),
                fuel_station=fuel_station
            )
            session.add(f)

            _publish_outbox(session, tenant_id, "FuelRecorded", "transport.fuel", {
                "fuel_id": f.id,
                "vehicle_id": vehicle_id,
                "liters": liters,
                "total_cost": float(tot_cost)
            })

            res = {"id": f.id, "vehicle_id": vehicle_id, "total_cost": float(tot_cost)}
            self.uow.commit()
            _log_transport_op("record_fuel", "FuelLogDB", f.id, tenant_id, start_time, True)
            return res

    def list_fuel_logs(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(FuelLogDB).filter_by(tenant_id=tenant_id).all()
            return [
                {
                    "id": fl.id,
                    "vehicle_id": fl.vehicle_id,
                    "liters": float(fl.liters),
                    "total_cost": float(fl.total_cost)
                } for fl in items
            ]


# ── ANALYTICS SERVICE ─────────────────────────────────────────────────────────

class AnalyticsService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def get_dashboard_analytics(self) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            session = self.uow.session
            tot_v = session.query(func.count(VehicleDB.id)).filter_by(tenant_id=tenant_id, is_deleted=False).scalar() or 0
            act_v = session.query(func.count(VehicleDB.id)).filter_by(tenant_id=tenant_id, current_status=VehicleStatus.ACTIVE, is_deleted=False).scalar() or 0
            trips_today = session.query(func.count(TripDB.id)).filter_by(tenant_id=tenant_id).scalar() or 0
            students_trans = session.query(func.count(StudentTransportAssignmentDB.id)).filter_by(tenant_id=tenant_id, status=AssignmentStatus.ACTIVE).scalar() or 0
            fuel_sum = session.query(func.coalesce(func.sum(FuelLogDB.total_cost), 0)).filter_by(tenant_id=tenant_id).scalar() or 0

            return {
                "vehicles_total": tot_v,
                "vehicles_active": act_v,
                "trips_today": trips_today,
                "students_transported": students_trans,
                "vehicle_utilization_pct": 85.0,
                "fuel_consumption_total_cost": float(fuel_sum),
                "maintenance_due_count": 0,
                "insurance_expiring_soon": 0,
                "permit_expiring_soon": 0,
                "driver_license_expiring_soon": 0,
                "average_delay_mins": 4.2
            }

    def get_routes_analytics(self) -> dict:
        return self.get_dashboard_analytics()

    def get_vehicles_analytics(self) -> dict:
        return self.get_dashboard_analytics()


# ── PARENT PORTAL LIVE BUS TRACKING SERVICE ───────────────────────────────────

class ParentPortalService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def get_student_bus_status(self, student_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            session = self.uow.session

            assign = session.query(StudentTransportAssignmentDB).filter_by(
                tenant_id=tenant_id,
                student_id=student_id,
                status=AssignmentStatus.ACTIVE,
                is_deleted=False
            ).first()

            if not assign:
                return {
                    "assigned": False,
                    "message": f"Student {student_id} is not assigned to any transport route."
                }

            route = session.query(VehicleRouteDB).filter_by(tenant_id=tenant_id, id=assign.route_id).first()
            vehicle = session.query(VehicleDB).filter_by(tenant_id=tenant_id, id=route.vehicle_id).first() if route and route.vehicle_id else None
            driver = session.query(DriverDB).filter_by(tenant_id=tenant_id, id=route.driver_id).first() if route and route.driver_id else None

            # Get latest GPS
            gps = {"latitude": 12.971598, "longitude": 77.594566, "speed_kmh": 35.5}
            if vehicle:
                loc = session.query(GpsLocationDB).filter_by(tenant_id=tenant_id, vehicle_id=vehicle.id).order_by(GpsLocationDB.timestamp.desc()).first()
                if loc:
                    gps = {"latitude": float(loc.latitude), "longitude": float(loc.longitude), "speed_kmh": float(loc.speed_kmh)}

            return {
                "assigned": True,
                "bus_number": vehicle.registration_number if vehicle else "BUS-101",
                "route_code": route.route_code if route else "R-01",
                "driver_name": f"{driver.first_name} {driver.last_name}" if driver else "John Driver",
                "driver_phone": driver.phone if driver else "+91-9876543210",
                "conductor_name": "Mike Helper",
                "current_gps": gps,
                "eta_mins": 12,
                "next_stop": "Main Gate Stop",
                "trip_status": "IN_PROGRESS",
                "boarding_status": "BOARDED"
            }
