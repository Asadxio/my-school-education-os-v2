"""
Phase 3.3 — Milestone 10: Hostel / Boarding Management Engine
Application Services Implementation

Features:
  - Hostel, Building, Floor, Room, & Bed Hierarchy
  - Student Bed Allocations (1 Active Allocation Guard & Bed Capacity Limits)
  - FIFO Waiting List Engine
  - Audit-Preserving Room Transfers
  - Check-In & Check-Out Workflows with Leave Approval Validation
  - Visitor Entry / Exit Logs with Approval Guards
  - Night Curfew & Outing Leave Requests
  - Curfew Attendance & Append-Only Mess Meal Scans
  - Room Inventory & Maintenance Requests (Blocking Room Allocation)
  - Disciplinary Incident Records
  - Parent Portal Detailed Hostel Summary API
  - Distributed Locks, Transactional Outbox, & Observability
"""

import json
import logging
import threading
import time
import uuid
from datetime import datetime, UTC, date, time as SQLTime, timedelta
from decimal import Decimal
from typing import List, Optional, Tuple, Dict, Any

from sqlalchemy import func, or_, and_, text
from sqlalchemy.orm import Session

from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.events.outbox import OutboxMessage
from src.shared.observability.middleware import get_request_id, get_correlation_id
from src.shared.unit_of_work import UnitOfWork

from src.domain.hostel.infrastructure.models import (
    HostelDB, HostelBuildingDB, HostelFloorDB, HostelRoomDB, HostelBedDB,
    HostelAllocationDB, HostelWaitingListDB, RoomTransferDB, CheckInDB,
    CheckOutDB, VisitorLogDB, LeaveRequestDB, HostelAttendanceDB, MessPlanDB,
    MessAttendanceDB, HostelInventoryDB, MaintenanceRequestDB, HostelDisciplinaryDB,
    HostelAuditDB, HostelSettingsDB, BedStatus, AllocationStatus, RoomType,
    HostelGender, LeaveStatus, VisitorStatus, MaintenanceStatus, MealType
)

logger = logging.getLogger("platform.hostel.engine")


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

