"""
Phase 3E-C: Hostel Management Engine – Pydantic Schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Any
from datetime import datetime, date
from enum import Enum


# ── Enums ─────────────────────────────────────────────────────────────────────

class BedStatusEnum(str, Enum):
    AVAILABLE = "AVAILABLE"
    OCCUPIED = "OCCUPIED"
    RESERVED = "RESERVED"
    MAINTENANCE = "MAINTENANCE"

class AllocationStatusEnum(str, Enum):
    ACTIVE = "ACTIVE"
    TRANSFERRED = "TRANSFERRED"
    VACATED = "VACATED"
    CANCELLED = "CANCELLED"

class AllocationHistoryActionEnum(str, Enum):
    ALLOCATED = "ALLOCATED"
    TRANSFERRED = "TRANSFERRED"
    VACATED = "VACATED"
    CANCELLED = "CANCELLED"

class NightPassStatusEnum(str, Enum):
    PENDING = "PENDING"
    PARENT_APPROVED = "PARENT_APPROVED"
    WARDEN_APPROVED = "WARDEN_APPROVED"
    REJECTED = "REJECTED"
    ACTIVE = "ACTIVE"
    RETURNED = "RETURNED"
    OVERDUE = "OVERDUE"

class GateScanTypeEnum(str, Enum):
    ENTRY = "ENTRY"
    EXIT = "EXIT"

class GateScanSourceEnum(str, Enum):
    RFID = "RFID"
    QR = "QR"
    MANUAL = "MANUAL"
    NFC = "NFC"
    BIOMETRIC = "BIOMETRIC"

class VisitorStatusEnum(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    CHECKED_IN = "CHECKED_IN"
    CHECKED_OUT = "CHECKED_OUT"
    DENIED = "DENIED"
    BLACKLISTED = "BLACKLISTED"

class IncidentSeverityEnum(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class RoomCategoryEnum(str, Enum):
    SINGLE = "SINGLE"
    DOUBLE = "DOUBLE"
    TRIPLE = "TRIPLE"
    DORMITORY = "DORMITORY"

class MessMealTypeEnum(str, Enum):
    BREAKFAST = "BREAKFAST"
    LUNCH = "LUNCH"
    SNACKS = "SNACKS"
    DINNER = "DINNER"

class ClearanceStatusEnum(str, Enum):
    PENDING = "PENDING"
    CLEARED = "CLEARED"
    BLOCKED = "BLOCKED"


# ── Building ──────────────────────────────────────────────────────────────────

class BuildingCreateRequest(BaseModel):
    building_code: str
    name: str
    gender_type: str
    total_floors: int = 1
    total_capacity: int
    warden_id: Optional[str] = None
    opening_date: Optional[date] = None
    emergency_contact: Optional[str] = None
    fire_safety_cert_expiry: Optional[date] = None

class BuildingResponse(BaseModel):
    id: str
    building_code: str
    name: str
    gender_type: str
    total_floors: int
    total_capacity: int
    warden_id: Optional[str]
    opening_date: Optional[date]
    emergency_contact: Optional[str]
    fire_safety_cert_expiry: Optional[date]
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ── Room ──────────────────────────────────────────────────────────────────────

class RoomCreateRequest(BaseModel):
    building_id: str
    room_number: str
    floor: int = 1
    room_category: RoomCategoryEnum = RoomCategoryEnum.DOUBLE
    occupancy_limit: int
    has_attached_bathroom: bool = False
    has_ac: bool = False
    monthly_fee: float = 0.0
    accessibility_enabled: bool = False

class RoomResponse(BaseModel):
    id: str
    building_id: str
    room_number: str
    floor: int
    room_category: str
    occupancy_limit: int
    current_occupancy: int
    maintenance_status: str
    accessibility_enabled: bool
    has_attached_bathroom: bool
    has_ac: bool
    monthly_fee: float
    is_active: bool

    class Config:
        from_attributes = True


# ── Bed ───────────────────────────────────────────────────────────────────────

class BedCreateRequest(BaseModel):
    room_id: str
    bed_number: str

class BedResponse(BaseModel):
    id: str
    room_id: str
    bed_number: str
    status: str
    is_active: bool

    class Config:
        from_attributes = True


# ── Allocation ────────────────────────────────────────────────────────────────

class AllocationRequest(BaseModel):
    student_id: str
    bed_id: str
    academic_session: str
    mess_id: Optional[str] = None
    allocated_by: Optional[str] = None
    notes: Optional[str] = None

class TransferRequest(BaseModel):
    new_bed_id: str
    performed_by: Optional[str] = None
    reason: Optional[str] = None

class VacateRequest(BaseModel):
    performed_by: Optional[str] = None
    reason: Optional[str] = None

class AllocationResponse(BaseModel):
    id: str
    student_id: str
    bed_id: str
    mess_id: Optional[str]
    academic_session: str
    status: str
    allocated_at: datetime
    allocated_by: Optional[str]
    vacated_at: Optional[datetime]
    notes: Optional[str]

    class Config:
        from_attributes = True

class AllocationHistoryResponse(BaseModel):
    id: str
    allocation_id: str
    student_id: str
    action: str
    from_bed_id: Optional[str]
    to_bed_id: Optional[str]
    academic_session: Optional[str]
    reason: Optional[str]
    performed_by: Optional[str]
    performed_at: datetime

    class Config:
        from_attributes = True


# ── Mess ───────────────────────────────────────────────────────────────────────

class MessCreateRequest(BaseModel):
    building_id: Optional[str] = None
    name: str
    capacity: int = 200

class MessResponse(BaseModel):
    id: str
    building_id: Optional[str]
    name: str
    capacity: int
    is_active: bool

    class Config:
        from_attributes = True

class MessAttendanceRequest(BaseModel):
    mess_id: str
    student_id: str
    meal_date: date
    meal_type: MessMealTypeEnum
    is_present: bool
    recorded_by: Optional[str] = None

class MessAttendanceResponse(BaseModel):
    id: str
    mess_id: str
    student_id: str
    meal_date: date
    meal_type: str
    is_present: bool
    recorded_at: datetime

    class Config:
        from_attributes = True


# ── Night Pass ────────────────────────────────────────────────────────────────

class NightPassRequest(BaseModel):
    student_id: str
    destination: str
    purpose: Optional[str] = None
    departure_datetime: datetime
    expected_return_datetime: datetime
    requires_parent_approval: bool = False

class NightPassApprovalRequest(BaseModel):
    remarks: Optional[str] = None

class NightPassRejectRequest(BaseModel):
    reason: str

class NightPassResponse(BaseModel):
    id: str
    student_id: str
    destination: str
    purpose: Optional[str]
    departure_datetime: datetime
    expected_return_datetime: datetime
    actual_return_datetime: Optional[datetime]
    status: str
    requires_parent_approval: bool
    parent_approved_at: Optional[datetime]
    parent_approved_by: Optional[str]
    warden_id: Optional[str]
    warden_approved_at: Optional[datetime]
    rejected_at: Optional[datetime]
    rejection_reason: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Gate Scan ─────────────────────────────────────────────────────────────────

class GateScanRequest(BaseModel):
    student_id: str
    scan_type: GateScanTypeEnum
    scan_source: GateScanSourceEnum = GateScanSourceEnum.RFID
    gate_id: Optional[str] = None
    device_id: Optional[str] = None
    operator_id: Optional[str] = None
    gps_lat: Optional[float] = None
    gps_lng: Optional[float] = None
    night_pass_id: Optional[str] = None
    remarks: Optional[str] = None

class GateScanResponse(BaseModel):
    id: str
    student_id: str
    scan_type: str
    scan_source: str
    gate_id: Optional[str]
    device_id: Optional[str]
    operator_id: Optional[str]
    gps_lat: Optional[float]
    gps_lng: Optional[float]
    night_pass_id: Optional[str]
    scanned_at: datetime

    class Config:
        from_attributes = True


# ── Roll Call ─────────────────────────────────────────────────────────────────

class RollCallEntryInput(BaseModel):
    student_id: str
    is_present: bool
    night_pass_id: Optional[str] = None
    remarks: Optional[str] = None

class RollCallRequest(BaseModel):
    building_id: str
    conducted_by: str
    entries: List[RollCallEntryInput]

class RollCallResponse(BaseModel):
    id: str
    building_id: str
    roll_call_date: date
    roll_call_time: datetime
    conducted_by: Optional[str]
    total_students: int
    present_count: int
    absent_count: int

    class Config:
        from_attributes = True


# ── Visitor ───────────────────────────────────────────────────────────────────

class VisitorRegisterRequest(BaseModel):
    student_id: str
    visitor_name: str
    visitor_relationship: Optional[str] = None
    visitor_phone: Optional[str] = None
    visitor_id_type: Optional[str] = None
    visitor_id_number: Optional[str] = None
    visitor_photo_url: Optional[str] = None
    purpose: Optional[str] = None
    expected_visit_date: Optional[date] = None

class VisitorApproveRequest(BaseModel):
    approved_by: str
    remarks: Optional[str] = None

class VisitorBlacklistRequest(BaseModel):
    reason: str
    blacklisted_by: str

class VisitorResponse(BaseModel):
    id: str
    student_id: str
    visitor_name: str
    visitor_relationship: Optional[str]
    visitor_phone: Optional[str]
    visitor_id_type: Optional[str]
    visitor_photo_url: Optional[str]
    purpose: Optional[str]
    status: str
    is_blacklisted: bool
    approved_by: Optional[str]
    approved_at: Optional[datetime]
    check_in_at: Optional[datetime]
    check_out_at: Optional[datetime]
    expected_visit_date: Optional[date]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Incident ──────────────────────────────────────────────────────────────────

class IncidentReportRequest(BaseModel):
    building_id: Optional[str] = None
    reported_by: str
    involved_student_ids: Optional[List[str]] = None
    title: str
    description: Optional[str] = None
    severity: IncidentSeverityEnum = IncidentSeverityEnum.LOW
    incident_date: datetime

class IncidentResolveRequest(BaseModel):
    resolved_by: str
    action_taken: str

class IncidentResponse(BaseModel):
    id: str
    building_id: Optional[str]
    reported_by: str
    title: str
    severity: str
    status: str
    action_taken: Optional[str]
    resolved_by: Optional[str]
    resolved_at: Optional[datetime]
    incident_date: datetime
    created_at: datetime

    class Config:
        from_attributes = True


# ── Clearance ─────────────────────────────────────────────────────────────────

class ClearanceGateUpdateRequest(BaseModel):
    gate: str   # bed_returned | mess_dues_cleared | hostel_dues_cleared | property_returned | no_pending_incidents
    value: bool
    cleared_by: Optional[str] = None

class ClearanceResponse(BaseModel):
    id: str
    student_id: str
    academic_session: str
    bed_returned: bool
    mess_dues_cleared: bool
    hostel_dues_cleared: bool
    property_returned: bool
    no_pending_incidents: bool
    overall_status: str
    cleared_by: Optional[str]
    cleared_at: Optional[datetime]
    remarks: Optional[str]

    class Config:
        from_attributes = True


# ── Analytics ─────────────────────────────────────────────────────────────────

class OccupancySummaryResponse(BaseModel):
    buildings: List[Any]
