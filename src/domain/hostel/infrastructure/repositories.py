"""
Phase 3E-C: Hostel Management Engine – Repositories
"""

from typing import List, Optional
from datetime import date, datetime
from sqlalchemy.orm import Session

from src.domain.hostel.infrastructure.models import (
    HostelBuildingModel, HostelRoomModel, HostelBedModel,
    HostelAllocationModel, HostelAllocationHistoryModel,
    MessModel, MessAttendanceModel,
    NightPassModel,
    HostelGateScanModel,
    HostelRollCallModel, HostelRollCallEntryModel,
    HostelVisitorModel,
    HostelIncidentModel,
    HostelClearanceModel,
    AllocationStatus, BedStatus,
)


# ── Building & Room Repository ────────────────────────────────────────────────

class BuildingAndRoomRepository:
    def __init__(self, db: Session):
        self.db = db

    # Buildings
    def create_building(self, obj: HostelBuildingModel) -> HostelBuildingModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get_building(self, building_id: str) -> Optional[HostelBuildingModel]:
        return self.db.query(HostelBuildingModel).filter(
            HostelBuildingModel.id == building_id
        ).first()

    def list_buildings(self, active_only: bool = True) -> List[HostelBuildingModel]:
        q = self.db.query(HostelBuildingModel)
        if active_only:
            q = q.filter(HostelBuildingModel.is_active == True)
        return q.order_by(HostelBuildingModel.building_code).all()

    # Rooms
    def create_room(self, obj: HostelRoomModel) -> HostelRoomModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get_room(self, room_id: str) -> Optional[HostelRoomModel]:
        return self.db.query(HostelRoomModel).filter(
            HostelRoomModel.id == room_id
        ).first()

    def list_rooms_by_building(self, building_id: str) -> List[HostelRoomModel]:
        return self.db.query(HostelRoomModel).filter(
            HostelRoomModel.building_id == building_id,
            HostelRoomModel.is_active == True,
        ).order_by(HostelRoomModel.floor, HostelRoomModel.room_number).all()

    def update_room_occupancy(self, room_id: str, delta: int) -> HostelRoomModel:
        room = self.get_room(room_id)
        if room:
            room.current_occupancy = max(0, room.current_occupancy + delta)
            self.db.commit()
            self.db.refresh(room)
        return room

    # Beds
    def create_bed(self, obj: HostelBedModel) -> HostelBedModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get_bed(self, bed_id: str) -> Optional[HostelBedModel]:
        return self.db.query(HostelBedModel).filter(
            HostelBedModel.id == bed_id
        ).first()

    def list_beds_by_room(self, room_id: str) -> List[HostelBedModel]:
        return self.db.query(HostelBedModel).filter(
            HostelBedModel.room_id == room_id,
            HostelBedModel.is_active == True,
        ).all()

    def list_available_beds(self, building_id: Optional[str] = None) -> List[HostelBedModel]:
        q = (
            self.db.query(HostelBedModel)
            .join(HostelRoomModel, HostelBedModel.room_id == HostelRoomModel.id)
            .filter(
                HostelBedModel.status == BedStatus.AVAILABLE,
                HostelBedModel.is_active == True,
                HostelRoomModel.is_active == True,
            )
        )
        if building_id:
            q = q.filter(HostelRoomModel.building_id == building_id)
        return q.all()

    def update_bed_status(self, bed_id: str, status: BedStatus) -> HostelBedModel:
        bed = self.get_bed(bed_id)
        if bed:
            bed.status = status
            self.db.commit()
            self.db.refresh(bed)
        return bed


# ── Allocation Repository ─────────────────────────────────────────────────────

class AllocationRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_allocation(self, obj: HostelAllocationModel) -> HostelAllocationModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get_allocation(self, allocation_id: str) -> Optional[HostelAllocationModel]:
        return self.db.query(HostelAllocationModel).filter(
            HostelAllocationModel.id == allocation_id
        ).first()

    def get_active_allocation_by_student(
        self, student_id: str
    ) -> Optional[HostelAllocationModel]:
        return self.db.query(HostelAllocationModel).filter(
            HostelAllocationModel.student_id == student_id,
            HostelAllocationModel.status == AllocationStatus.ACTIVE,
        ).first()

    def list_allocations_by_session(
        self, academic_session: str
    ) -> List[HostelAllocationModel]:
        return self.db.query(HostelAllocationModel).filter(
            HostelAllocationModel.academic_session == academic_session
        ).all()

    def save(self, obj: HostelAllocationModel) -> HostelAllocationModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj

    # History (immutable)
    def add_history(
        self, obj: HostelAllocationHistoryModel
    ) -> HostelAllocationHistoryModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def list_history_by_student(
        self, student_id: str
    ) -> List[HostelAllocationHistoryModel]:
        return (
            self.db.query(HostelAllocationHistoryModel)
            .filter(HostelAllocationHistoryModel.student_id == student_id)
            .order_by(HostelAllocationHistoryModel.performed_at.desc())
            .all()
        )


# ── Mess Repository ───────────────────────────────────────────────────────────

class MessRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_mess(self, obj: MessModel) -> MessModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get_mess(self, mess_id: str) -> Optional[MessModel]:
        return self.db.query(MessModel).filter(MessModel.id == mess_id).first()

    def list_messes(self) -> List[MessModel]:
        return self.db.query(MessModel).filter(MessModel.is_active == True).all()

    def record_mess_attendance(
        self, obj: MessAttendanceModel
    ) -> MessAttendanceModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get_mess_attendance(
        self, mess_id: str, meal_date: date
    ) -> List[MessAttendanceModel]:
        return (
            self.db.query(MessAttendanceModel)
            .filter(
                MessAttendanceModel.mess_id == mess_id,
                MessAttendanceModel.meal_date == meal_date,
            )
            .all()
        )


# ── Night Pass Repository ─────────────────────────────────────────────────────

class NightPassRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, obj: NightPassModel) -> NightPassModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, pass_id: str) -> Optional[NightPassModel]:
        return self.db.query(NightPassModel).filter(
            NightPassModel.id == pass_id
        ).first()

    def list_by_student(self, student_id: str) -> List[NightPassModel]:
        return (
            self.db.query(NightPassModel)
            .filter(NightPassModel.student_id == student_id)
            .order_by(NightPassModel.created_at.desc())
            .all()
        )

    def list_pending(self) -> List[NightPassModel]:
        from src.domain.hostel.infrastructure.models import NightPassStatus
        return (
            self.db.query(NightPassModel)
            .filter(NightPassModel.status.in_([
                NightPassStatus.PENDING,
                NightPassStatus.PARENT_APPROVED,
            ]))
            .order_by(NightPassModel.created_at)
            .all()
        )

    def save(self, obj: NightPassModel) -> NightPassModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj


# ── Gate Scan Repository ──────────────────────────────────────────────────────

class GateScanRepository:
    def __init__(self, db: Session):
        self.db = db

    def record_scan(self, obj: HostelGateScanModel) -> HostelGateScanModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def list_scans_by_student(
        self, student_id: str, limit: int = 50
    ) -> List[HostelGateScanModel]:
        return (
            self.db.query(HostelGateScanModel)
            .filter(HostelGateScanModel.student_id == student_id)
            .order_by(HostelGateScanModel.scanned_at.desc())
            .limit(limit)
            .all()
        )

    def list_scans_by_date(
        self, scan_date: date
    ) -> List[HostelGateScanModel]:
        start = datetime.combine(scan_date, datetime.min.time())
        end = datetime.combine(scan_date, datetime.max.time())
        return (
            self.db.query(HostelGateScanModel)
            .filter(
                HostelGateScanModel.scanned_at >= start,
                HostelGateScanModel.scanned_at <= end,
            )
            .order_by(HostelGateScanModel.scanned_at.desc())
            .all()
        )


# ── Visitor Repository ────────────────────────────────────────────────────────

class VisitorRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, obj: HostelVisitorModel) -> HostelVisitorModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, visitor_id: str) -> Optional[HostelVisitorModel]:
        return self.db.query(HostelVisitorModel).filter(
            HostelVisitorModel.id == visitor_id
        ).first()

    def list_by_student(self, student_id: str) -> List[HostelVisitorModel]:
        return (
            self.db.query(HostelVisitorModel)
            .filter(HostelVisitorModel.student_id == student_id)
            .order_by(HostelVisitorModel.created_at.desc())
            .all()
        )

    def list_blacklisted(self) -> List[HostelVisitorModel]:
        return (
            self.db.query(HostelVisitorModel)
            .filter(HostelVisitorModel.is_blacklisted == True)
            .all()
        )

    def save(self, obj: HostelVisitorModel) -> HostelVisitorModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj


# ── Incident Repository ───────────────────────────────────────────────────────

class IncidentRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, obj: HostelIncidentModel) -> HostelIncidentModel:
        self.db.add(obj)
        self.db.commit()
        self.db.refresh(obj)
        return obj

    def get(self, incident_id: str) -> Optional[HostelIncidentModel]:
        return self.db.query(HostelIncidentModel).filter(
            HostelIncidentModel.id == incident_id
        ).first()

    def list_open(self) -> List[HostelIncidentModel]:
        from src.domain.hostel.infrastructure.models import IncidentStatus
        return (
            self.db.query(HostelIncidentModel)
            .filter(HostelIncidentModel.status.in_([
                IncidentStatus.OPEN,
                IncidentStatus.UNDER_INVESTIGATION,
            ]))
            .order_by(HostelIncidentModel.incident_date.desc())
            .all()
        )

    def save(self, obj: HostelIncidentModel) -> HostelIncidentModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj


# ── Clearance Repository ──────────────────────────────────────────────────────

class ClearanceRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_or_get(
        self, student_id: str, academic_session: str
    ) -> HostelClearanceModel:
        obj = self.db.query(HostelClearanceModel).filter(
            HostelClearanceModel.student_id == student_id,
            HostelClearanceModel.academic_session == academic_session,
        ).first()
        if not obj:
            obj = HostelClearanceModel(
                student_id=student_id,
                academic_session=academic_session,
            )
            self.db.add(obj)
            self.db.commit()
            self.db.refresh(obj)
        return obj

    def get_by_student(
        self, student_id: str, academic_session: str
    ) -> Optional[HostelClearanceModel]:
        return self.db.query(HostelClearanceModel).filter(
            HostelClearanceModel.student_id == student_id,
            HostelClearanceModel.academic_session == academic_session,
        ).first()

    def save(self, obj: HostelClearanceModel) -> HostelClearanceModel:
        self.db.commit()
        self.db.refresh(obj)
        return obj
