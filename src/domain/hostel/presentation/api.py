"""
Phase 3E-C: Hostel Management Engine – REST API (26 endpoints)
"""

import json
from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.shared.events.outbox import SessionLocal
from src.domain.hostel.application.services import HostelService
from src.domain.hostel.presentation.schemas import (
    BuildingCreateRequest, BuildingResponse,
    RoomCreateRequest, RoomResponse,
    BedCreateRequest, BedResponse,
    AllocationRequest, AllocationResponse,
    AllocationHistoryResponse,
    TransferRequest, VacateRequest,
    MessCreateRequest, MessResponse,
    MessAttendanceRequest, MessAttendanceResponse,
    NightPassRequest, NightPassApprovalRequest, NightPassRejectRequest, NightPassResponse,
    GateScanRequest, GateScanResponse,
    RollCallRequest, RollCallResponse,
    VisitorRegisterRequest, VisitorApproveRequest, VisitorBlacklistRequest, VisitorResponse,
    IncidentReportRequest, IncidentResolveRequest, IncidentResponse,
    ClearanceGateUpdateRequest, ClearanceResponse,
    OccupancySummaryResponse,
)

router = APIRouter(prefix="/hostel", tags=["Hostel"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_service(db: Session = Depends(get_db)) -> HostelService:
    return HostelService(db)


# ── Buildings ─────────────────────────────────────────────────────────────────

@router.post("/buildings", response_model=BuildingResponse, status_code=201)
def create_building(
    payload: BuildingCreateRequest,
    svc: HostelService = Depends(get_service),
):
    return svc.create_building(payload.model_dump())


@router.get("/buildings", response_model=List[BuildingResponse])
def list_buildings(svc: HostelService = Depends(get_service)):
    return svc.list_buildings()


@router.get("/buildings/{building_id}", response_model=BuildingResponse)
def get_building(
    building_id: str,
    svc: HostelService = Depends(get_service),
):
    obj = svc.get_building(building_id)
    if not obj:
        raise HTTPException(404, "Building not found")
    return obj


# ── Rooms ─────────────────────────────────────────────────────────────────────

@router.post("/rooms", response_model=RoomResponse, status_code=201)
def create_room(
    payload: RoomCreateRequest,
    svc: HostelService = Depends(get_service),
):
    return svc.create_room(payload.model_dump())


@router.get("/buildings/{building_id}/rooms", response_model=List[RoomResponse])
def list_rooms(
    building_id: str,
    svc: HostelService = Depends(get_service),
):
    return svc.list_rooms(building_id)


# ── Beds ──────────────────────────────────────────────────────────────────────

@router.post("/beds", response_model=BedResponse, status_code=201)
def create_bed(
    payload: BedCreateRequest,
    svc: HostelService = Depends(get_service),
):
    return svc.create_bed(payload.model_dump())


@router.get("/beds/available", response_model=List[BedResponse])
def list_available_beds(
    building_id: Optional[str] = Query(None),
    svc: HostelService = Depends(get_service),
):
    return svc.list_available_beds(building_id)


# ── Allocations ───────────────────────────────────────────────────────────────

@router.post("/allocations", response_model=AllocationResponse, status_code=201)
def allocate_bed(
    payload: AllocationRequest,
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.allocate_bed(
            student_id=payload.student_id,
            bed_id=payload.bed_id,
            academic_session=payload.academic_session,
            mess_id=payload.mess_id,
            allocated_by=payload.allocated_by,
            notes=payload.notes,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/allocations/{allocation_id}/transfer", response_model=AllocationResponse)
def transfer_bed(
    allocation_id: str,
    payload: TransferRequest,
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.transfer_bed(
            allocation_id=allocation_id,
            new_bed_id=payload.new_bed_id,
            performed_by=payload.performed_by,
            reason=payload.reason,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/allocations/vacate/{student_id}", response_model=AllocationResponse)
def vacate_bed(
    student_id: str,
    payload: VacateRequest,
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.vacate_bed(
            student_id=student_id,
            performed_by=payload.performed_by,
            reason=payload.reason,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/allocations/history/{student_id}", response_model=List[AllocationHistoryResponse])
def allocation_history(
    student_id: str,
    svc: HostelService = Depends(get_service),
):
    return svc.get_allocation_history(student_id)


# ── Mess ───────────────────────────────────────────────────────────────────────

@router.post("/messes", response_model=MessResponse, status_code=201)
def create_mess(
    payload: MessCreateRequest,
    svc: HostelService = Depends(get_service),
):
    return svc.create_mess(payload.model_dump())


@router.get("/messes", response_model=List[MessResponse])
def list_messes(svc: HostelService = Depends(get_service)):
    return svc.mess_repo.list_messes()


@router.post("/mess/attendance", response_model=MessAttendanceResponse, status_code=201)
def record_mess_attendance(
    payload: MessAttendanceRequest,
    svc: HostelService = Depends(get_service),
):
    data = payload.model_dump()
    data["meal_type"] = data["meal_type"].value if hasattr(data["meal_type"], "value") else data["meal_type"]
    return svc.record_mess_attendance(data)


# ── Night Pass ────────────────────────────────────────────────────────────────

@router.post("/night-passes", response_model=NightPassResponse, status_code=201)
def request_night_pass(
    payload: NightPassRequest,
    svc: HostelService = Depends(get_service),
):
    return svc.request_night_pass(payload.model_dump())


@router.post("/night-passes/{pass_id}/parent-approve", response_model=NightPassResponse)
def parent_approve_night_pass(
    pass_id: str,
    guardian_id: str = Query(...),
    payload: NightPassApprovalRequest = NightPassApprovalRequest(),
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.parent_approve_night_pass(pass_id, guardian_id, payload.remarks)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/night-passes/{pass_id}/warden-approve", response_model=NightPassResponse)
def warden_approve_night_pass(
    pass_id: str,
    warden_id: str = Query(...),
    payload: NightPassApprovalRequest = NightPassApprovalRequest(),
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.warden_approve_night_pass(pass_id, warden_id, payload.remarks)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/night-passes/{pass_id}/activate", response_model=NightPassResponse)
def activate_night_pass(
    pass_id: str,
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.activate_night_pass(pass_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/night-passes/{pass_id}/return", response_model=NightPassResponse)
def return_night_pass(
    pass_id: str,
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.return_from_night_pass(pass_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/night-passes/{pass_id}/reject", response_model=NightPassResponse)
def reject_night_pass(
    pass_id: str,
    payload: NightPassRejectRequest,
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.reject_night_pass(pass_id, payload.reason)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/night-passes/pending", response_model=List[NightPassResponse])
def list_pending_passes(svc: HostelService = Depends(get_service)):
    return svc.list_pending_night_passes()


@router.get("/night-passes/student/{student_id}", response_model=List[NightPassResponse])
def student_night_passes(
    student_id: str,
    svc: HostelService = Depends(get_service),
):
    return svc.get_student_night_passes(student_id)


# ── Gate Scans ────────────────────────────────────────────────────────────────

@router.post("/gate/scan", response_model=GateScanResponse, status_code=201)
def record_gate_scan(
    payload: GateScanRequest,
    svc: HostelService = Depends(get_service),
):
    data = payload.model_dump()
    return svc.record_gate_scan(data)


@router.get("/gate/scans/student/{student_id}", response_model=List[GateScanResponse])
def student_gate_scans(
    student_id: str,
    svc: HostelService = Depends(get_service),
):
    return svc.get_student_gate_scans(student_id)


# ── Roll Call ─────────────────────────────────────────────────────────────────

@router.post("/roll-call", response_model=RollCallResponse, status_code=201)
def conduct_roll_call(
    payload: RollCallRequest,
    svc: HostelService = Depends(get_service),
):
    entries = [e.model_dump() for e in payload.entries]
    return svc.conduct_roll_call(
        building_id=payload.building_id,
        conducted_by=payload.conducted_by,
        entries=entries,
    )


# ── Visitors ──────────────────────────────────────────────────────────────────

@router.post("/visitors", response_model=VisitorResponse, status_code=201)
def register_visitor(
    payload: VisitorRegisterRequest,
    svc: HostelService = Depends(get_service),
):
    return svc.register_visitor(payload.model_dump())


@router.post("/visitors/{visitor_id}/approve", response_model=VisitorResponse)
def approve_visitor(
    visitor_id: str,
    payload: VisitorApproveRequest,
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.approve_visitor(visitor_id, payload.approved_by, payload.remarks)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/visitors/{visitor_id}/checkin", response_model=VisitorResponse)
def checkin_visitor(
    visitor_id: str,
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.checkin_visitor(visitor_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/visitors/{visitor_id}/checkout", response_model=VisitorResponse)
def checkout_visitor(
    visitor_id: str,
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.checkout_visitor(visitor_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/visitors/{visitor_id}/blacklist", response_model=VisitorResponse)
def blacklist_visitor(
    visitor_id: str,
    payload: VisitorBlacklistRequest,
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.blacklist_visitor(visitor_id, payload.reason, payload.blacklisted_by)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/visitors/blacklisted", response_model=List[VisitorResponse])
def blacklisted_visitors(svc: HostelService = Depends(get_service)):
    return svc.list_blacklisted_visitors()


@router.get("/visitors/student/{student_id}", response_model=List[VisitorResponse])
def student_visitors(
    student_id: str,
    svc: HostelService = Depends(get_service),
):
    return svc.list_visitors_by_student(student_id)


# ── Incidents ─────────────────────────────────────────────────────────────────

@router.post("/incidents", response_model=IncidentResponse, status_code=201)
def report_incident(
    payload: IncidentReportRequest,
    svc: HostelService = Depends(get_service),
):
    data = payload.model_dump()
    data["involved_student_ids"] = json.dumps(data.get("involved_student_ids") or [])
    data["severity"] = data["severity"].value if hasattr(data["severity"], "value") else data["severity"]
    return svc.report_incident(data)


@router.post("/incidents/{incident_id}/resolve", response_model=IncidentResponse)
def resolve_incident(
    incident_id: str,
    payload: IncidentResolveRequest,
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.resolve_incident(incident_id, payload.resolved_by, payload.action_taken)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/incidents/open", response_model=List[IncidentResponse])
def open_incidents(svc: HostelService = Depends(get_service)):
    return svc.list_open_incidents()


# ── Clearance ─────────────────────────────────────────────────────────────────

@router.get("/clearance/{student_id}", response_model=ClearanceResponse)
def get_clearance(
    student_id: str,
    academic_session: str = Query(...),
    svc: HostelService = Depends(get_service),
):
    obj = svc.get_or_create_clearance(student_id, academic_session)
    return obj


@router.patch("/clearance/{student_id}", response_model=ClearanceResponse)
def update_clearance_gate(
    student_id: str,
    academic_session: str = Query(...),
    payload: ClearanceGateUpdateRequest = ...,
    svc: HostelService = Depends(get_service),
):
    try:
        return svc.update_clearance_gate(
            student_id=student_id,
            academic_session=academic_session,
            gate=payload.gate,
            value=payload.value,
            cleared_by=payload.cleared_by,
        )
    except ValueError as e:
        raise HTTPException(400, str(e))


# ── Analytics ─────────────────────────────────────────────────────────────────

@router.get("/analytics/occupancy", response_model=OccupancySummaryResponse)
def occupancy_summary(svc: HostelService = Depends(get_service)):
    return svc.get_occupancy_summary()
