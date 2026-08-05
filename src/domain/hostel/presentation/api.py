"""
Phase 3.3 — Milestone 10: Hostel / Boarding Management Engine
REST API Router (/api/v1/hostel)

RBAC Protected:
  - Super Admin, Admin, Hostel Manager, Principal, Warden, Mess Manager, Teacher, Parent, Student
Tenant Resolution:
  - Exclusively resolved via TenantContext / JWT claims (never accepted from request payload)
"""

from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.unit_of_work import UnitOfWork

from src.domain.hostel.application.hostel_service import (
    HostelService, BuildingService, RoomService, AllocationService,
    TransferService, CheckInCheckOutService, VisitorService, LeaveService,
    AttendanceService, MessService, InventoryService, MaintenanceService,
    AnalyticsService, ParentPortalService
)

router = APIRouter(prefix="/api/v1/hostel", tags=["Hostel Management Engine V1"])


def get_uow() -> UnitOfWork:
    return UnitOfWork()


def get_current_claims(claims: dict = Depends(require_auth)) -> dict:
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    if tenant_id:
        TenantContext.set_tenant_id(tenant_id)
    user_id = claims.get("sub") or claims.get("user_id") or UserContext.get_user_id()
    if user_id:
        UserContext.set_user_id(user_id)
    return claims


# ── SCHEMAS ───────────────────────────────────────────────────────────────────

class CreateHostelRequest(BaseModel):
    name: str
    code: str
    hostel_type: str = "BOYS"
    capacity: int = 100
    warden_id: Optional[str] = None


class CreateBuildingRequest(BaseModel):
    hostel_id: str
    building_name: str
    building_code: str
    total_floors: int = 3


class CreateRoomRequest(BaseModel):
    hostel_id: str
    building_id: str
    floor_id: str
    room_number: str
    room_type: str = "DOUBLE"
    capacity: int = 2
    rent_per_term: float = 0.0


class CreateBedRequest(BaseModel):
    room_id: str
    bed_number: str


class AllocateBedRequest(BaseModel):
    student_id: str
    hostel_id: str
    building_id: str
    room_id: str
    bed_id: str


class TransferRoomRequest(BaseModel):
    allocation_id: str
    new_room_id: str
    new_bed_id: str
    reason: Optional[str] = None


class CheckInRequest(BaseModel):
    allocation_id: str
    remarks: Optional[str] = None


class CheckOutRequest(BaseModel):
    allocation_id: str
    leave_request_id: Optional[str] = None
    remarks: Optional[str] = None


class RecordVisitorRequest(BaseModel):
    student_id: str
    visitor_name: str
    visitor_phone: str
    relation: str
    purpose: Optional[str] = None


class ApplyLeaveRequest(BaseModel):
    student_id: str
    start_date: date
    end_date: date
    reason: str
    leave_type: str = "OUTING"


class RecordAttendanceRequest(BaseModel):
    student_id: str
    hostel_id: str
    room_id: str
    status: str = "PRESENT"
    remarks: Optional[str] = None


class CreateMessPlanRequest(BaseModel):
    plan_name: str
    plan_code: str
    monthly_cost: float = 0.0
    description: Optional[str] = None


class RecordMessAttendanceRequest(BaseModel):
    student_id: str
    meal_type: str = "LUNCH"
    scan_source: str = "RFID"


class AddInventoryRequest(BaseModel):
    hostel_id: str
    item_name: str
    item_code: str
    quantity: int = 1
    room_id: Optional[str] = None


class CreateMaintenanceRequest(BaseModel):
    hostel_id: str
    room_id: str
    issue_description: str
    priority: str = "MEDIUM"
    cost: float = 0.0


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

# 1. HOSTELS

