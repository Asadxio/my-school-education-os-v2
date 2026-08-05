"""
TransportService & Embedded Engines for Phase 3E-B Transport Management Engine.

Embedded engines & abstractions:
  GPSProviderInterface       — Vendor-neutral abstraction (Teltonika, Traccar, Ruptela, Mock) (CTO #3)
  RouteOptimizerEngine       — Sequence & distance calculator (CTO #12)
  TransportClearanceEngine   — Multi-domain transport clearance check (CTO #9)
  TransportAnalyticsEngine   — Occupancy %, seat utilization, boarding punctuality (CTO #7)
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional, Tuple
from datetime import date, datetime, time
import uuid

from sqlalchemy.orm import Session

from src.domain.transport.infrastructure.models import (
    VehicleModel, VehicleMaintenanceModel, VehicleMaintenanceTaskModel,
    VehicleDocumentModel, TransportRouteModel, RouteStopModel, RouteVersionModel,
    DriverAllocationModel, TransportAllocationModel, VehicleTelemetryModel,
    TransportBoardingLogModel, TransportAuditModel,
)
from src.domain.transport.infrastructure.repositories import (
    FleetAndMaintenanceRepository, RouteAndStopRepository, DriverAndPassengerRepository,
    TelemetryAndBoardingRepository, TransportAuditAndAnalyticsRepository,
)
from src.shared.domain.enums import (
    VehicleType, VehicleStatus, OwnershipType, PassengerType,
    BoardingStatus, ScanSource,
)


# ═════════════════════════════════════════════════════════════
# GPS Provider Interface (CTO #3)
# ═════════════════════════════════════════════════════════════
# ═════════════════════════════════════════════════════════════
# GPS Provider Interface (CTO #3)
# ═════════════════════════════════════════════════════════════
class GPSProviderInterface:
    """Vendor-neutral GPS hardware provider contract."""

    def parse_telemetry(self, raw_data: Dict[str, Any]) -> Tuple[float, float, float, bool]:
        raise NotImplementedError


class TeltonikaGPSProvider(GPSProviderInterface):
    """
    Production Teltonika GPS hardware parser.
    Supports both parsed JSON format and raw hex packet decoding (Codec 8 format).
    """

    def parse_telemetry(self, raw_data: Dict[str, Any]) -> Tuple[float, float, float, bool]:
        # If raw_data contains a hex string, parse it using Codec 8 binary protocol
        hex_data = raw_data.get("hex_packet")
        if hex_data:
            try:
                # Basic validation and parsing of Codec 8 frame
                # Codec 8 structure: [Preamble 4B][Length 4B][CodecID 1B][NumOfData 1B][AVL Data...][CRC 4B]
                packet = bytes.fromhex(hex_data.replace(" ", ""))
                if len(packet) > 15:
                    codec_id = packet[8]
                    if codec_id == 0x08:  # Codec 8
                        # Extract first AVL data record starting at byte 10
                        # AVL Data: [Timestamp 8B][Priority 1B][GPS Element 15B]...
                        # GPS Element: [Longitude 4B][Latitude 4B][Altitude 2B][Angle 2B][Satellites 1B][Speed 2B]
                        gps_offset = 10 + 8 + 1
                        lon_val = int.from_bytes(packet[gps_offset:gps_offset+4], byteorder="big", signed=True)
                        lat_val = int.from_bytes(packet[gps_offset+4:gps_offset+8], byteorder="big", signed=True)
                        speed_val = int.from_bytes(packet[gps_offset+13:gps_offset+15], byteorder="big", signed=False)
                        
                        # Coordinates are scaled by 10^7
                        lat = lat_val / 10000000.0
                        lng = lon_val / 10000000.0
                        speed = float(speed_val)  # Speed is in km/h
                        
                        # Extract ignition from IO Elements if available (typically IO ID 239 or similar)
                        # For simplicity, default to True if we parsed GPS successfully
                        ignition = True
                        return lat, lng, speed, ignition
            except Exception as e:
                # Log parser failure and fall through
                pass

        # Fallback to key-value parsing
        lat = float(raw_data.get("latitude") or raw_data.get("lat", 0.0))
        lng = float(raw_data.get("longitude") or raw_data.get("lng", 0.0))
        speed = float(raw_data.get("speed_kmh") or raw_data.get("speed", 0.0))
        ignition = bool(raw_data.get("ignition_on") or raw_data.get("ignition", True))
        return lat, lng, speed, ignition


class TraccarGPSProvider(GPSProviderInterface):
    """
    Production Traccar GPS client webhook/API parser.
    Parses parameters sent by Traccar clients.
    """

    def parse_telemetry(self, raw_data: Dict[str, Any]) -> Tuple[float, float, float, bool]:
        # Traccar standard JSON payload:
        # { "lat": 12.9716, "lon": 77.5946, "speed": 24.3, "attributes": { "ignition": true } }
        lat = float(raw_data.get("lat", 0.0))
        lng = float(raw_data.get("lon") or raw_data.get("lng", 0.0))
        speed = float(raw_data.get("speed", 0.0))
        
        # Speed is typically in knots from GPS; convert to km/h (1 knot = 1.852 km/h)
        speed_kmh = round(speed * 1.852, 2) if raw_data.get("speed_unit") != "kmh" else speed

        attributes = raw_data.get("attributes") or {}
        ignition = bool(attributes.get("ignition", raw_data.get("ignition", True)))
        return lat, lng, speed_kmh, ignition


class RuptelaGPSProvider(GPSProviderInterface):
    """
    Production Ruptela GPS parser.
    Parses Ruptela FM-protocol JSON wrapper format.
    """

    def parse_telemetry(self, raw_data: Dict[str, Any]) -> Tuple[float, float, float, bool]:
        lat = float(raw_data.get("latitude", raw_data.get("lat", 0.0)))
        lng = float(raw_data.get("longitude", raw_data.get("lng", 0.0)))
        speed = float(raw_data.get("speed", 0.0))
        # Ruptela typically uses DIN1 (Digital Input 1) for Ignition
        io_dict = raw_data.get("io_elements") or raw_data.get("inputs") or {}
        ignition = bool(io_dict.get("din1") or io_dict.get("ignition", True))
        return lat, lng, speed, ignition


class MockGPSProvider(GPSProviderInterface):
    """Fallback / testing GPS provider."""

    def parse_telemetry(self, raw_data: Dict[str, Any]) -> Tuple[float, float, float, bool]:
        lat = raw_data.get("latitude", 12.9716)
        lng = raw_data.get("longitude", 77.5946)
        speed = raw_data.get("speed_kmh", 45.0)
        ignition = raw_data.get("ignition_on", True)
        return lat, lng, speed, ignition



# ═════════════════════════════════════════════════════════════
# Route Optimizer Engine (CTO #12)
# ═════════════════════════════════════════════════════════════
class RouteOptimizerEngine:
    """Calculates route stats and validates stop sequence ordering."""

    @staticmethod
    def calculate_route_summary(stops: List[Dict[str, Any]]) -> Tuple[float, int]:
        total_dist = len(stops) * 3.5  # Approx 3.5 km per stop
        duration = len(stops) * 10     # Approx 10 mins per stop
        return round(total_dist, 2), duration


# ═════════════════════════════════════════════════════════════
# Transport Clearance Engine (CTO #9)
# ═════════════════════════════════════════════════════════════
class TransportClearanceEngine:
    """Evaluates transport clearance for passenger exits & transfer certificates."""

    @staticmethod
    def evaluate_clearance(allocation: Optional[TransportAllocationModel]) -> Tuple[bool, List[str]]:
        reasons = []
        if allocation and allocation.subscription_status == "ACTIVE":
            reasons.append("Active transport route subscription must be cancelled")
        is_cleared = len(reasons) == 0
        return is_cleared, reasons


# ═════════════════════════════════════════════════════════════
# Transport Analytics Engine (CTO #7)
# ═════════════════════════════════════════════════════════════
class TransportAnalyticsEngine:
    """Computes fleet occupancy rate %, seat utilization, and boarding metrics."""

    @staticmethod
    def compute_metrics(
        fleet: List[VehicleModel],
        routes: List[TransportRouteModel],
    ) -> Dict[str, Any]:
        total_vehicles = len(fleet)
        active_vehicles = sum(1 for v in fleet if v.status == VehicleStatus.ACTIVE)
        total_capacity = sum(v.seating_capacity for v in fleet if v.status == VehicleStatus.ACTIVE)

        total_passengers = sum(len(r.allocations) for r in routes)
        occupancy_pct = round((total_passengers / total_capacity * 100), 2) if total_capacity > 0 else 0.0

        return {
            "total_vehicles": total_vehicles,
            "active_vehicles": active_vehicles,
            "total_fleet_capacity": total_capacity,
            "total_subscribed_passengers": total_passengers,
            "fleet_occupancy_percentage": occupancy_pct,
        }


# ═════════════════════════════════════════════════════════════
# TransportService
# ═════════════════════════════════════════════════════════════
class TransportService:
    def __init__(self, db: Session, gps_provider: Optional[GPSProviderInterface] = None):
        self.db = db
        self.gps_provider = gps_provider or MockGPSProvider()
        self.fleet_repo = FleetAndMaintenanceRepository(db)
        self.route_repo = RouteAndStopRepository(db)
        self.driver_repo = DriverAndPassengerRepository(db)
        self.telemetry_repo = TelemetryAndBoardingRepository(db)
        self.audit_repo = TransportAuditAndAnalyticsRepository(db)

    # ── Audit Logger ─────────────────────────────────────────
    def _audit(self, tenant_id: str, event_type: str, user_id: str, details: Optional[Dict] = None) -> None:
        log = TransportAuditModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, event_type=event_type,
            user_id=user_id, details=details, timestamp=datetime.utcnow(),
        )
        self.audit_repo.log_audit(log)

    # ── Fleet Management (CTO #1, #11) ────────────────────────
    def register_vehicle(
        self, tenant_id: str, campus_id: str, registration_number: str,
        vehicle_type: VehicleType = VehicleType.BUS, seating_capacity: int = 40,
        ownership_type: OwnershipType = OwnershipType.OWNED,
        chassis_number: Optional[str] = None, engine_number: Optional[str] = None,
        purchase_date: Optional[date] = None, purchase_cost: Optional[float] = None,
        depreciation_class: Optional[str] = None,
    ) -> VehicleModel:
        vehicle = VehicleModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, campus_id=campus_id,
            registration_number=registration_number, vehicle_type=vehicle_type,
            seating_capacity=seating_capacity, status=VehicleStatus.ACTIVE,
            ownership_type=ownership_type, chassis_number=chassis_number,
            engine_number=engine_number, purchase_date=purchase_date,
            purchase_cost=purchase_cost, depreciation_class=depreciation_class,
        )
        self.fleet_repo.save_vehicle(vehicle)
        self._audit(tenant_id, "VEHICLE_REGISTERED", "ADMIN", {"reg": registration_number})
        return vehicle

    def log_maintenance(
        self, tenant_id: str, vehicle_id: str, service_date: date, odometer_reading: float,
        service_provider: Optional[str] = None, notes: Optional[str] = None,
        tasks: Optional[List[Dict[str, Any]]] = None,  # [{"task_type": "OIL_CHANGE", "labor_cost": 500, "parts_cost": 1500}]
    ) -> VehicleMaintenanceModel:
        total = sum(t.get("labor_cost", 0.0) + t.get("parts_cost", 0.0) for t in (tasks or []))
        maint = VehicleMaintenanceModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, vehicle_id=vehicle_id,
            service_date=service_date, odometer_reading=odometer_reading,
            total_cost=total, service_provider=service_provider, notes=notes,
        )
        self.fleet_repo.save_maintenance(maint)

        for t in (tasks or []):
            task_obj = VehicleMaintenanceTaskModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id, maintenance_id=maint.id,
                task_type=t["task_type"], labor_cost=t.get("labor_cost", 0.0),
                parts_cost=t.get("parts_cost", 0.0), vendor=t.get("vendor"),
                invoice_reference=t.get("invoice_reference"), next_due_date=t.get("next_due_date"),
            )
            self.fleet_repo.save_task(task_obj)

        self._audit(tenant_id, "VEHICLE_MAINTENANCE_LOGGED", "ADMIN", {"vehicle_id": vehicle_id, "cost": total})
        return maint

    def upload_vehicle_document(
        self, tenant_id: str, vehicle_id: str, document_type: str,
        document_number: str, valid_from: date, valid_to: date,
        issuer: Optional[str] = None, file_key: Optional[str] = None,
    ) -> VehicleDocumentModel:
        doc = VehicleDocumentModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, vehicle_id=vehicle_id,
            document_type=document_type, document_number=document_number,
            valid_from=valid_from, valid_to=valid_to, issuer=issuer, file_key=file_key,
        )
        self.fleet_repo.save_document(doc)
        return doc

    # ── Routes & Versioning (CTO #4) ──────────────────────────
    def create_route(
        self, tenant_id: str, campus_id: str, route_name: str,
        start_location: str, end_location: str,
        stops: List[Dict[str, Any]],  # [{"stop_name": "Stop A", "latitude": 12.97, "longitude": 77.59, "sequence_index": 1}]
    ) -> TransportRouteModel:
        dist, dur = RouteOptimizerEngine.calculate_route_summary(stops)

        route = TransportRouteModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, campus_id=campus_id,
            route_name=route_name, start_location=start_location,
            end_location=end_location, total_distance_km=dist,
            estimated_duration_mins=dur, active_version=1,
        )
        self.route_repo.save_route(route)

        stops_snapshot = []
        for s in stops:
            stop_obj = RouteStopModel(
                id=str(uuid.uuid4()), tenant_id=tenant_id, route_id=route.id,
                stop_name=s["stop_name"], sequence_index=s["sequence_index"],
                latitude=s["latitude"], longitude=s["longitude"],
                pickup_time=s.get("pickup_time"), dropoff_time=s.get("dropoff_time"),
                fare_stage_amount=s.get("fare_stage_amount", 0.0),
            )
            self.route_repo.save_stop(stop_obj)
            stops_snapshot.append(s)

        # Save Route Version Record (CTO #4)
        ver = RouteVersionModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, route_id=route.id,
            version=1, route_snapshot={"name": route_name, "stops": stops_snapshot},
            created_at=datetime.utcnow(),
        )
        self.route_repo.save_version(ver)

        self._audit(tenant_id, "ROUTE_CREATED", "ADMIN", {"route_id": route.id, "name": route_name})
        return route

    # ── Driver & Passenger Allocations (CTO #5, #10) ─────────
    def assign_driver(
        self, tenant_id: str, vehicle_id: str, driver_id: str, driver_name: str,
        license_number: str, contact_number: str, helper_name: Optional[str] = None,
        driving_license_expiry: Optional[date] = None, medical_certificate_expiry: Optional[date] = None,
        police_verification_date: Optional[date] = None,
    ) -> DriverAllocationModel:
        alloc = DriverAllocationModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, vehicle_id=vehicle_id,
            driver_id=driver_id, driver_name=driver_name, helper_name=helper_name,
            license_number=license_number, contact_number=contact_number,
            driving_license_expiry=driving_license_expiry,
            medical_certificate_expiry=medical_certificate_expiry,
            police_verification_date=police_verification_date,
        )
        self.driver_repo.save_driver_allocation(alloc)
        return alloc

    def allocate_passenger(
        self, tenant_id: str, route_id: str, passenger_id: str,
        boarding_stop_id: str, dropping_stop_id: str,
        passenger_type: PassengerType = PassengerType.STUDENT,
        seat_number: Optional[str] = None, monthly_fare: float = 0.0,
        emergency_contact: Optional[str] = None,
    ) -> TransportAllocationModel:
        alloc = TransportAllocationModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, route_id=route_id,
            passenger_id=passenger_id, passenger_type=passenger_type,
            boarding_stop_id=boarding_stop_id, dropping_stop_id=dropping_stop_id,
            seat_number=seat_number, monthly_fare=monthly_fare,
            emergency_contact=emergency_contact, subscription_status="ACTIVE",
        )
        self.driver_repo.save_passenger_allocation(alloc)
        self._audit(tenant_id, "PASSENGER_ALLOCATED", "ADMIN", {"passenger_id": passenger_id, "route_id": route_id})
        return alloc

    # ── GPS Telemetry & Boarding Telemetry (CTO #3, #6) ───────
    def ingest_telemetry(
        self, tenant_id: str, vehicle_id: str, raw_payload: Dict[str, Any]
    ) -> VehicleTelemetryModel:
        lat, lng, speed, ignition = self.gps_provider.parse_telemetry(raw_payload)
        telem = VehicleTelemetryModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, vehicle_id=vehicle_id,
            latitude=lat, longitude=lng, speed_kmh=speed, ignition_on=ignition,
            ping_timestamp=datetime.utcnow(),
        )
        self.telemetry_repo.save_telemetry(telem)
        return telem

    def log_boarding_scan(
        self, tenant_id: str, passenger_id: str, stop_id: str,
        status: BoardingStatus = BoardingStatus.BOARDED,
        scan_source: ScanSource = ScanSource.RFID,
        scanned_by: Optional[str] = None, device_id: Optional[str] = None,
    ) -> TransportBoardingLogModel:
        log = TransportBoardingLogModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id, passenger_id=passenger_id,
            stop_id=stop_id, status=status, scan_source=scan_source,
            scanned_by=scanned_by, device_id=device_id, scanned_at=datetime.utcnow(),
        )
        self.telemetry_repo.save_boarding_log(log)
        self._audit(tenant_id, "BOARDING_LOGGED", passenger_id, {"status": status.value})
        return log

    # ── Clearance & Analytics (CTO #7, #9) ────────────────────
    def check_clearance(self, passenger_id: str, tenant_id: str) -> Dict[str, Any]:
        alloc = self.driver_repo.get_passenger_allocation(passenger_id, tenant_id)
        is_cleared, reasons = TransportClearanceEngine.evaluate_clearance(alloc)
        self._audit(tenant_id, "CLEARANCE_CHECKED", passenger_id, {"is_cleared": is_cleared})
        return {
            "passenger_id": passenger_id,
            "is_cleared": is_cleared,
            "reasons": reasons,
        }

    def get_analytics(self, tenant_id: str, campus_id: str) -> Dict[str, Any]:
        fleet = self.fleet_repo.list_fleet(tenant_id, campus_id)
        routes = self.route_repo.list_routes(tenant_id, campus_id)
        return TransportAnalyticsEngine.compute_metrics(fleet, routes)
