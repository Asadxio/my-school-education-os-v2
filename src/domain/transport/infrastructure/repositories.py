from typing import List, Optional
from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from src.domain.transport.infrastructure.models import (
    VehicleModel, VehicleMaintenanceModel, VehicleMaintenanceTaskModel,
    VehicleDocumentModel, TransportRouteModel, RouteStopModel, RouteVersionModel,
    DriverAllocationModel, TransportAllocationModel, VehicleTelemetryModel,
    TransportBoardingLogModel, TransportAuditModel,
)
from src.shared.domain.enums import (
    VehicleStatus, BoardingStatus, ScanSource, PassengerType,
)


class FleetAndMaintenanceRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_vehicle(self, vehicle: VehicleModel) -> VehicleModel:
        self.db.add(vehicle)
        self.db.commit()
        return vehicle

    def save_maintenance(self, maintenance: VehicleMaintenanceModel) -> VehicleMaintenanceModel:
        self.db.add(maintenance)
        self.db.commit()
        return maintenance

    def save_task(self, task: VehicleMaintenanceTaskModel) -> VehicleMaintenanceTaskModel:
        self.db.add(task)
        self.db.commit()
        return task

    def save_document(self, doc: VehicleDocumentModel) -> VehicleDocumentModel:
        self.db.add(doc)
        self.db.commit()
        return doc

    def get_vehicle_by_id(self, vehicle_id: str, tenant_id: str) -> Optional[VehicleModel]:
        return (
            self.db.query(VehicleModel)
            .filter(VehicleModel.id == vehicle_id,
                    VehicleModel.tenant_id == tenant_id,
                    VehicleModel.deleted_at.is_(None))
            .first()
        )

    def list_fleet(self, tenant_id: str, campus_id: str) -> List[VehicleModel]:
        return (
            self.db.query(VehicleModel)
            .filter(VehicleModel.tenant_id == tenant_id,
                    VehicleModel.campus_id == campus_id,
                    VehicleModel.deleted_at.is_(None))
            .all()
        )


class RouteAndStopRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_route(self, route: TransportRouteModel) -> TransportRouteModel:
        self.db.add(route)
        self.db.commit()
        return route

    def save_stop(self, stop: RouteStopModel) -> RouteStopModel:
        self.db.add(stop)
        self.db.commit()
        return stop

    def save_version(self, version: RouteVersionModel) -> RouteVersionModel:
        self.db.add(version)
        self.db.commit()
        return version

    def get_route_by_id(self, route_id: str, tenant_id: str) -> Optional[TransportRouteModel]:
        return (
            self.db.query(TransportRouteModel)
            .filter(TransportRouteModel.id == route_id,
                    TransportRouteModel.tenant_id == tenant_id,
                    TransportRouteModel.deleted_at.is_(None))
            .first()
        )

    def list_routes(self, tenant_id: str, campus_id: str) -> List[TransportRouteModel]:
        return (
            self.db.query(TransportRouteModel)
            .filter(TransportRouteModel.tenant_id == tenant_id,
                    TransportRouteModel.campus_id == campus_id,
                    TransportRouteModel.deleted_at.is_(None))
            .all()
        )


class DriverAndPassengerRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_driver_allocation(self, alloc: DriverAllocationModel) -> DriverAllocationModel:
        self.db.add(alloc)
        self.db.commit()
        return alloc

    def save_passenger_allocation(self, alloc: TransportAllocationModel) -> TransportAllocationModel:
        self.db.add(alloc)
        self.db.commit()
        return alloc

    def get_passenger_allocation(self, passenger_id: str, tenant_id: str) -> Optional[TransportAllocationModel]:
        return (
            self.db.query(TransportAllocationModel)
            .filter(TransportAllocationModel.passenger_id == passenger_id,
                    TransportAllocationModel.tenant_id == tenant_id,
                    TransportAllocationModel.subscription_status == "ACTIVE",
                    TransportAllocationModel.deleted_at.is_(None))
            .first()
        )

    def list_route_passengers(self, route_id: str, tenant_id: str) -> List[TransportAllocationModel]:
        return (
            self.db.query(TransportAllocationModel)
            .filter(TransportAllocationModel.route_id == route_id,
                    TransportAllocationModel.tenant_id == tenant_id,
                    TransportAllocationModel.subscription_status == "ACTIVE",
                    TransportAllocationModel.deleted_at.is_(None))
            .all()
        )


class TelemetryAndBoardingRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_telemetry(self, telem: VehicleTelemetryModel) -> VehicleTelemetryModel:
        self.db.add(telem)
        self.db.commit()
        return telem

    def save_boarding_log(self, log: TransportBoardingLogModel) -> TransportBoardingLogModel:
        self.db.add(log)
        self.db.commit()
        return log

    def get_latest_telemetry(self, vehicle_id: str, tenant_id: str) -> Optional[VehicleTelemetryModel]:
        return (
            self.db.query(VehicleTelemetryModel)
            .filter(VehicleTelemetryModel.vehicle_id == vehicle_id,
                    VehicleTelemetryModel.tenant_id == tenant_id,
                    VehicleTelemetryModel.deleted_at.is_(None))
            .order_by(VehicleTelemetryModel.ping_timestamp.desc())
            .first()
        )


class TransportAuditAndAnalyticsRepository:
    def __init__(self, db: Session):
        self.db = db

    def log_audit(self, audit: TransportAuditModel) -> TransportAuditModel:
        self.db.add(audit)
        self.db.commit()
        return audit
