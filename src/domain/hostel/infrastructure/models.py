"""
Phase 3E-C: Hostel Management Engine – SQLAlchemy Models
CTO-Certified Architecture with all mandatory enhancements.
"""

from sqlalchemy import (
    Column, String, Integer, Float, Boolean, DateTime, Date,
    Text, Numeric, ForeignKey, Enum as SAEnum
)
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from src.shared.events.outbox import Base


def _uuid() -> str:
    return str(uuid.uuid4())


# ── Enums ─────────────────────────────────────────────────────────────────────

from enum import Enum as PyEnum


class BedStatus(str, PyEnum):
    AVAILABLE = "AVAILABLE"
    OCCUPIED = "OCCUPIED"
    RESERVED = "RESERVED"
    MAINTENANCE = "MAINTENANCE"


class AllocationStatus(str, PyEnum):
    ACTIVE = "ACTIVE"
    TRANSFERRED = "TRANSFERRED"
    VACATED = "VACATED"
    CANCELLED = "CANCELLED"


class AllocationHistoryAction(str, PyEnum):
    ALLOCATED = "ALLOCATED"
    TRANSFERRED = "TRANSFERRED"
    VACATED = "VACATED"
    CANCELLED = "CANCELLED"


class NightPassStatus(str, PyEnum):
    PENDING = "PENDING"
    PARENT_APPROVED = "PARENT_APPROVED"
    WARDEN_APPROVED = "WARDEN_APPROVED"
    REJECTED = "REJECTED"
    ACTIVE = "ACTIVE"
    RETURNED = "RETURNED"
    OVERDUE = "OVERDUE"


class GateScanType(str, PyEnum):
    ENTRY = "ENTRY"
    EXIT = "EXIT"


class GateScanSource(str, PyEnum):
    RFID = "RFID"
    QR = "QR"
    MANUAL = "MANUAL"
    NFC = "NFC"
    BIOMETRIC = "BIOMETRIC"


