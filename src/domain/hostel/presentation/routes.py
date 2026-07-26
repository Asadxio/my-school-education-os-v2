from fastapi import APIRouter, Depends
from typing import List
from sqlalchemy.orm import Session
from src.shared.events.outbox import SessionLocal
from src.domain.hostel.application.schemas import (
    RoomSchema, BedSchema, MessSchema, AllocationSchema, AttendanceSchema
)
from src.domain.hostel.domain.models import Room, Bed, Mess, Allocation, Attendance

router = APIRouter(prefix="/hostel", tags=["Hostel"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/rooms", response_model=List[RoomSchema])
def list_rooms(db: Session = Depends(get_db)):
    return db.query(Room).all()

@router.post("/rooms", response_model=RoomSchema)
def create_room(room: RoomSchema, db: Session = Depends(get_db)):
    db_room = Room(**room.model_dump())
    db.add(db_room)
    db.commit()
    db.refresh(db_room)
    return db_room

@router.get("/beds", response_model=List[BedSchema])
def list_beds(db: Session = Depends(get_db)):
    return db.query(Bed).all()

@router.post("/beds", response_model=BedSchema)
def create_bed(bed: BedSchema, db: Session = Depends(get_db)):
    db_bed = Bed(**bed.model_dump())
    db.add(db_bed)
    db.commit()
    db.refresh(db_bed)
    return db_bed

@router.get("/messes", response_model=List[MessSchema])
def list_messes(db: Session = Depends(get_db)):
    return db.query(Mess).all()

@router.post("/messes", response_model=MessSchema)
def create_mess(mess: MessSchema, db: Session = Depends(get_db)):
    db_mess = Mess(**mess.model_dump())
    db.add(db_mess)
    db.commit()
    db.refresh(db_mess)
    return db_mess

@router.get("/allocations", response_model=List[AllocationSchema])
def list_allocations(db: Session = Depends(get_db)):
    return db.query(Allocation).all()

@router.post("/allocations", response_model=AllocationSchema)
def create_allocation(allocation: AllocationSchema, db: Session = Depends(get_db)):
    db_allocation = Allocation(**allocation.model_dump())
    db.add(db_allocation)
    db.commit()
    db.refresh(db_allocation)
    return db_allocation

@router.get("/attendance", response_model=List[AttendanceSchema])
def list_attendance(db: Session = Depends(get_db)):
    return db.query(Attendance).all()

@router.post("/attendance", response_model=AttendanceSchema)
def create_attendance(attendance: AttendanceSchema, db: Session = Depends(get_db)):
    db_attendance = Attendance(**attendance.model_dump())
    db.add(db_attendance)
    db.commit()
    db.refresh(db_attendance)
    return db_attendance
