from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class RoomSchema(BaseModel):
    id: str
    room_number: str
    capacity: int

class BedSchema(BaseModel):
    id: str
    room_id: str
    bed_number: str
    is_occupied: bool = False

class MessSchema(BaseModel):
    id: str
    name: str

class AllocationSchema(BaseModel):
    id: str
    student_id: str
    bed_id: str
    mess_id: Optional[str] = None

class AttendanceSchema(BaseModel):
    id: str
    student_id: str
    date: datetime
    is_present: bool = False
