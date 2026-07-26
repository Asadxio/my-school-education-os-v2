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
)
from src.shared.domain.enums import DayOfWeek

from src.shared.events.outbox import SessionLocal

router = APIRouter(prefix="/api/v1/timetable", tags=["Timetable & Scheduling Engine"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()



# 1. Bell Schedules
@router.post("/bell-schedules", response_model=BellScheduleResponseSchema, status_code=status.HTTP_201_CREATED)
def create_bell_schedule(
    req: BellScheduleCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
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
):
    service = TimetableService(db)
    return service.bell_repo.list_by_campus(campus_id, tenant_id)


# 2. Classrooms
@router.post("/classrooms", response_model=ClassroomResponseSchema, status_code=status.HTTP_201_CREATED)
def create_classroom(
    req: ClassroomCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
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
):
    service = TimetableService(db)
    return service.room_repo.list_by_campus(campus_id, tenant_id)


# 3. Timetable Headers & Slots
@router.post("/headers", response_model=TimetableHeaderResponseSchema, status_code=status.HTTP_201_CREATED)
def create_timetable_header(
    req: TimetableHeaderCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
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
):
    service = TimetableService(db)
    try:
        return service.validate_timetable(timetable_id, tenant_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/headers/{timetable_id}/publish", response_model=TimetableHeaderResponseSchema)
def publish_timetable(
    timetable_id: str,
    approved_by: str = Query(...),
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    service = TimetableService(db)
    try:
        return service.approve_and_publish_timetable(timetable_id, tenant_id, approved_by)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


# 4. Daily Schedule Integration
@router.get("/daily")
def get_daily_schedule(
    section_id: str,
    target_date: date,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    service = TimetableService(db)
    return service.get_daily_schedule(section_id, target_date, tenant_id)


# 5. Substitutions
@router.post("/substitutions", response_model=TeacherSubstitutionResponseSchema, status_code=status.HTTP_201_CREATED)
def assign_substitute_teacher(
    req: TeacherSubstitutionCreateSchema,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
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


# 6. Free Rooms & Free Teachers
@router.get("/free-rooms")
def get_free_rooms(
    campus_id: str,
    day_of_week: DayOfWeek,
    time_slot_id: str,
    tenant_id: str = Query(default="default"),
    db: Session = Depends(get_db),
):
    service = TimetableService(db)
    rooms = service.get_free_rooms(day_of_week, time_slot_id, tenant_id, campus_id)
    return [{"id": r.id, "name": r.name, "code": r.code, "capacity": r.capacity} for r in rooms]