@router.post("/hostels", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_hostel(
    payload: CreateHostelRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Principal"]))
):
    svc = HostelService(uow)
    return svc.create_hostel(
        name=payload.name,
        code=payload.code,
        hostel_type=payload.hostel_type,
        capacity=payload.capacity,
        warden_id=payload.warden_id
    )


@router.get("/hostels", response_model=List[dict])
def list_hostels(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = HostelService(uow)
    return svc.list_hostels()


# 2. BUILDINGS

@router.post("/buildings", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_building(
    payload: CreateBuildingRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager"]))
):
    svc = BuildingService(uow)
    return svc.create_building(
        hostel_id=payload.hostel_id,
        building_name=payload.building_name,
        building_code=payload.building_code,
        total_floors=payload.total_floors
    )


@router.get("/buildings", response_model=List[dict])
def list_buildings(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = BuildingService(uow)
    return svc.list_buildings()


# 3. ROOMS & BEDS

@router.post("/rooms", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_room(
    payload: CreateRoomRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager"]))
):
    svc = RoomService(uow)
    return svc.create_room(
        hostel_id=payload.hostel_id,
        building_id=payload.building_id,
        floor_id=payload.floor_id,
        room_number=payload.room_number,
        room_type=payload.room_type,
        capacity=payload.capacity,
        rent_per_term=payload.rent_per_term
    )


@router.get("/rooms", response_model=List[dict])
def list_rooms(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = RoomService(uow)
    return svc.list_rooms()


@router.post("/beds", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_bed(
    payload: CreateBedRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager"]))
):
    svc = RoomService(uow)
    return svc.create_bed(payload.room_id, payload.bed_number)


@router.get("/beds", response_model=List[dict])
def list_beds(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = RoomService(uow)
    return svc.list_beds()


# 4. ALLOCATIONS & TRANSFERS

@router.post("/allocations", response_model=dict, status_code=status.HTTP_201_CREATED)
def allocate_bed(
    payload: AllocateBedRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Warden"]))
):
    svc = AllocationService(uow)
    try:
        return svc.allocate_bed(
            student_id=payload.student_id,
            hostel_id=payload.hostel_id,
            building_id=payload.building_id,
            room_id=payload.room_id,
            bed_id=payload.bed_id
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/allocations/{id}", response_model=dict)
def deallocate_bed(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Warden"]))
):
    svc = AllocationService(uow)
    try:
        return svc.deallocate_bed(id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/transfers", response_model=dict)
def transfer_room(
    payload: TransferRoomRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Warden"]))
):
    svc = TransferService(uow)
    try:
        return svc.transfer_room(
            allocation_id=payload.allocation_id,
            new_room_id=payload.new_room_id,
            new_bed_id=payload.new_bed_id,
            reason=payload.reason
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 5. CHECK-IN / CHECK-OUT

@router.post("/checkin", response_model=dict)
def checkin(
    payload: CheckInRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Warden"]))
):
    svc = CheckInCheckOutService(uow)
    try:
        return svc.checkin(payload.allocation_id, payload.remarks)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/checkout", response_model=dict)
def checkout(
    payload: CheckOutRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Warden"]))
):
    svc = CheckInCheckOutService(uow)
    try:
        return svc.checkout(payload.allocation_id, payload.leave_request_id, payload.remarks)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 6. VISITORS

@router.post("/visitors", response_model=dict, status_code=status.HTTP_201_CREATED)
def record_visitor(
    payload: RecordVisitorRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Warden"]))
):
    svc = VisitorService(uow)
    return svc.record_visitor(
        student_id=payload.student_id,
        visitor_name=payload.visitor_name,
        visitor_phone=payload.visitor_phone,
        relation=payload.relation,
        purpose=payload.purpose
    )


@router.get("/visitors", response_model=List[dict])
def list_visitors(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = VisitorService(uow)
    return svc.list_visitors()


# 7. LEAVE REQUESTS

@router.post("/leave", response_model=dict, status_code=status.HTTP_201_CREATED)
def apply_leave(
    payload: ApplyLeaveRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = LeaveService(uow)
    return svc.apply_leave(
        student_id=payload.student_id,
        start_date=payload.start_date,
        end_date=payload.end_date,
        reason=payload.reason,
        leave_type=payload.leave_type
    )


@router.post("/leave/{id}/approve", response_model=dict)
def approve_leave(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Warden"]))
):
    svc = LeaveService(uow)
    approved_by = claims.get("sub") or claims.get("user_id") or "warden"
    try:
        return svc.approve_leave(id, approved_by)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# 8. ATTENDANCE

@router.post("/attendance", response_model=dict, status_code=status.HTTP_201_CREATED)
def record_attendance(
    payload: RecordAttendanceRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Warden"]))
):
    svc = AttendanceService(uow)
    return svc.record_curfew_attendance(
        student_id=payload.student_id,
        hostel_id=payload.hostel_id,
        room_id=payload.room_id,
        status=payload.status,
        remarks=payload.remarks
    )


@router.get("/attendance", response_model=List[dict])
def list_attendance(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = AttendanceService(uow)
    return svc.list_attendance()


# 9. MESS

@router.post("/mess/plans", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_mess_plan(
    payload: CreateMessPlanRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Mess Manager"]))
):
    svc = MessService(uow)
    return svc.create_mess_plan(
        plan_name=payload.plan_name,
        plan_code=payload.plan_code,
        monthly_cost=payload.monthly_cost,
        description=payload.description
    )


@router.post("/mess/attendance", response_model=dict, status_code=status.HTTP_201_CREATED)
def record_mess_attendance(
    payload: RecordMessAttendanceRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = MessService(uow)
    return svc.record_mess_attendance(
        student_id=payload.student_id,
        meal_type=payload.meal_type,
        scan_source=payload.scan_source
    )


# 10. INVENTORY & MAINTENANCE

@router.post("/inventory", response_model=dict, status_code=status.HTTP_201_CREATED)
def add_inventory(
    payload: AddInventoryRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Warden"]))
):
    svc = InventoryService(uow)
    return svc.add_inventory(
        hostel_id=payload.hostel_id,
        item_name=payload.item_name,
        item_code=payload.item_code,
        quantity=payload.quantity,
        room_id=payload.room_id
    )


@router.get("/inventory", response_model=List[dict])
def list_inventory(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = InventoryService(uow)
    return svc.list_inventory()


@router.post("/maintenance", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_maintenance(
    payload: CreateMaintenanceRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Warden"]))
):
    svc = MaintenanceService(uow)
    return svc.create_maintenance(
        hostel_id=payload.hostel_id,
        room_id=payload.room_id,
        issue_description=payload.issue_description,
        priority=payload.priority,
        cost=payload.cost
    )


@router.get("/maintenance", response_model=List[dict])
def list_maintenances(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = MaintenanceService(uow)
    return svc.list_maintenances()


# 11. ANALYTICS

@router.get("/analytics/dashboard", response_model=dict)
def get_analytics_dashboard(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Principal"]))
):
    svc = AnalyticsService(uow)
    return svc.get_dashboard_analytics()


@router.get("/analytics/occupancy", response_model=dict)
def get_analytics_occupancy(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Principal"]))
):
    svc = AnalyticsService(uow)
    return svc.get_occupancy_analytics()


@router.get("/analytics/mess", response_model=dict)
def get_analytics_mess(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "Hostel Manager", "Principal", "Mess Manager"]))
):
    svc = AnalyticsService(uow)
    return svc.get_mess_analytics()


# 12. PARENT PORTAL

@router.get("/portal/student/{id}/hostel", response_model=dict)
def get_parent_portal_hostel_details(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ParentPortalService(uow)
    return svc.get_student_hostel_details(id)
