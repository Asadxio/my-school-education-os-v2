from fastapi import APIRouter, Depends
from typing import List
from sqlalchemy.orm import Session
from src.shared.events.outbox import SessionLocal
from src.domain.transport.application.schemas import (
    VehicleSchema, DriverSchema, RouteSchema, StopSchema, StudentAllocationSchema
)
from src.domain.transport.domain.models import Vehicle, Driver, Route, Stop, StudentAllocation

router = APIRouter(prefix="/transport", tags=["Transport"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/vehicles", response_model=List[VehicleSchema])
def list_vehicles(db: Session = Depends(get_db)):
    return db.query(Vehicle).all()

@router.post("/vehicles", response_model=VehicleSchema)
def create_vehicle(vehicle: VehicleSchema, db: Session = Depends(get_db)):
    db_vehicle = Vehicle(**vehicle.model_dump())
    db.add(db_vehicle)
    db.commit()
    db.refresh(db_vehicle)
    return db_vehicle

@router.get("/drivers", response_model=List[DriverSchema])
def list_drivers(db: Session = Depends(get_db)):
    return db.query(Driver).all()

@router.post("/drivers", response_model=DriverSchema)
def create_driver(driver: DriverSchema, db: Session = Depends(get_db)):
    db_driver = Driver(**driver.model_dump())
    db.add(db_driver)
    db.commit()
    db.refresh(db_driver)
    return db_driver

@router.get("/routes", response_model=List[RouteSchema])
def list_routes(db: Session = Depends(get_db)):
    return db.query(Route).all()

@router.post("/routes", response_model=RouteSchema)
def create_route(route: RouteSchema, db: Session = Depends(get_db)):
    db_route = Route(**route.model_dump())
    db.add(db_route)
    db.commit()
    db.refresh(db_route)
    return db_route

@router.get("/stops", response_model=List[StopSchema])
def list_stops(db: Session = Depends(get_db)):
    return db.query(Stop).all()

@router.post("/stops", response_model=StopSchema)
def create_stop(stop: StopSchema, db: Session = Depends(get_db)):
    db_stop = Stop(**stop.model_dump())
    db.add(db_stop)
    db.commit()
    db.refresh(db_stop)
    return db_stop

@router.get("/allocations", response_model=List[StudentAllocationSchema])
def list_allocations(db: Session = Depends(get_db)):
    return db.query(StudentAllocation).all()

@router.post("/allocations", response_model=StudentAllocationSchema)
def create_allocation(allocation: StudentAllocationSchema, db: Session = Depends(get_db)):
    db_allocation = StudentAllocation(**allocation.model_dump())
    db.add(db_allocation)
    db.commit()
    db.refresh(db_allocation)
    return db_allocation
