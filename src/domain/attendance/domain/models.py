from typing import Optional
from datetime import date, time, datetime
from src.shared.domain.enums import (
    AttendanceStatus,
    AttendanceType,
    ApprovalStatus,
    PersonType,
    CalendarDayType,
    LeaveStatus,
)

class AttendanceRecord:
    def __init__(
        self,
        id: str,
        person_id: str,
        person_type: PersonType,
        date: date,
        status: AttendanceStatus,
        attendance_type: AttendanceType = AttendanceType.DAILY,
        remarks: Optional[str] = None,
        arrival_time: Optional[time] = None,
        departure_time: Optional[time] = None,
        approval_status: ApprovalStatus = ApprovalStatus.PENDING,
        approved_by: Optional[str] = None,
        approved_at: Optional[datetime] = None,
        academic_year_id: Optional[str] = None,
        session_id: Optional[str] = None,
        campus_id: Optional[str] = None,
        class_id: Optional[str] = None,
        section_id: Optional[str] = None,
        period_id: Optional[str] = None,
        version: int = 1,
    ):
        self.id = id
        self.person_id = person_id
        self.person_type = person_type
        self.date = date
        self.status = status
        self.attendance_type = attendance_type
        self.remarks = remarks
        self.arrival_time = arrival_time
        self.departure_time = departure_time
        self.approval_status = approval_status
        self.approved_by = approved_by
        self.approved_at = approved_at
        self.academic_year_id = academic_year_id
        self.session_id = session_id
        self.campus_id = campus_id
        self.class_id = class_id
        self.section_id = section_id
        self.period_id = period_id
        self.version = version


class AttendanceCorrection:
    def __init__(
        self,
        id: str,
        attendance_record_id: str,
        old_status: AttendanceStatus,
        new_status: AttendanceStatus,
        reason: str,
        requested_by: str,
        status: ApprovalStatus = ApprovalStatus.PENDING,
        approved_by: Optional[str] = None,
        approved_at: Optional[datetime] = None,
        version: int = 1,
    ):
        self.id = id
        self.attendance_record_id = attendance_record_id
        self.old_status = old_status
        self.new_status = new_status
        self.reason = reason
        self.requested_by = requested_by
        self.status = status
        self.approved_by = approved_by
        self.approved_at = approved_at
        self.version = version


class AcademicCalendarDay:
    def __init__(
        self,
        id: str,
        date: date,
        day_type: CalendarDayType,
        name: Optional[str] = None,
        version: int = 1,
    ):
        self.id = id
        self.date = date
        self.day_type = day_type
        self.name = name
        self.version = version


class LeaveRequest:
    def __init__(
        self,
        id: str,
        person_id: str,
        person_type: PersonType,
        start_date: date,
        end_date: date,
        status: LeaveStatus = LeaveStatus.DRAFT,
        reason: Optional[str] = None,
        approved_by: Optional[str] = None,
        approved_at: Optional[datetime] = None,
        version: int = 1,
    ):
        self.id = id
        self.person_id = person_id
        self.person_type = person_type
        self.start_date = start_date
        self.end_date = end_date
        self.status = status
        self.reason = reason
        self.approved_by = approved_by
        self.approved_at = approved_at
        self.version = version

