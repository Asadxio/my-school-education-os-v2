"""
Phase 3E-C: Hostel Management Engine – Service Layer
Engines: AllocationEngine, NightPassEngine, ClearanceEngine, AnalyticsEngine
"""

import json
from datetime import datetime, date
from typing import List, Optional, Dict, Any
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
    AllocationStatus, AllocationHistoryAction, BedStatus,
    NightPassStatus, VisitorStatus, ClearanceStatus,
    GateScanType, GateScanSource,
    IncidentStatus,
)
from src.domain.hostel.infrastructure.repositories import (
    BuildingAndRoomRepository,
    AllocationRepository,
    MessRepository,
    NightPassRepository,
    GateScanRepository,
    VisitorRepository,
    IncidentRepository,
    ClearanceRepository,
)


class HostelService:
    """
    Central service for the Hostel bounded context.
    Composes all sub-repositories and implements engine logic.
    """

    def __init__(self, db: Session):
        self.db = db
        self.building_repo = BuildingAndRoomRepository(db)
        self.allocation_repo = AllocationRepository(db)
        self.mess_repo = MessRepository(db)
        self.night_pass_repo = NightPassRepository(db)
        self.gate_repo = GateScanRepository(db)
        self.visitor_repo = VisitorRepository(db)
        self.incident_repo = IncidentRepository(db)
        self.clearance_repo = ClearanceRepository(db)

    # ── Building & Room Management ─────────────────────────────────────────

    def create_building(self, data: Dict[str, Any]) -> HostelBuildingModel:
        obj = HostelBuildingModel(**data)
        return self.building_repo.create_building(obj)

    def get_building(self, building_id: str) -> Optional[HostelBuildingModel]:
        return self.building_repo.get_building(building_id)

    def list_buildings(self) -> List[HostelBuildingModel]:
        return self.building_repo.list_buildings()

    def create_room(self, data: Dict[str, Any]) -> HostelRoomModel:
        obj = HostelRoomModel(**data)
        return self.building_repo.create_room(obj)

    def list_rooms(self, building_id: str) -> List[HostelRoomModel]:
        return self.building_repo.list_rooms_by_building(building_id)

    def create_bed(self, data: Dict[str, Any]) -> HostelBedModel:
        obj = HostelBedModel(**data)
        return self.building_repo.create_bed(obj)

    def list_available_beds(
        self, building_id: Optional[str] = None
    ) -> List[HostelBedModel]:
        return self.building_repo.list_available_beds(building_id)

    # ── Allocation Engine ──────────────────────────────────────────────────

    def allocate_bed(
        self,
        student_id: str,
        bed_id: str,
        academic_session: str,
        mess_id: Optional[str],
        allocated_by: Optional[str],
        notes: Optional[str],
    ) -> HostelAllocationModel:
        """
        Allocation Engine: Issue a new bed to a student.
        - Validates bed is AVAILABLE
        - Creates allocation record
        - Creates immutable history entry
        - Updates bed status to OCCUPIED
        - Updates room current_occupancy
        """
        bed = self.building_repo.get_bed(bed_id)
        if not bed:
            raise ValueError(f"Bed {bed_id} not found")
        if bed.status != BedStatus.AVAILABLE:
            raise ValueError(f"Bed {bed_id} is not available (status={bed.status})")

        # Check no active allocation for this student
        existing = self.allocation_repo.get_active_allocation_by_student(student_id)
        if existing:
            raise ValueError(f"Student {student_id} already has an active allocation")

        alloc = HostelAllocationModel(
            student_id=student_id,
            bed_id=bed_id,
            mess_id=mess_id,
            academic_session=academic_session,
            status=AllocationStatus.ACTIVE,
            allocated_by=allocated_by,
            notes=notes,
        )
        alloc = self.allocation_repo.create_allocation(alloc)

        # Immutable history
        self._record_allocation_history(
            alloc_id=alloc.id,
            student_id=student_id,
            action=AllocationHistoryAction.ALLOCATED,
            to_bed_id=bed_id,
            academic_session=academic_session,
            performed_by=allocated_by,
            reason="Initial bed allocation",
        )

        # Update bed and room
        self.building_repo.update_bed_status(bed_id, BedStatus.OCCUPIED)
        room = self.building_repo.get_room(bed.room_id)
        if room:
            self.building_repo.update_room_occupancy(room.id, +1)

        return alloc

    def transfer_bed(
        self,
        allocation_id: str,
        new_bed_id: str,
        performed_by: Optional[str],
        reason: Optional[str],
    ) -> HostelAllocationModel:
        """Transfer student to a different bed."""
        alloc = self.allocation_repo.get_allocation(allocation_id)
        if not alloc or alloc.status != AllocationStatus.ACTIVE:
            raise ValueError("Active allocation not found")

        new_bed = self.building_repo.get_bed(new_bed_id)
        if not new_bed or new_bed.status != BedStatus.AVAILABLE:
            raise ValueError("Target bed is not available")

        old_bed_id = alloc.bed_id

        # Release old bed
        old_bed = self.building_repo.get_bed(old_bed_id)
        self.building_repo.update_bed_status(old_bed_id, BedStatus.AVAILABLE)
        if old_bed:
            self.building_repo.update_room_occupancy(old_bed.room_id, -1)

        # Assign new bed
        alloc.bed_id = new_bed_id
        self.allocation_repo.save(alloc)
        self.building_repo.update_bed_status(new_bed_id, BedStatus.OCCUPIED)
        new_room = self.building_repo.get_room(new_bed.room_id)
        if new_room:
            self.building_repo.update_room_occupancy(new_room.id, +1)

        self._record_allocation_history(
            alloc_id=allocation_id,
            student_id=alloc.student_id,
            action=AllocationHistoryAction.TRANSFERRED,
            from_bed_id=old_bed_id,
            to_bed_id=new_bed_id,
            academic_session=alloc.academic_session,
            performed_by=performed_by,
            reason=reason,
        )
        return alloc

    def vacate_bed(
        self,
        student_id: str,
        performed_by: Optional[str],
        reason: Optional[str],
    ) -> HostelAllocationModel:
        """Vacate the student's active allocation."""
        alloc = self.allocation_repo.get_active_allocation_by_student(student_id)
        if not alloc:
            raise ValueError(f"No active allocation for student {student_id}")

        bed_id = alloc.bed_id
        alloc.status = AllocationStatus.VACATED
        alloc.vacated_at = datetime.utcnow()
        self.allocation_repo.save(alloc)

        self._record_allocation_history(
            alloc_id=alloc.id,
            student_id=student_id,
            action=AllocationHistoryAction.VACATED,
            from_bed_id=bed_id,
            academic_session=alloc.academic_session,
            performed_by=performed_by,
            reason=reason,
        )

        self.building_repo.update_bed_status(bed_id, BedStatus.AVAILABLE)
        bed = self.building_repo.get_bed(bed_id)
        if bed:
            self.building_repo.update_room_occupancy(bed.room_id, -1)

        return alloc

    def get_allocation_history(
        self, student_id: str
    ) -> List[HostelAllocationHistoryModel]:
        return self.allocation_repo.list_history_by_student(student_id)

    def _record_allocation_history(
        self,
        alloc_id: str,
        student_id: str,
        action: AllocationHistoryAction,
        from_bed_id: Optional[str] = None,
        to_bed_id: Optional[str] = None,
        academic_session: Optional[str] = None,
        performed_by: Optional[str] = None,
        reason: Optional[str] = None,
    ) -> HostelAllocationHistoryModel:
        history = HostelAllocationHistoryModel(
            allocation_id=alloc_id,
            student_id=student_id,
            action=action,
            from_bed_id=from_bed_id,
            to_bed_id=to_bed_id,
            academic_session=academic_session,
            reason=reason,
            performed_by=performed_by,
        )
        return self.allocation_repo.add_history(history)

    # ── Mess Management ────────────────────────────────────────────────────

    def create_mess(self, data: Dict[str, Any]) -> MessModel:
        return self.mess_repo.create_mess(MessModel(**data))

    def record_mess_attendance(
        self, data: Dict[str, Any]
    ) -> MessAttendanceModel:
        return self.mess_repo.record_mess_attendance(MessAttendanceModel(**data))

    def get_mess_attendance(
        self, mess_id: str, meal_date: date
    ) -> List[MessAttendanceModel]:
        return self.mess_repo.get_mess_attendance(mess_id, meal_date)

    # ── Night Pass Engine ──────────────────────────────────────────────────

    def request_night_pass(self, data: Dict[str, Any]) -> NightPassModel:
        """
        Night Pass Engine: Create a new night pass request.
        Sets status to PENDING. If requires_parent_approval=True,
        approval chain starts at parent first, then warden.
        """
        obj = NightPassModel(**data)
        obj.status = NightPassStatus.PENDING
        return self.night_pass_repo.create(obj)

    def parent_approve_night_pass(
        self,
        pass_id: str,
        guardian_id: str,
        remarks: Optional[str],
    ) -> NightPassModel:
        """CTO Enhancement: PARENT_APPROVED stage."""
        night_pass = self.night_pass_repo.get(pass_id)
        if not night_pass:
            raise ValueError("Night pass not found")
        if night_pass.status != NightPassStatus.PENDING:
            raise ValueError(
                f"Night pass is not in PENDING state (current={night_pass.status})"
            )
        if not night_pass.requires_parent_approval:
            raise ValueError("This night pass does not require parent approval")

        night_pass.status = NightPassStatus.PARENT_APPROVED
        night_pass.parent_approved_at = datetime.utcnow()
        night_pass.parent_approved_by = guardian_id
        night_pass.parent_approval_remarks = remarks
        return self.night_pass_repo.save(night_pass)

    def warden_approve_night_pass(
        self,
        pass_id: str,
        warden_id: str,
        remarks: Optional[str],
    ) -> NightPassModel:
        night_pass = self.night_pass_repo.get(pass_id)
        if not night_pass:
            raise ValueError("Night pass not found")

        # If parent approval required but not yet done, block
        if (
            night_pass.requires_parent_approval
            and night_pass.status != NightPassStatus.PARENT_APPROVED
        ):
            raise ValueError("Awaiting parent approval before warden can approve")

        if night_pass.status not in [
            NightPassStatus.PENDING,
            NightPassStatus.PARENT_APPROVED,
        ]:
            raise ValueError(f"Cannot approve from state {night_pass.status}")

        night_pass.status = NightPassStatus.WARDEN_APPROVED
        night_pass.warden_id = warden_id
        night_pass.warden_approved_at = datetime.utcnow()
        night_pass.warden_remarks = remarks
        return self.night_pass_repo.save(night_pass)

    def activate_night_pass(self, pass_id: str) -> NightPassModel:
        night_pass = self.night_pass_repo.get(pass_id)
        if not night_pass or night_pass.status != NightPassStatus.WARDEN_APPROVED:
            raise ValueError("Night pass must be WARDEN_APPROVED before activation")
        night_pass.status = NightPassStatus.ACTIVE
        return self.night_pass_repo.save(night_pass)

    def return_from_night_pass(self, pass_id: str) -> NightPassModel:
        night_pass = self.night_pass_repo.get(pass_id)
        if not night_pass or night_pass.status not in [
            NightPassStatus.ACTIVE, NightPassStatus.OVERDUE
        ]:
            raise ValueError("Night pass is not currently active/overdue")
        night_pass.status = NightPassStatus.RETURNED
        night_pass.actual_return_datetime = datetime.utcnow()
        return self.night_pass_repo.save(night_pass)

    def reject_night_pass(
        self, pass_id: str, reason: str
    ) -> NightPassModel:
        night_pass = self.night_pass_repo.get(pass_id)
        if not night_pass:
            raise ValueError("Night pass not found")
        night_pass.status = NightPassStatus.REJECTED
        night_pass.rejected_at = datetime.utcnow()
        night_pass.rejection_reason = reason
        return self.night_pass_repo.save(night_pass)

    def list_pending_night_passes(self) -> List[NightPassModel]:
        return self.night_pass_repo.list_pending()

    def get_student_night_passes(self, student_id: str) -> List[NightPassModel]:
        return self.night_pass_repo.list_by_student(student_id)

    # ── Gate Scan ──────────────────────────────────────────────────────────

    def record_gate_scan(self, data: Dict[str, Any]) -> HostelGateScanModel:
        obj = HostelGateScanModel(**data)
        return self.gate_repo.record_scan(obj)

    def get_student_gate_scans(
        self, student_id: str
    ) -> List[HostelGateScanModel]:
        return self.gate_repo.list_scans_by_student(student_id)

    def get_gate_scans_by_date(
        self, scan_date: date
    ) -> List[HostelGateScanModel]:
        return self.gate_repo.list_scans_by_date(scan_date)

    # ── Roll-Call ──────────────────────────────────────────────────────────

    def conduct_roll_call(
        self,
        building_id: str,
        conducted_by: str,
        entries: List[Dict[str, Any]],
    ) -> HostelRollCallModel:
        """Create a roll-call session and persist all entries."""
        roll_call = HostelRollCallModel(
            building_id=building_id,
            roll_call_date=date.today(),
            roll_call_time=datetime.utcnow(),
            conducted_by=conducted_by,
            total_students=len(entries),
        )
        self.db.add(roll_call)
        self.db.flush()  # get ID before adding children

        present = 0
        for e in entries:
            entry = HostelRollCallEntryModel(
                roll_call_id=roll_call.id,
                student_id=e["student_id"],
                is_present=e.get("is_present", False),
                night_pass_id=e.get("night_pass_id"),
                remarks=e.get("remarks"),
            )
            self.db.add(entry)
            if e.get("is_present"):
                present += 1

        roll_call.present_count = present
        roll_call.absent_count = len(entries) - present
        self.db.commit()
        self.db.refresh(roll_call)
        return roll_call

    # ── Visitor Management ─────────────────────────────────────────────────

    def register_visitor(self, data: Dict[str, Any]) -> HostelVisitorModel:
        obj = HostelVisitorModel(**data)
        obj.status = VisitorStatus.PENDING
        return self.visitor_repo.create(obj)

    def approve_visitor(
        self,
        visitor_id: str,
        approved_by: str,
        remarks: Optional[str],
    ) -> HostelVisitorModel:
        visitor = self.visitor_repo.get(visitor_id)
        if not visitor:
            raise ValueError("Visitor not found")
        if visitor.is_blacklisted:
            raise ValueError("Visitor is blacklisted and cannot be approved")
        visitor.status = VisitorStatus.APPROVED
        visitor.approved_by = approved_by
        visitor.approved_at = datetime.utcnow()
        visitor.approval_remarks = remarks
        return self.visitor_repo.save(visitor)

    def checkin_visitor(self, visitor_id: str) -> HostelVisitorModel:
        visitor = self.visitor_repo.get(visitor_id)
        if not visitor or visitor.status != VisitorStatus.APPROVED:
            raise ValueError("Visitor must be APPROVED before check-in")
        visitor.status = VisitorStatus.CHECKED_IN
        visitor.check_in_at = datetime.utcnow()
        return self.visitor_repo.save(visitor)

    def checkout_visitor(self, visitor_id: str) -> HostelVisitorModel:
        visitor = self.visitor_repo.get(visitor_id)
        if not visitor or visitor.status != VisitorStatus.CHECKED_IN:
            raise ValueError("Visitor is not checked in")
        visitor.status = VisitorStatus.CHECKED_OUT
        visitor.check_out_at = datetime.utcnow()
        return self.visitor_repo.save(visitor)

    def blacklist_visitor(
        self,
        visitor_id: str,
        reason: str,
        blacklisted_by: str,
    ) -> HostelVisitorModel:
        visitor = self.visitor_repo.get(visitor_id)
        if not visitor:
            raise ValueError("Visitor not found")
        visitor.is_blacklisted = True
        visitor.blacklist_reason = reason
        visitor.blacklisted_by = blacklisted_by
        visitor.blacklisted_at = datetime.utcnow()
        visitor.status = VisitorStatus.BLACKLISTED
        return self.visitor_repo.save(visitor)

    def list_visitors_by_student(
        self, student_id: str
    ) -> List[HostelVisitorModel]:
        return self.visitor_repo.list_by_student(student_id)

    def list_blacklisted_visitors(self) -> List[HostelVisitorModel]:
        return self.visitor_repo.list_blacklisted()

    # ── Incident Management ────────────────────────────────────────────────

    def report_incident(self, data: Dict[str, Any]) -> HostelIncidentModel:
        obj = HostelIncidentModel(**data)
        obj.status = IncidentStatus.OPEN
        return self.incident_repo.create(obj)

    def resolve_incident(
        self,
        incident_id: str,
        resolved_by: str,
        action_taken: str,
    ) -> HostelIncidentModel:
        incident = self.incident_repo.get(incident_id)
        if not incident:
            raise ValueError("Incident not found")
        incident.status = IncidentStatus.RESOLVED
        incident.resolved_by = resolved_by
        incident.resolved_at = datetime.utcnow()
        incident.action_taken = action_taken
        return self.incident_repo.save(incident)

    def list_open_incidents(self) -> List[HostelIncidentModel]:
        return self.incident_repo.list_open()

    # ── Clearance Engine ───────────────────────────────────────────────────

    def get_or_create_clearance(
        self, student_id: str, academic_session: str
    ) -> HostelClearanceModel:
        return self.clearance_repo.create_or_get(student_id, academic_session)

    def update_clearance_gate(
        self,
        student_id: str,
        academic_session: str,
        gate: str,
        value: bool,
        cleared_by: Optional[str] = None,
    ) -> HostelClearanceModel:
        """Update a specific clearance gate and recompute composite status."""
        clearance = self.clearance_repo.create_or_get(student_id, academic_session)
        allowed_gates = {
            "bed_returned",
            "mess_dues_cleared",
            "hostel_dues_cleared",
            "property_returned",
            "no_pending_incidents",
        }
        if gate not in allowed_gates:
            raise ValueError(f"Unknown clearance gate: {gate}")

        setattr(clearance, gate, value)
        clearance.cleared_by = cleared_by

        # Recompute composite
        all_clear = all(
            getattr(clearance, g) for g in allowed_gates
        )
        clearance.overall_status = (
            ClearanceStatus.CLEARED if all_clear else ClearanceStatus.PENDING
        )
        if all_clear:
            clearance.cleared_at = datetime.utcnow()

        return self.clearance_repo.save(clearance)

    def get_clearance(
        self, student_id: str, academic_session: str
    ) -> Optional[HostelClearanceModel]:
        return self.clearance_repo.get_by_student(student_id, academic_session)

    # ── Analytics Engine ───────────────────────────────────────────────────

    def get_occupancy_summary(self) -> Dict[str, Any]:
        """Aggregate building-level occupancy metrics."""
        buildings = self.building_repo.list_buildings()
        summary = []
        for b in buildings:
            rooms = self.building_repo.list_rooms_by_building(b.id)
            total_beds = sum(
                len(self.building_repo.list_beds_by_room(r.id)) for r in rooms
            )
            occupied = sum(
                len([
                    bed for bed in self.building_repo.list_beds_by_room(r.id)
                    if bed.status == BedStatus.OCCUPIED
                ])
                for r in rooms
            )
            summary.append({
                "building_id": b.id,
                "building_code": b.building_code,
                "name": b.name,
                "total_capacity": b.total_capacity,
                "total_beds": total_beds,
                "occupied_beds": occupied,
                "available_beds": total_beds - occupied,
                "occupancy_rate": round(occupied / total_beds * 100, 2) if total_beds else 0.0,
            })
        return {"buildings": summary}
