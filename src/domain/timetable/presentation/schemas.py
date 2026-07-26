from typing import List, Optional
from datetime import date, time, datetime
from pydantic import BaseModel, ConfigDict
from src.shared.domain.enums import (
    DayOfWeek,
    PeriodType,
    TimetableStatus,
    RoomType,
    SubstitutionStatus,
)


class TimeSlotCreateSchema(BaseModel):
    period_number: int
    name: str
    start_time: time
    end_time: time
    period_type: PeriodType = PeriodType.ACADEMIC
    is_break: bool = False


class BellScheduleCreateSchema(BaseModel):
    campus_id: str
    name: str
    description: Optional[str] = None
    slots: Optional[List[TimeSlotCreateSchema]] = None


class ClassroomCreateSchema(BaseModel):
    campus_id: str
    name: str
    code: str
    capacity: int = 40
    room_type: RoomType = RoomType.CLASSROOM
    building: Optional[str] = None
    floor: Optional[str] = None


class TimetableHeaderCreateSchema(BaseModel):
    campus_id: str
    academic_year_id: str
    term_id: str
    class_id: str
    section_id: str
    bell_schedule_id: str
    name: str
    effective_from: date
    effective_to: Optional[date] = None


class TimetableSlotCreateSchema(BaseModel):
    day_of_week: DayOfWeek
    time_slot_id: str
    subject_id: str
    teacher_id: str
    room_id: str
    is_double_period: bool = False


class TeacherSubstitutionCreateSchema(BaseModel):
    timetable_slot_id: str
    date: date
    substitute_teacher_id: str
    reason: str
    approved_by: str


class BellScheduleResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    campus_id: str
    name: str
    description: Optional[str] = None
    is_active: bool


class ClassroomResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    campus_id: str
    name: str
    code: str
    capacity: int
    room_type: RoomType


class TimetableHeaderResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    campus_id: str
    academic_year_id: str
    term_id: str
    class_id: str
    section_id: str
    name: str
    version: int
    effective_from: date
    effective_to: Optional[date] = None
    status: TimetableStatus
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None


class TeacherSubstitutionResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    tenant_id: str
    timetable_slot_id: str
    date: date
    original_teacher_id: str
    substitute_teacher_id: str
    reason: Optional[str] = None
    status: SubstitutionStatus
    approved_by: Optional[str] = None
