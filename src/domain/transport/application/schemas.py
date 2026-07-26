from pydantic import BaseModel
from typing import Optional

class VehicleSchema(BaseModel):
    id: str
    license_plate: str
    capacity: int

class DriverSchema(BaseModel):
    id: str
    name: str
    contact_number: str

class RouteSchema(BaseModel):
    id: str
    name: str
    vehicle_id: Optional[str] = None
    driver_id: Optional[str] = None

class StopSchema(BaseModel):
    id: str
    route_id: str
    name: str
    order: int

class StudentAllocationSchema(BaseModel):
    id: str
    student_id: str
    route_id: str
    stop_id: str
