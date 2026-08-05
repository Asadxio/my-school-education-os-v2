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


# ── Milestone 3: Publish Request ──────────────────────────────────────────────
class PublishTimetableRequest(BaseModel):
    timetable_id: str
    approved_by: str
    correlation_id: Optional[str] = None


# ── Milestone 3: Validation Conflict ─────────────────────────────────────────
class ValidationConflictSchema(BaseModel):
    """Structured conflict entry returned by the 10-rule validation engine."""
    type: str       # TEACHER_CLASH, ROOM_CLASH, SECTION_CONFLICT, LAB_CAPACITY,
                    # WEEKLY_HOURS, WORKLOAD_LIMIT, LUNCH_BREAK, PRAYER_BREAK,
                    # HOLIDAY_CONFLICT, LAB_CAPACITY_UNKNOWN
    severity: str   # ERROR | WARNING | INFO
    slot_id: Optional[str] = None
    entity_id: Optional[str] = None
    day: Optional[str] = None
    period: Optional[str] = None
    message: str


class ValidationResultSchema(BaseModel):
    header_id: str
    is_valid: bool          # True only if zero ERRORs
    has_warnings: bool
    conflicts_count: int    # ERROR count only
    warnings_count: int
    conflicts: List[ValidationConflictSchema]


# ── Milestone 3: Room Availability ───────────────────────────────────────────
class RoomAvailabilitySlotSchema(BaseModel):
    day: str                        # DayOfWeek value
    period_id: str
    period_name: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    status: str                     # OCCUPIED | AVAILABLE | BLOCKED | HOLIDAY
    timetable_slot_id: Optional[str] = None
    section_id: Optional[str] = None
    subject_id: Optional[str] = None
    teacher_id: Optional[str] = None


class RoomAvailabilityResponseSchema(BaseModel):
    room_id: str
    room_name: Optional[str] = None
    capacity: Optional[int] = None
    week_start: date
    week_end: date
    total_slots: int
    occupied_slots: int
    available_slots: int
    blocked_slots: int
    slots: List[RoomAvailabilitySlotSchema]


# ── Milestone 3: Teacher Clashes ─────────────────────────────────────────────
class TeacherClashSchema(BaseModel):
    """A single classified clash entry for a teacher.
    
    Severity:
      ERROR   — Overlapping periods (same day+period in two timetables)
      WARNING — Workload at or above 90% of max_daily_periods
      INFO    — Substitute assignment present (informational)
    """
    type: str       # OVERLAPPING_PERIODS | DUPLICATE_ALLOCATION |
                    # SUBSTITUTE_CONFLICT | OVERLOAD | OVERLOAD_WARNING |
                    # SUBSTITUTE_INFO
    severity: str   # ERROR | WARNING | INFO
    slot_id: Optional[str] = None
    conflicting_slot_id: Optional[str] = None
    day: Optional[str] = None
    period_id: Optional[str] = None
    message: str


class TeacherClashResponseSchema(BaseModel):
    teacher_id: str
    tenant_id: str
    error_count: int
    warning_count: int
    info_count: int
    clash_count: int
    clashes: List[TeacherClashSchema]


# ── Milestone 3: Effective Teacher ───────────────────────────────────────────
class EffectiveTeacherSchema(BaseModel):
    slot_id: str
    target_date: date
    original_teacher_id: str
    effective_teacher_id: str
    is_substituted: bool
    substitution_id: Optional[str] = None
    reason: Optional[str] = None


# ── Response Schemas ──────────────────────────────────────────────────────────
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
    published_at: Optional[datetime] = None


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

