from pydantic import BaseModel
from typing import Optional, List
from datetime import date, time, datetime
from src.shared.domain.enums import (
    AttendanceStatus,
    AttendanceType,
    ApprovalStatus,
    PersonType,
    CalendarDayType,
    LeaveStatus,
)

class MarkAttendanceRequest(BaseModel):
    person_id: str
    person_type: PersonType
    date: date
    status: AttendanceStatus
    attendance_type: AttendanceType = AttendanceType.DAILY
    remarks: Optional[str] = None
    arrival_time: Optional[time] = None
    departure_time: Optional[time] = None
    academic_year_id: Optional[str] = None
    session_id: Optional[str] = None
    campus_id: Optional[str] = None
    class_id: Optional[str] = None
    section_id: Optional[str] = None
    period_id: Optional[str] = None

    class Config:
        from_attributes = True


class BulkMarkAttendanceRequest(BaseModel):
    records: List[MarkAttendanceRequest]


class UpdateAttendanceRequest(BaseModel):
    status: AttendanceStatus
    remarks: Optional[str] = None
    arrival_time: Optional[time] = None
    departure_time: Optional[time] = None


class AttendanceResponse(BaseModel):
    id: str
    person_id: str
    person_type: PersonType
    date: date
    status: AttendanceStatus
    attendance_type: AttendanceType
    remarks: Optional[str] = None
    arrival_time: Optional[time] = None
    departure_time: Optional[time] = None
    academic_year_id: Optional[str] = None
    session_id: Optional[str] = None
    campus_id: Optional[str] = None
    class_id: Optional[str] = None
    section_id: Optional[str] = None
    period_id: Optional[str] = None

    class Config:
        from_attributes = True


class AttendanceCorrectionRequest(BaseModel):
    new_status: AttendanceStatus
    reason: str
    requested_by: Optional[str] = None


class AttendanceCorrectionResponse(BaseModel):
    id: str
    attendance_record_id: str
    old_status: AttendanceStatus
    new_status: AttendanceStatus
    reason: str
    requested_by: str
    status: ApprovalStatus
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ConfigureCalendarDayRequest(BaseModel):
    date: date
    day_type: CalendarDayType
    name: Optional[str] = None


class CalendarDayResponse(BaseModel):
    id: str
    date: date
    day_type: CalendarDayType
    name: Optional[str] = None

    class Config:
        from_attributes = True


class LeaveRequestSchema(BaseModel):
    person_id: str
    person_type: PersonType
    start_date: date
    end_date: date
    reason: Optional[str] = None


class LeaveRequestResponse(BaseModel):
    id: str
    person_id: str
    person_type: PersonType
    start_date: date
    end_date: date
    status: LeaveStatus
    reason: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class QRScanRequest(BaseModel):
    token: str


class DeviceScanLogSchema(BaseModel):
    scan_sequence: int
    rfid_card_id: str
    scan_time: datetime
    tenant_id: str


class DeviceScanRequest(BaseModel):
    device_id: str
    logs: List[DeviceScanLogSchema]

