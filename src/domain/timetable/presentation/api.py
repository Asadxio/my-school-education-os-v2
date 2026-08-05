import logging
from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from src.domain.timetable.application.services import TimetableService
from src.domain.timetable.presentation.schemas import (
    BellScheduleCreateSchema,
    BellScheduleResponseSchema,
    ClassroomCreateSchema,
    ClassroomResponseSchema,
    TimetableHeaderCreateSchema,
    TimetableHeaderResponseSchema,
    TimetableSlotCreateSchema,
    TeacherSubstitutionCreateSchema,
    TeacherSubstitutionResponseSchema,
    PublishTimetableRequest,
    RoomAvailabilityResponseSchema,
    TeacherClashResponseSchema,
)
from src.shared.domain.enums import DayOfWeek
from src.shared.events.outbox import SessionLocal
from src.shared.auth.dependencies import require_auth

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/timetable", tags=["Timetable & Scheduling Engine"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── 1. Bell Schedules ─────────────────────────────────────────────────────────
@router.post(
    "/bell-schedules",
    response_model=BellScheduleResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
def create_bell_schedule(
    req: BellScheduleCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    service = TimetableService(db)
    slots_data = [s.model_dump() for s in req.slots] if req.slots else None
    schedule = service.create_bell_schedule(
        tenant_id=tenant_id,
        campus_id=req.campus_id,
        name=req.name,
        description=req.description,
        slots=slots_data,
    )
    return schedule


@router.get("/bell-schedules", response_model=List[BellScheduleResponseSchema])
def list_bell_schedules(
    campus_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    service = TimetableService(db)
    return service.bell_repo.list_by_campus(campus_id, tenant_id)


# ── 2. Classrooms ─────────────────────────────────────────────────────────────
@router.post(
    "/classrooms",
    response_model=ClassroomResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
def create_classroom(
    req: ClassroomCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    service = TimetableService(db)
    room = service.create_classroom(
        tenant_id=tenant_id,
        campus_id=req.campus_id,
        name=req.name,
        code=req.code,
        capacity=req.capacity,
        room_type=req.room_type,
        building=req.building,
        floor=req.floor,
    )
    return room


@router.get("/classrooms", response_model=List[ClassroomResponseSchema])
def list_classrooms(
    campus_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    service = TimetableService(db)
    return service.room_repo.list_by_campus(campus_id, tenant_id)


# ── 3. Timetable Headers & Slots ──────────────────────────────────────────────
@router.post(
    "/headers",
    response_model=TimetableHeaderResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
def create_timetable_header(
    req: TimetableHeaderCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    service = TimetableService(db)
    header = service.create_timetable_header(
        tenant_id=tenant_id,
        campus_id=req.campus_id,
        academic_year_id=req.academic_year_id,
        term_id=req.term_id,
        class_id=req.class_id,
        section_id=req.section_id,
        bell_schedule_id=req.bell_schedule_id,
        name=req.name,
        effective_from=req.effective_from,
        effective_to=req.effective_to,
    )
    return header


@router.post("/headers/{timetable_id}/slots", status_code=status.HTTP_201_CREATED)
def add_slot_to_timetable(
    timetable_id: str,
    req: TimetableSlotCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    service = TimetableService(db)
    try:
        slot = service.add_slot(
            tenant_id=tenant_id,
            timetable_id=timetable_id,
            day_of_week=req.day_of_week,
            time_slot_id=req.time_slot_id,
            subject_id=req.subject_id,
            teacher_id=req.teacher_id,
            room_id=req.room_id,
            is_double_period=req.is_double_period,
        )
        return {"id": slot.id, "timetable_id": slot.timetable_id, "status": "SLOT_ADDED"}
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/headers/{timetable_id}/validate")
def validate_timetable(
    timetable_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    service = TimetableService(db)
    try:
        return service.validate_timetable(timetable_id, tenant_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


# ── 4. Publish Timetable (Distributed Lock, State Machine) ───────────────────
@router.post(
    "/publish",
    response_model=TimetableHeaderResponseSchema,
    summary="Publish a draft timetable with distributed locking",
)
def publish_timetable(
    req: PublishTimetableRequest,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    """Atomically publish a DRAFT timetable for a section.

    - Acquires a distributed Redis lock per (tenant, section) to prevent
      concurrent publish operations.
    - Archives the previously PUBLISHED timetable if one exists.
    - Returns HTTP 409 if:
      - Another publish is already running (lock contention).
      - Validation errors are detected.
    """
    service = TimetableService(db)
    try:
        header = service.approve_and_publish_timetable(
            timetable_id=req.timetable_id,
            tenant_id=tenant_id,
            approved_by=req.approved_by,
            correlation_id=req.correlation_id,
        )
        return header
    except ValueError as e:
        err = str(e)
        if "lock contention" in err.lower() or "already in progress" in err.lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=err,
            )
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err)


# Legacy path-param publish (for backward compatibility)
@router.post(
    "/headers/{timetable_id}/publish",
    response_model=TimetableHeaderResponseSchema,
    deprecated=True,
)
def publish_timetable_legacy(
    timetable_id: str,
    approved_by: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    service = TimetableService(db)
    try:
        return service.approve_and_publish_timetable(timetable_id, tenant_id, approved_by)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


# ── 5. Daily Schedule Integration ─────────────────────────────────────────────
@router.get("/daily")
def get_daily_schedule(
    section_id: str,
    target_date: date,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    service = TimetableService(db)
    return service.get_daily_schedule(section_id, target_date, tenant_id)


# ── 6. Substitutions ──────────────────────────────────────────────────────────
@router.post(
    "/substitutions",
    response_model=TeacherSubstitutionResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
def assign_substitute_teacher(
    req: TeacherSubstitutionCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    service = TimetableService(db)
    try:
        return service.assign_substitute_teacher(
            tenant_id=tenant_id,
            timetable_slot_id=req.timetable_slot_id,
            target_date=req.date,
            substitute_teacher_id=req.substitute_teacher_id,
            reason=req.reason,
            approved_by=req.approved_by,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.delete(
    "/substitutions/{substitution_id}",
    response_model=TeacherSubstitutionResponseSchema,
    summary="Cancel (remove) a teacher substitution",
)
def remove_substitute_teacher(
    substitution_id: str,
    removed_by: str = Query(default="system"),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    """Cancel an active substitution and emit TeacherSubstitutionRemoved event."""
    service = TimetableService(db)
    try:
        return service.remove_substitute_teacher(
            substitution_id=substitution_id,
            tenant_id=tenant_id,
            removed_by=removed_by,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


# ── 7. Teacher Clash Detection ────────────────────────────────────────────────
@router.get(
    "/teachers/{teacher_id}/clashes",
    response_model=TeacherClashResponseSchema,
    summary="Detect all clash types for a teacher with ERROR/WARNING/INFO severity",
)
def get_teacher_clashes(
    teacher_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    """Return all classified clashes for a teacher.

    Severity:
    - **ERROR**: Overlapping periods, duplicate allocations, substitute conflicts
    - **WARNING**: Workload approaching daily limit (≥90%)
    - **INFO**: Substitute assignments (informational)
    """
    service = TimetableService(db)
    return service.get_teacher_clashes(teacher_id, tenant_id)


# ── 8. Room Availability ──────────────────────────────────────────────────────
@router.get(
    "/rooms/{room_id}/availability",
    response_model=RoomAvailabilityResponseSchema,
    summary="Calculate occupied/available/blocked/holiday slots for a room over a week",
)
def get_room_availability(
    room_id: str,
    week_start: date = Query(..., description="Start date of the week (YYYY-MM-DD)"),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    """Return per-slot availability for a classroom/lab over a 7-day window.

    Slot statuses:
    - **OCCUPIED**: Room is booked by a published timetable slot
    - **AVAILABLE**: Room is free
    - **HOLIDAY**: Academic calendar marks this day as holiday/emergency closure
    - **BLOCKED**: Room is under maintenance or administratively blocked
    """
    service = TimetableService(db)
    try:
        result = service.get_room_availability(room_id, week_start, tenant_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


# ── 9. Free Rooms & Free Teachers ─────────────────────────────────────────────
@router.get("/free-rooms")
def get_free_rooms(
    campus_id: str,
    day_of_week: DayOfWeek,
    time_slot_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
    _auth=Depends(require_auth),
):
    service = TimetableService(db)
    rooms = service.get_free_rooms(day_of_week, time_slot_id, tenant_id, campus_id)
    return [{"id": r.id, "name": r.name, "code": r.code, "capacity": r.capacity} for r in rooms]