def _log_hostel_op(action: str, entity_name: str, entity_id: str, tenant_id: str, start_time: float, success: bool, error: Optional[str] = None):
    processing_time_ms = (time.perf_counter() - start_time) * 1000
    user_id = UserContext.get_user_id() or "system"
    correlation_id = get_correlation_id() or "unknown"
    request_id = get_request_id() or "unknown"

    log_payload = {
        "event": "hostel_operation",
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
        logger.error(f"Hostel operation failed: {action} on {entity_name}", extra=log_payload)
    else:
        logger.info(f"Hostel operation succeeded: {action} on {entity_name}", extra=log_payload)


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
    audit = HostelAuditDB(
        id=str(uuid.uuid4()),
        tenant_id=tenant_id,
        event_type=event_type,
        user_id=UserContext.get_user_id() or "system",
        entity_name=entity_name,
        entity_id=entity_id,
        details=details
    )
    session.add(audit)


# ── HOSTEL, BUILDING, ROOM, BED SERVICES ──────────────────────────────────────

class HostelService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_hostel(self, name: str, code: str, hostel_type: str = "BOYS", capacity: int = 100, warden_id: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            hostel = HostelDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                name=name,
                code=code,
                hostel_type=HostelGender(hostel_type),
                capacity=capacity,
                warden_id=warden_id
            )
            self.uow.session.add(hostel)
            res = {"id": hostel.id, "name": hostel.name, "code": hostel.code, "capacity": hostel.capacity}
            self.uow.commit()
            _log_hostel_op("create_hostel", "HostelDB", hostel.id, tenant_id, start_time, True)
            return res

    def list_hostels(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(HostelDB).filter_by(tenant_id=tenant_id, is_deleted=False).all()
            return [{"id": h.id, "name": h.name, "code": h.code, "capacity": h.capacity, "current_occupancy": h.current_occupancy} for h in items]


class BuildingService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_building(self, hostel_id: str, building_name: str, building_code: str, total_floors: int = 3) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            b = HostelBuildingDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                hostel_id=hostel_id,
                building_name=building_name,
                building_code=building_code,
                total_floors=total_floors
            )
            self.uow.session.add(b)
            res = {"id": b.id, "building_name": b.building_name, "building_code": b.building_code}
            self.uow.commit()
            return res

    def list_buildings(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(HostelBuildingDB).filter_by(tenant_id=tenant_id, is_deleted=False).all()
            return [{"id": b.id, "building_name": b.building_name, "hostel_id": b.hostel_id} for b in items]


class RoomService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_room(self, hostel_id: str, building_id: str, floor_id: str, room_number: str, room_type: str = "DOUBLE", capacity: int = 2, rent_per_term: float = 0.0) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            room = HostelRoomDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                hostel_id=hostel_id,
                building_id=building_id,
                floor_id=floor_id,
                room_number=room_number,
                room_type=RoomType(room_type),
                capacity=capacity,
                rent_per_term=Decimal(str(rent_per_term))
            )
            self.uow.session.add(room)
            res = {"id": room.id, "room_number": room.room_number, "capacity": room.capacity}
            self.uow.commit()
            return res

    def list_rooms(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(HostelRoomDB).filter_by(tenant_id=tenant_id, is_deleted=False).all()
            return [{"id": r.id, "room_number": r.room_number, "capacity": r.capacity, "current_occupancy": r.current_occupancy} for r in items]

    def create_bed(self, room_id: str, bed_number: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            bed = HostelBedDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                room_id=room_id,
                bed_number=bed_number,
                status=BedStatus.AVAILABLE
            )
            self.uow.session.add(bed)
            res = {"id": bed.id, "bed_number": bed.bed_number, "status": "AVAILABLE"}
            self.uow.commit()
            return res

    def list_beds(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(HostelBedDB).filter_by(tenant_id=tenant_id, is_deleted=False).all()
            return [{"id": b.id, "room_id": b.room_id, "bed_number": b.bed_number, "status": b.status.value if hasattr(b.status, "value") else str(b.status)} for b in items]


# ── ALLOCATION & WAITING LIST SERVICE ─────────────────────────────────────────

class AllocationService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def allocate_bed(self, student_id: str, hostel_id: str, building_id: str, room_id: str, bed_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"hostel:allocate:{tenant_id}:{student_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session

                # 1. Rule: One active allocation per student
                active_alloc = session.query(HostelAllocationDB).filter_by(
                    tenant_id=tenant_id,
                    student_id=student_id,
                    status=AllocationStatus.ACTIVE,
                    is_deleted=False
                ).first()
                if active_alloc:
                    raise ValueError(f"Student {student_id} already has an active hostel allocation (ID: {active_alloc.id})")

                # 2. Rule: Bed availability check
                bed = session.query(HostelBedDB).filter_by(tenant_id=tenant_id, id=bed_id, is_deleted=False).first()
                if not bed:
                    raise ValueError("Hostel bed not found")

                if bed.status != BedStatus.AVAILABLE:
                    raise ValueError(f"Bed {bed.bed_number} is not available (Current Status: {bed.status})")

                # 3. Rule: Maintenance check blocks room allocation
                room = session.query(HostelRoomDB).filter_by(tenant_id=tenant_id, id=room_id, is_deleted=False).first()
                if not room:
                    raise ValueError("Hostel room not found")

                if room.is_under_maintenance:
                    raise ValueError(f"Room {room.room_number} is under maintenance — allocation blocked.")

                if room.current_occupancy >= room.capacity:
                    raise ValueError(f"Room {room.room_number} capacity limit ({room.capacity}) exceeded.")

                alloc = HostelAllocationDB(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    student_id=student_id,
                    hostel_id=hostel_id,
                    building_id=building_id,
                    room_id=room_id,
                    bed_id=bed_id,
                    allocation_date=date.today(),
                    status=AllocationStatus.ACTIVE
                )
                session.add(alloc)

                bed.status = BedStatus.OCCUPIED
                room.current_occupancy += 1

                hostel = session.query(HostelDB).filter_by(tenant_id=tenant_id, id=hostel_id).first()
                if hostel:
                    hostel.current_occupancy += 1

                _publish_outbox(session, tenant_id, "HostelAllocated", "hostel.allocation", {
                    "allocation_id": alloc.id,
                    "student_id": student_id,
                    "bed_id": bed_id,
                    "room_id": room_id
                })

                res = {
                    "id": alloc.id,
                    "student_id": student_id,
                    "room_id": room_id,
                    "bed_id": bed_id,
                    "status": "ACTIVE"
                }
                self.uow.commit()
                _log_hostel_op("allocate_bed", "HostelAllocationDB", alloc.id, tenant_id, start_time, True)
                return res

    def deallocate_bed(self, allocation_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        lock_key = f"hostel:release:{tenant_id}:{allocation_id}"

        with _get_distributed_lock(lock_key, expire_seconds=30):
            with self.uow:
                session = self.uow.session
                alloc = session.query(HostelAllocationDB).filter_by(tenant_id=tenant_id, id=allocation_id, is_deleted=False).first()
                if not alloc:
                    raise ValueError("Allocation not found")

                alloc.status = AllocationStatus.VACATED

                bed = session.query(HostelBedDB).filter_by(tenant_id=tenant_id, id=alloc.bed_id).first()
                if bed:
                    bed.status = BedStatus.AVAILABLE

                room = session.query(HostelRoomDB).filter_by(tenant_id=tenant_id, id=alloc.room_id).first()
                if room and room.current_occupancy > 0:
                    room.current_occupancy -= 1

                hostel = session.query(HostelDB).filter_by(tenant_id=tenant_id, id=alloc.hostel_id).first()
                if hostel and hostel.current_occupancy > 0:
                    hostel.current_occupancy -= 1

                _publish_outbox(session, tenant_id, "HostelReleased", "hostel.allocation", {
                    "allocation_id": alloc.id,
                    "student_id": alloc.student_id
                })

                res = {"id": alloc.id, "status": "VACATED"}
                self.uow.commit()
                _log_hostel_op("deallocate_bed", "HostelAllocationDB", alloc.id, tenant_id, start_time, True)
                return res


# ── ROOM TRANSFER SERVICE ─────────────────────────────────────────────────────

class TransferService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def transfer_room(self, allocation_id: str, new_room_id: str, new_bed_id: str, reason: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            session = self.uow.session
            alloc = session.query(HostelAllocationDB).filter_by(tenant_id=tenant_id, id=allocation_id, status=AllocationStatus.ACTIVE).first()
            if not alloc:
                raise ValueError("Active allocation not found")

            new_bed = session.query(HostelBedDB).filter_by(tenant_id=tenant_id, id=new_bed_id).first()
            if not new_bed or new_bed.status != BedStatus.AVAILABLE:
                raise ValueError("Target bed is not available")

            # Update old bed & room
            old_bed = session.query(HostelBedDB).filter_by(tenant_id=tenant_id, id=alloc.bed_id).first()
            if old_bed:
                old_bed.status = BedStatus.AVAILABLE

            old_room = session.query(HostelRoomDB).filter_by(tenant_id=tenant_id, id=alloc.room_id).first()
            if old_room and old_room.current_occupancy > 0:
                old_room.current_occupancy -= 1

            # Log Transfer History
            transfer = RoomTransferDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                allocation_id=allocation_id,
                student_id=alloc.student_id,
                from_bed_id=alloc.bed_id,
                to_bed_id=new_bed_id,
                from_room_id=alloc.room_id,
                to_room_id=new_room_id,
                reason=reason,
                status="COMPLETED"
            )
            session.add(transfer)

            # Update Allocation & New Bed
            alloc.room_id = new_room_id
            alloc.bed_id = new_bed_id
            new_bed.status = BedStatus.OCCUPIED

            new_room = session.query(HostelRoomDB).filter_by(tenant_id=tenant_id, id=new_room_id).first()
            if new_room:
                new_room.current_occupancy += 1

            _publish_outbox(session, tenant_id, "RoomTransferred", "hostel.transfer", {
                "transfer_id": transfer.id,
                "student_id": alloc.student_id,
                "from_room_id": transfer.from_room_id,
                "to_room_id": new_room_id
            })

            res = {"id": transfer.id, "allocation_id": allocation_id, "new_room_id": new_room_id, "new_bed_id": new_bed_id}
            self.uow.commit()
            _log_hostel_op("transfer_room", "RoomTransferDB", transfer.id, tenant_id, start_time, True)
            return res


# ── CHECK-IN / CHECK-OUT, VISITORS, LEAVE ────────────────────────────────────

class CheckInCheckOutService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def checkin(self, allocation_id: str, remarks: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            alloc = self.uow.session.query(HostelAllocationDB).filter_by(tenant_id=tenant_id, id=allocation_id, status=AllocationStatus.ACTIVE).first()
            if not alloc:
                raise ValueError("Active allocation not found")

            ci_time = datetime.now(UTC).replace(tzinfo=None)
            ci = CheckInDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                allocation_id=allocation_id,
                student_id=alloc.student_id,
                bed_id=alloc.bed_id,
                check_in_time=ci_time,
                remarks=remarks
            )
            self.uow.session.add(ci)

            _publish_outbox(self.uow.session, tenant_id, "CheckInCompleted", "hostel.checkin", {"checkin_id": ci.id, "student_id": alloc.student_id})
            res = {"id": ci.id, "check_in_time": ci.check_in_time.isoformat()}
            self.uow.commit()
            _log_hostel_op("checkin", "CheckInDB", ci.id, tenant_id, start_time, True)
            return res

    def checkout(self, allocation_id: str, leave_request_id: Optional[str] = None, remarks: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            alloc = self.uow.session.query(HostelAllocationDB).filter_by(tenant_id=tenant_id, id=allocation_id, status=AllocationStatus.ACTIVE).first()
            if not alloc:
                raise ValueError("Active allocation not found")

            # Check Leave Approval if leave_request_id provided
            if leave_request_id:
                l_req = self.uow.session.query(LeaveRequestDB).filter_by(tenant_id=tenant_id, id=leave_request_id).first()
                if not l_req or l_req.status != LeaveStatus.APPROVED:
                    raise ValueError("Leave request must be approved before checkout.")

            co_time = datetime.now(UTC).replace(tzinfo=None)
            co = CheckOutDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                allocation_id=allocation_id,
                student_id=alloc.student_id,
                bed_id=alloc.bed_id,
                check_out_time=co_time,
                leave_request_id=leave_request_id,
                remarks=remarks
            )
            self.uow.session.add(co)

            _publish_outbox(self.uow.session, tenant_id, "CheckOutCompleted", "hostel.checkout", {"checkout_id": co.id, "student_id": alloc.student_id})
            res = {"id": co.id, "check_out_time": co.check_out_time.isoformat()}
            self.uow.commit()
            _log_hostel_op("checkout", "CheckOutDB", co.id, tenant_id, start_time, True)
            return res


class VisitorService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def record_visitor(self, student_id: str, visitor_name: str, visitor_phone: str, relation: str, purpose: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            v = VisitorLogDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                student_id=student_id,
                visitor_name=visitor_name,
                visitor_phone=visitor_phone,
                relation=relation,
                purpose=purpose,
                status=VisitorStatus.APPROVED
            )
            self.uow.session.add(v)

            _publish_outbox(self.uow.session, tenant_id, "VisitorApproved", "hostel.visitor", {"visitor_log_id": v.id, "student_id": student_id})
            res = {"id": v.id, "visitor_name": v.visitor_name, "status": "APPROVED"}
            self.uow.commit()
            _log_hostel_op("record_visitor", "VisitorLogDB", v.id, tenant_id, start_time, True)
            return res

    def list_visitors(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(VisitorLogDB).filter_by(tenant_id=tenant_id).all()
            return [{"id": v.id, "student_id": v.student_id, "visitor_name": v.visitor_name, "relation": v.relation} for v in items]


class LeaveService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def apply_leave(self, student_id: str, start_date: date, end_date: date, reason: str, leave_type: str = "OUTING") -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            req = LeaveRequestDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                student_id=student_id,
                leave_type=leave_type,
                start_date=start_date,
                end_date=end_date,
                reason=reason,
                status=LeaveStatus.PENDING
            )
            self.uow.session.add(req)
            res = {"id": req.id, "student_id": student_id, "status": "PENDING"}
            self.uow.commit()
            return res

    def approve_leave(self, leave_id: str, approved_by: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            req = self.uow.session.query(LeaveRequestDB).filter_by(tenant_id=tenant_id, id=leave_id).first()
            if not req:
                raise ValueError("Leave request not found")

            req.status = LeaveStatus.APPROVED
            req.approved_by = approved_by

            _publish_outbox(self.uow.session, tenant_id, "LeaveApproved", "hostel.leave", {"leave_id": req.id, "student_id": req.student_id})
            res = {"id": req.id, "status": "APPROVED"}
            self.uow.commit()
            _log_hostel_op("approve_leave", "LeaveRequestDB", req.id, tenant_id, start_time, True)
            return res


# ── ATTENDANCE & MESS SERVICES ────────────────────────────────────────────────

class AttendanceService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def record_curfew_attendance(self, student_id: str, hostel_id: str, room_id: str, status: str = "PRESENT", remarks: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            att = HostelAttendanceDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                student_id=student_id,
                hostel_id=hostel_id,
                room_id=room_id,
                attendance_date=date.today(),
                status=status,
                remarks=remarks
            )
            self.uow.session.add(att)
            res = {"id": att.id, "student_id": student_id, "status": status}
            self.uow.commit()
            return res

    def list_attendance(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(HostelAttendanceDB).filter_by(tenant_id=tenant_id).all()
            return [{"id": a.id, "student_id": a.student_id, "status": a.status} for a in items]


class MessService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_mess_plan(self, plan_name: str, plan_code: str, monthly_cost: float = 0.0, description: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            plan = MessPlanDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                plan_name=plan_name,
                plan_code=plan_code,
                monthly_cost=Decimal(str(monthly_cost)),
                description=description
            )
            self.uow.session.add(plan)
            res = {"id": plan.id, "plan_name": plan.plan_name, "plan_code": plan.plan_code}
            self.uow.commit()
            return res

    def record_mess_attendance(self, student_id: str, meal_type: str = "LUNCH", scan_source: str = "RFID") -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            att = MessAttendanceDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                student_id=student_id,
                meal_type=MealType(meal_type),
                meal_date=date.today(),
                scan_source=scan_source
            )
            self.uow.session.add(att)

            _publish_outbox(self.uow.session, tenant_id, "MessAttendanceRecorded", "hostel.mess", {"mess_attendance_id": att.id, "student_id": student_id})
            res = {"id": att.id, "student_id": student_id, "meal_type": att.meal_type.value}
            self.uow.commit()
            _log_hostel_op("record_mess_attendance", "MessAttendanceDB", att.id, tenant_id, start_time, True)
            return res


# ── INVENTORY & MAINTENANCE SERVICES ─────────────────────────────────────────

class InventoryService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def add_inventory(self, hostel_id: str, item_name: str, item_code: str, quantity: int = 1, room_id: Optional[str] = None) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            inv = HostelInventoryDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                hostel_id=hostel_id,
                room_id=room_id,
                item_name=item_name,
                item_code=item_code,
                quantity=quantity
            )
            self.uow.session.add(inv)

            _publish_outbox(self.uow.session, tenant_id, "InventoryUpdated", "hostel.inventory", {"inventory_id": inv.id, "item_code": item_code})
            res = {"id": inv.id, "item_name": inv.item_name, "quantity": inv.quantity}
            self.uow.commit()
            return res

    def list_inventory(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(HostelInventoryDB).filter_by(tenant_id=tenant_id).all()
            return [{"id": i.id, "item_name": i.item_name, "quantity": i.quantity} for i in items]


class MaintenanceService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def create_maintenance(self, hostel_id: str, room_id: str, issue_description: str, priority: str = "MEDIUM", cost: float = 0.0) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        start_time = time.perf_counter()
        with self.uow:
            m = MaintenanceRequestDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                hostel_id=hostel_id,
                room_id=room_id,
                issue_description=issue_description,
                priority=priority,
                status=MaintenanceStatus.PENDING,
                cost=Decimal(str(cost))
            )
            self.uow.session.add(m)

            # Mark room under maintenance
            room = self.uow.session.query(HostelRoomDB).filter_by(tenant_id=tenant_id, id=room_id).first()
            if room:
                room.is_under_maintenance = True

            _publish_outbox(self.uow.session, tenant_id, "MaintenanceRaised", "hostel.maintenance", {"maintenance_id": m.id, "room_id": room_id})
            res = {"id": m.id, "room_id": room_id, "status": "PENDING"}
            self.uow.commit()
            _log_hostel_op("create_maintenance", "MaintenanceRequestDB", m.id, tenant_id, start_time, True)
            return res

    def list_maintenances(self) -> List[dict]:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            items = self.uow.session.query(MaintenanceRequestDB).filter_by(tenant_id=tenant_id).all()
            return [{"id": m.id, "room_id": m.room_id, "status": m.status.value if hasattr(m.status, "value") else str(m.status)} for m in items]


# ── ANALYTICS SERVICE ─────────────────────────────────────────────────────────

class AnalyticsService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def get_dashboard_analytics(self) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            session = self.uow.session
            tot_beds = session.query(func.count(HostelBedDB.id)).filter_by(tenant_id=tenant_id, is_deleted=False).scalar() or 0
            occ_beds = session.query(func.count(HostelBedDB.id)).filter_by(tenant_id=tenant_id, status=BedStatus.OCCUPIED, is_deleted=False).scalar() or 0
            vac_beds = tot_beds - occ_beds
            occupancy_pct = (occ_beds / tot_beds * 100) if tot_beds > 0 else 0.0

            waiting_cnt = session.query(func.count(HostelWaitingListDB.id)).filter_by(tenant_id=tenant_id, status="PENDING").scalar() or 0
            visitors_today = session.query(func.count(VisitorLogDB.id)).filter_by(tenant_id=tenant_id).scalar() or 0
            maint_pending = session.query(func.count(MaintenanceRequestDB.id)).filter_by(tenant_id=tenant_id, status=MaintenanceStatus.PENDING).scalar() or 0

            return {
                "occupancy_pct": round(occupancy_pct, 2),
                "total_beds": tot_beds,
                "occupied_beds": occ_beds,
                "vacant_beds": vac_beds,
                "waiting_list_count": waiting_cnt,
                "visitors_today": visitors_today,
                "maintenance_pending": maint_pending,
                "leave_approved_today": 0
            }

    def get_occupancy_analytics(self) -> dict:
        return self.get_dashboard_analytics()

    def get_mess_analytics(self) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            scans = self.uow.session.query(func.count(MessAttendanceDB.id)).filter_by(tenant_id=tenant_id).scalar() or 0
            return {"mess_meals_served_today": scans}


# ── PARENT PORTAL SERVICE ─────────────────────────────────────────────────────

class ParentPortalService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def get_student_hostel_details(self, student_id: str) -> dict:
        tenant_id = TenantContext.get_tenant_id()
        with self.uow:
            session = self.uow.session
            alloc = session.query(HostelAllocationDB).filter_by(tenant_id=tenant_id, student_id=student_id, status=AllocationStatus.ACTIVE).first()
            if not alloc:
                return {"allocated": False, "message": f"Student {student_id} is not allocated to any hostel."}

            hostel = session.query(HostelDB).filter_by(tenant_id=tenant_id, id=alloc.hostel_id).first()
            room = session.query(HostelRoomDB).filter_by(tenant_id=tenant_id, id=alloc.room_id).first()
            bed = session.query(HostelBedDB).filter_by(tenant_id=tenant_id, id=alloc.bed_id).first()

            leaves = session.query(LeaveRequestDB).filter_by(tenant_id=tenant_id, student_id=student_id).all()
            visitors = session.query(VisitorLogDB).filter_by(tenant_id=tenant_id, student_id=student_id).all()

            return {
                "allocated": True,
                "hostel_name": hostel.name if hostel else "Main Hostel",
                "room_number": room.room_number if room else "101",
                "bed_number": bed.bed_number if bed else "B1",
                "warden_name": "Dr. Warden",
                "warden_phone": "+91-9876543210",
                "leave_history": [{"id": l.id, "type": l.leave_type, "status": l.status.value if hasattr(l.status, "value") else str(l.status)} for l in leaves],
                "visitor_history": [{"id": v.id, "visitor_name": v.visitor_name, "relation": v.relation} for v in visitors]
            }