class VisitorStatus(str, PyEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    CHECKED_IN = "CHECKED_IN"
    CHECKED_OUT = "CHECKED_OUT"
    DENIED = "DENIED"
    BLACKLISTED = "BLACKLISTED"


class IncidentSeverity(str, PyEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class IncidentStatus(str, PyEnum):
    OPEN = "OPEN"
    UNDER_INVESTIGATION = "UNDER_INVESTIGATION"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class MessMealType(str, PyEnum):
    BREAKFAST = "BREAKFAST"
    LUNCH = "LUNCH"
    SNACKS = "SNACKS"
    DINNER = "DINNER"


class RoomCategory(str, PyEnum):
    SINGLE = "SINGLE"
    DOUBLE = "DOUBLE"
    TRIPLE = "TRIPLE"
    DORMITORY = "DORMITORY"


class MaintenanceStatus(str, PyEnum):
    OPERATIONAL = "OPERATIONAL"
    UNDER_MAINTENANCE = "UNDER_MAINTENANCE"
    CLOSED = "CLOSED"


class ClearanceStatus(str, PyEnum):
    PENDING = "PENDING"
    CLEARED = "CLEARED"
    BLOCKED = "BLOCKED"


# ── Building ──────────────────────────────────────────────────────────────────

class HostelBuildingModel(Base):
    """CTO Enhancement #1: Building asset metadata with compliance fields."""
    __tablename__ = "hostel_buildings"

    id = Column(String, primary_key=True, default=_uuid)
    building_code = Column(String(20), nullable=False, unique=True)  # CTO #1
    name = Column(String(120), nullable=False)
    gender_type = Column(String(10), nullable=False)          # MALE / FEMALE / MIXED
    total_floors = Column(Integer, default=1)
    total_capacity = Column(Integer, nullable=False)          # CTO #1
    warden_id = Column(String, nullable=True)
    opening_date = Column(Date, nullable=True)                # CTO #1
    emergency_contact = Column(String(200), nullable=True)    # CTO #1
    fire_safety_cert_expiry = Column(Date, nullable=True)     # CTO #1
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    rooms = relationship("HostelRoomModel", back_populates="building")
    messes = relationship("MessModel", back_populates="building")


# ── Room ──────────────────────────────────────────────────────────────────────

class HostelRoomModel(Base):
    """CTO Enhancement #2: Full room lifecycle metadata."""
    __tablename__ = "hostel_rooms"

    id = Column(String, primary_key=True, default=_uuid)
    building_id = Column(String, ForeignKey("hostel_buildings.id"), nullable=False)
    room_number = Column(String(20), nullable=False)
    floor = Column(Integer, default=1)
    room_category = Column(SAEnum(RoomCategory), default=RoomCategory.DOUBLE)  # CTO #2
    occupancy_limit = Column(Integer, nullable=False)         # CTO #2
    current_occupancy = Column(Integer, default=0)            # CTO #2
    maintenance_status = Column(SAEnum(MaintenanceStatus), default=MaintenanceStatus.OPERATIONAL)  # CTO #2
    accessibility_enabled = Column(Boolean, default=False)    # CTO #2
    has_attached_bathroom = Column(Boolean, default=False)
    has_ac = Column(Boolean, default=False)
    monthly_fee = Column(Numeric(10, 2), default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    building = relationship("HostelBuildingModel", back_populates="rooms")
    beds = relationship("HostelBedModel", back_populates="room")


# ── Bed ───────────────────────────────────────────────────────────────────────

class HostelBedModel(Base):
    __tablename__ = "hostel_beds"

    id = Column(String, primary_key=True, default=_uuid)
    room_id = Column(String, ForeignKey("hostel_rooms.id"), nullable=False)
    bed_number = Column(String(20), nullable=False)
    status = Column(SAEnum(BedStatus), default=BedStatus.AVAILABLE)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    room = relationship("HostelRoomModel", back_populates="beds")
    allocations = relationship("HostelAllocationModel", back_populates="bed")


# ── Allocation ────────────────────────────────────────────────────────────────

class HostelAllocationModel(Base):
    """Active allocation record. One active allocation per student at a time."""
    __tablename__ = "hostel_allocations"

    id = Column(String, primary_key=True, default=_uuid)
    student_id = Column(String, nullable=False, index=True)
    bed_id = Column(String, ForeignKey("hostel_beds.id"), nullable=False)
    mess_id = Column(String, ForeignKey("hostel_messes.id"), nullable=True)
    academic_session = Column(String(20), nullable=False)
    status = Column(SAEnum(AllocationStatus), default=AllocationStatus.ACTIVE)
    allocated_at = Column(DateTime, default=datetime.utcnow)
    allocated_by = Column(String, nullable=True)   # Warden / Admin user ID
    vacated_at = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    bed = relationship("HostelBedModel", back_populates="allocations")
    mess = relationship("MessModel", back_populates="allocations")


class HostelAllocationHistoryModel(Base):
    """CTO Enhancement #3: Immutable audit history for every allocation lifecycle event."""
    __tablename__ = "hostel_allocation_history"

    id = Column(String, primary_key=True, default=_uuid)
    allocation_id = Column(String, nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    action = Column(SAEnum(AllocationHistoryAction), nullable=False)
    from_bed_id = Column(String, nullable=True)
    to_bed_id = Column(String, nullable=True)
    academic_session = Column(String(20), nullable=True)
    reason = Column(Text, nullable=True)
    performed_by = Column(String, nullable=True)
    performed_at = Column(DateTime, default=datetime.utcnow)
    metadata_json = Column(Text, nullable=True)   # JSON-serialised audit payload


# ── Mess ───────────────────────────────────────────────────────────────────────

class MessModel(Base):
    __tablename__ = "hostel_messes"

    id = Column(String, primary_key=True, default=_uuid)
    building_id = Column(String, ForeignKey("hostel_buildings.id"), nullable=True)
    name = Column(String(120), nullable=False)
    capacity = Column(Integer, default=200)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    building = relationship("HostelBuildingModel", back_populates="messes")
    allocations = relationship("HostelAllocationModel", back_populates="mess")
    mess_attendance = relationship("MessAttendanceModel", back_populates="mess")


class MessAttendanceModel(Base):
    """Mess meal attendance per student per meal slot."""
    __tablename__ = "hostel_mess_attendance"

    id = Column(String, primary_key=True, default=_uuid)
    mess_id = Column(String, ForeignKey("hostel_messes.id"), nullable=False)
    student_id = Column(String, nullable=False, index=True)
    meal_date = Column(Date, nullable=False)
    meal_type = Column(SAEnum(MessMealType), nullable=False)
    is_present = Column(Boolean, default=False)
    recorded_by = Column(String, nullable=True)
    recorded_at = Column(DateTime, default=datetime.utcnow)

    mess = relationship("MessModel", back_populates="mess_attendance")


# ── Night Pass ────────────────────────────────────────────────────────────────

class NightPassModel(Base):
    """
    CTO Enhancement #4: Night pass workflow with optional PARENT_APPROVED stage.
    Lifecycle: PENDING → PARENT_APPROVED (optional) → WARDEN_APPROVED → ACTIVE → RETURNED | OVERDUE
    """
    __tablename__ = "hostel_night_passes"

    id = Column(String, primary_key=True, default=_uuid)
    student_id = Column(String, nullable=False, index=True)
    destination = Column(String(200), nullable=False)
    purpose = Column(Text, nullable=True)
    departure_datetime = Column(DateTime, nullable=False)
    expected_return_datetime = Column(DateTime, nullable=False)
    actual_return_datetime = Column(DateTime, nullable=True)
    status = Column(SAEnum(NightPassStatus), default=NightPassStatus.PENDING)

    # Parent approval (CTO Enhancement #4)
    requires_parent_approval = Column(Boolean, default=False)
    parent_approved_at = Column(DateTime, nullable=True)
    parent_approved_by = Column(String, nullable=True)    # Contact ID / guardian ID
    parent_approval_remarks = Column(Text, nullable=True)

    # Warden approval
    warden_id = Column(String, nullable=True)
    warden_approved_at = Column(DateTime, nullable=True)
    warden_remarks = Column(Text, nullable=True)

    # Rejection
    rejected_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ── Gate Scan ─────────────────────────────────────────────────────────────────

class HostelGateScanModel(Base):
    """
    CTO Enhancement #5: Enhanced gate scan metadata with scan source,
    gate ID, operator, device ID, and optional GPS coordinates.
    """
    __tablename__ = "hostel_gate_scans"

    id = Column(String, primary_key=True, default=_uuid)
    student_id = Column(String, nullable=False, index=True)
    scan_type = Column(SAEnum(GateScanType), nullable=False)
    scan_source = Column(SAEnum(GateScanSource), default=GateScanSource.RFID)  # CTO #5
    gate_id = Column(String(50), nullable=True)        # CTO #5
    device_id = Column(String(100), nullable=True)     # CTO #5
    operator_id = Column(String, nullable=True)        # CTO #5 – security staff user ID
    gps_lat = Column(Float, nullable=True)             # CTO #5 – optional GPS
    gps_lng = Column(Float, nullable=True)             # CTO #5 – optional GPS
    night_pass_id = Column(String, nullable=True)      # Link to night pass if applicable
    remarks = Column(Text, nullable=True)
    scanned_at = Column(DateTime, default=datetime.utcnow)


# ── Roll-Call Attendance ──────────────────────────────────────────────────────

class HostelRollCallModel(Base):
    """Hostel roll-call / headcount per session."""
    __tablename__ = "hostel_roll_calls"

    id = Column(String, primary_key=True, default=_uuid)
    building_id = Column(String, ForeignKey("hostel_buildings.id"), nullable=False)
    roll_call_date = Column(Date, nullable=False)
    roll_call_time = Column(DateTime, nullable=False)
    conducted_by = Column(String, nullable=True)
    total_students = Column(Integer, default=0)
    present_count = Column(Integer, default=0)
    absent_count = Column(Integer, default=0)
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class HostelRollCallEntryModel(Base):
    """Individual student entry in a roll call."""
    __tablename__ = "hostel_roll_call_entries"

    id = Column(String, primary_key=True, default=_uuid)
    roll_call_id = Column(String, ForeignKey("hostel_roll_calls.id"), nullable=False)
    student_id = Column(String, nullable=False)
    is_present = Column(Boolean, default=False)
    night_pass_id = Column(String, nullable=True)   # Absent-with-pass cross-reference
    remarks = Column(Text, nullable=True)


# ── Visitor Management ────────────────────────────────────────────────────────

class HostelVisitorModel(Base):
    """
    CTO Enhancement #6: Visitor security enhancements — photo, approval,
    verification, and blacklist support.
    """
    __tablename__ = "hostel_visitors"

    id = Column(String, primary_key=True, default=_uuid)
    student_id = Column(String, nullable=False, index=True)  # Host student
    visitor_name = Column(String(120), nullable=False)
    visitor_relationship = Column(String(60), nullable=True)
    visitor_phone = Column(String(20), nullable=True)
    visitor_id_type = Column(String(40), nullable=True)      # Aadhar / Passport / etc.
    visitor_id_number = Column(String(60), nullable=True)
    visitor_photo_url = Column(String(500), nullable=True)   # CTO #6 – photo capture
    purpose = Column(Text, nullable=True)
    status = Column(SAEnum(VisitorStatus), default=VisitorStatus.PENDING)

    # Approval chain (CTO #6)
    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    approval_remarks = Column(Text, nullable=True)

    # Blacklist (CTO #6)
    is_blacklisted = Column(Boolean, default=False)
    blacklist_reason = Column(Text, nullable=True)
    blacklisted_by = Column(String, nullable=True)
    blacklisted_at = Column(DateTime, nullable=True)

    # Visit timing
    expected_visit_date = Column(Date, nullable=True)
    check_in_at = Column(DateTime, nullable=True)
    check_out_at = Column(DateTime, nullable=True)
    gate_pass_number = Column(String(50), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ── Incident ──────────────────────────────────────────────────────────────────

class HostelIncidentModel(Base):
    __tablename__ = "hostel_incidents"

    id = Column(String, primary_key=True, default=_uuid)
    building_id = Column(String, ForeignKey("hostel_buildings.id"), nullable=True)
    reported_by = Column(String, nullable=False)
    involved_student_ids = Column(Text, nullable=True)  # JSON list of student IDs
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    severity = Column(SAEnum(IncidentSeverity), default=IncidentSeverity.LOW)
    status = Column(SAEnum(IncidentStatus), default=IncidentStatus.OPEN)
    action_taken = Column(Text, nullable=True)
    resolved_by = Column(String, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    incident_date = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# ── Hostel Clearance ──────────────────────────────────────────────────────────

class HostelClearanceModel(Base):
    """
    CTO Enhancement #7: Composite hostel clearance readiness.
    Tracks individual clearance checks before hostel exit is granted.
    """
    __tablename__ = "hostel_clearances"

    id = Column(String, primary_key=True, default=_uuid)
    student_id = Column(String, nullable=False, unique=True, index=True)
    academic_session = Column(String(20), nullable=False)

    # Individual gates
    bed_returned = Column(Boolean, default=False)
    mess_dues_cleared = Column(Boolean, default=False)
    hostel_dues_cleared = Column(Boolean, default=False)
    property_returned = Column(Boolean, default=False)
    no_pending_incidents = Column(Boolean, default=False)

    # Composite status
    overall_status = Column(SAEnum(ClearanceStatus), default=ClearanceStatus.PENDING)
    cleared_by = Column(String, nullable=True)
    cleared_at = Column(DateTime, nullable=True)
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
