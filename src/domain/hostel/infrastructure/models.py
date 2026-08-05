"""
Phase 3.3 — Milestone 10: Hostel / Boarding Management Engine
SQLAlchemy Domain Models (all inheriting BaseEntity for Multi-Tenant RLS, OCC, Soft Delete, Audit)
"""

import uuid
from datetime import datetime, date, time, UTC
from enum import Enum as PyEnum
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    Date, DateTime, Time as SQLTime, Enum as SQLEnum, ForeignKey, JSON, Text, Numeric
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base, BaseEntity


# ── M10 ENUMS ─────────────────────────────────────────────────────────────────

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


class RoomType(str, PyEnum):
    SINGLE = "SINGLE"
    DOUBLE = "DOUBLE"
    TRIPLE = "TRIPLE"
    DORMITORY = "DORMITORY"


class HostelGender(str, PyEnum):
    BOYS = "BOYS"
    GIRLS = "GIRLS"
    COED = "COED"


class LeaveStatus(str, PyEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class VisitorStatus(str, PyEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    CHECKED_IN = "CHECKED_IN"
    CHECKED_OUT = "CHECKED_OUT"
    REJECTED = "REJECTED"


class MaintenanceStatus(str, PyEnum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class MealType(str, PyEnum):
    BREAKFAST = "BREAKFAST"
    LUNCH = "LUNCH"
    SNACKS = "SNACKS"
    DINNER = "DINNER"


# ── HOSTEL INFRASTRUCTURE & ROOMS ────────────────────────────────────────────

class HostelDB(BaseEntity):
    """Hostel master record."""
    __tablename__ = "hostels_v2"

    name = Column(String(200), nullable=False, index=True)
    code = Column(String(50), nullable=False, unique=True, index=True)
    hostel_type = Column(SQLEnum(HostelGender), default=HostelGender.BOYS, nullable=False)
    warden_id = Column(String, nullable=True, index=True)
    capacity = Column(Integer, default=100, nullable=False)
    current_occupancy = Column(Integer, default=0, nullable=False)
    notes = Column(Text, nullable=True)

    buildings = relationship("HostelBuildingDB", back_populates="hostel", cascade="all, delete-orphan")


class HostelBuildingDB(BaseEntity):
    """Building within a hostel complex."""
    __tablename__ = "hostel_buildings_v2"

    hostel_id = Column(String, ForeignKey("hostels_v2.id"), nullable=False, index=True)
    building_name = Column(String(150), nullable=False, index=True)
    building_code = Column(String(50), nullable=False, index=True)
    total_floors = Column(Integer, default=3, nullable=False)

    hostel = relationship("HostelDB", back_populates="buildings")
    floors = relationship("HostelFloorDB", back_populates="building", cascade="all, delete-orphan")


class HostelFloorDB(BaseEntity):
    """Floor inside a building."""
    __tablename__ = "hostel_floors_v2"

    building_id = Column(String, ForeignKey("hostel_buildings_v2.id"), nullable=False, index=True)
    floor_name = Column(String(100), nullable=False)
    floor_number = Column(Integer, nullable=False)

    building = relationship("HostelBuildingDB", back_populates="floors")
    rooms = relationship("HostelRoomDB", back_populates="floor", cascade="all, delete-orphan")


class HostelRoomDB(BaseEntity):
    """Hostel room record."""
    __tablename__ = "hostel_rooms_v2"

    floor_id = Column(String, ForeignKey("hostel_floors_v2.id"), nullable=False, index=True)
    building_id = Column(String, ForeignKey("hostel_buildings_v2.id"), nullable=False, index=True)
    hostel_id = Column(String, ForeignKey("hostels_v2.id"), nullable=False, index=True)
    room_number = Column(String(50), nullable=False, index=True)
    room_type = Column(SQLEnum(RoomType), default=RoomType.DOUBLE, nullable=False)
    capacity = Column(Integer, default=2, nullable=False)
    current_occupancy = Column(Integer, default=0, nullable=False)
    is_under_maintenance = Column(Boolean, default=False, nullable=False)
    rent_per_term = Column(Numeric(12, 2), default=0.0, nullable=False)

    floor = relationship("HostelFloorDB", back_populates="rooms")
    beds = relationship("HostelBedDB", back_populates="room", cascade="all, delete-orphan")


class HostelBedDB(BaseEntity):
    """Physical bed inside a room."""
    __tablename__ = "hostel_beds_v2"

    room_id = Column(String, ForeignKey("hostel_rooms_v2.id"), nullable=False, index=True)
    bed_number = Column(String(50), nullable=False, index=True)
    status = Column(SQLEnum(BedStatus), default=BedStatus.AVAILABLE, nullable=False)

    room = relationship("HostelRoomDB", back_populates="beds")


# ── ALLOCATIONS, WAITING LIST & TRANSFERS ────────────────────────────────────

class HostelAllocationDB(BaseEntity):
    """Student bed allocation record."""
    __tablename__ = "hostel_allocations_v2"

    student_id = Column(String, nullable=False, index=True)
    hostel_id = Column(String, ForeignKey("hostels_v2.id"), nullable=False, index=True)
    building_id = Column(String, ForeignKey("hostel_buildings_v2.id"), nullable=False)
    room_id = Column(String, ForeignKey("hostel_rooms_v2.id"), nullable=False, index=True)
    bed_id = Column(String, ForeignKey("hostel_beds_v2.id"), nullable=False, index=True)
    allocation_date = Column(Date, default=lambda: date.today(), nullable=False)
    status = Column(SQLEnum(AllocationStatus), default=AllocationStatus.ACTIVE, nullable=False)
    term_id = Column(String, nullable=True)


class HostelWaitingListDB(BaseEntity):
    """FIFO queue for hostel allocation requests."""
    __tablename__ = "hostel_waiting_lists_v2"

    student_id = Column(String, nullable=False, index=True)
    hostel_id = Column(String, ForeignKey("hostels_v2.id"), nullable=False, index=True)
    preferred_room_type = Column(SQLEnum(RoomType), default=RoomType.DOUBLE, nullable=False)
    queue_position = Column(Integer, default=1, nullable=False)
    status = Column(String(50), default="PENDING", nullable=False)
    requested_date = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


class RoomTransferDB(BaseEntity):
    """Room transfer transaction log."""
    __tablename__ = "hostel_room_transfers_v2"

    allocation_id = Column(String, ForeignKey("hostel_allocations_v2.id"), nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    from_bed_id = Column(String, ForeignKey("hostel_beds_v2.id"), nullable=False)
    to_bed_id = Column(String, ForeignKey("hostel_beds_v2.id"), nullable=False)
    from_room_id = Column(String, ForeignKey("hostel_rooms_v2.id"), nullable=False)
    to_room_id = Column(String, ForeignKey("hostel_rooms_v2.id"), nullable=False)
    reason = Column(Text, nullable=True)
    status = Column(String(50), default="COMPLETED", nullable=False)
    transferred_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


# ── CHECK-IN / CHECK-OUT, VISITORS, LEAVE ────────────────────────────────────

class CheckInDB(BaseEntity):
    """Student check-in timestamp log."""
    __tablename__ = "hostel_checkins_v2"

    allocation_id = Column(String, ForeignKey("hostel_allocations_v2.id"), nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    bed_id = Column(String, ForeignKey("hostel_beds_v2.id"), nullable=False)
    check_in_time = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    remarks = Column(Text, nullable=True)


class CheckOutDB(BaseEntity):
    """Student check-out timestamp log."""
    __tablename__ = "hostel_checkouts_v2"

    allocation_id = Column(String, ForeignKey("hostel_allocations_v2.id"), nullable=False, index=True)
    student_id = Column(String, nullable=False, index=True)
    bed_id = Column(String, ForeignKey("hostel_beds_v2.id"), nullable=False)
    check_out_time = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    leave_request_id = Column(String, ForeignKey("hostel_leave_requests_v2.id"), nullable=True)
    remarks = Column(Text, nullable=True)


class VisitorLogDB(BaseEntity):
    """Hostel visitor register."""
    __tablename__ = "hostel_visitor_logs_v2"

    student_id = Column(String, nullable=False, index=True)
    visitor_name = Column(String(150), nullable=False)
    visitor_phone = Column(String(30), nullable=False)
    relation = Column(String(50), nullable=False)
    purpose = Column(String(200), nullable=True)
    check_in_time = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    check_out_time = Column(DateTime, nullable=True)
    status = Column(SQLEnum(VisitorStatus), default=VisitorStatus.CHECKED_IN, nullable=False)


class LeaveRequestDB(BaseEntity):
    """Hostel night-out / outing leave request."""
    __tablename__ = "hostel_leave_requests_v2"

    student_id = Column(String, nullable=False, index=True)
    leave_type = Column(String(50), default="OUTING", nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(SQLEnum(LeaveStatus), default=LeaveStatus.PENDING, nullable=False)
    approved_by = Column(String, nullable=True)


# ── ATTENDANCE & MESS ─────────────────────────────────────────────────────────

class HostelAttendanceDB(BaseEntity):
    """Night curfew hostel attendance record."""
    __tablename__ = "hostel_attendances_v2"

    student_id = Column(String, nullable=False, index=True)
    hostel_id = Column(String, ForeignKey("hostels_v2.id"), nullable=False, index=True)
    room_id = Column(String, ForeignKey("hostel_rooms_v2.id"), nullable=False)
    attendance_date = Column(Date, default=lambda: date.today(), nullable=False, index=True)
    status = Column(String(50), default="PRESENT", nullable=False)
    remarks = Column(Text, nullable=True)


class MessPlanDB(BaseEntity):
    """Mess meal subscription plan."""
    __tablename__ = "hostel_mess_plans_v2"

    plan_name = Column(String(150), nullable=False, index=True)
    plan_code = Column(String(50), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    monthly_cost = Column(Numeric(12, 2), default=0.0, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)


class MessAttendanceDB(BaseEntity):
    """Append-only mess meal attendance scan log."""
    __tablename__ = "hostel_mess_attendances_v2"

    student_id = Column(String, nullable=False, index=True)
    mess_plan_id = Column(String, ForeignKey("hostel_mess_plans_v2.id"), nullable=True, index=True)
    meal_type = Column(SQLEnum(MealType), default=MealType.LUNCH, nullable=False)
    meal_date = Column(Date, default=lambda: date.today(), nullable=False, index=True)
    scan_source = Column(String(50), default="RFID", nullable=False)
    scanned_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


# ── INVENTORY, MAINTENANCE, DISCIPLINARY & AUDIT ────────────────────────────

class HostelInventoryDB(BaseEntity):
    """Hostel room / asset inventory log."""
    __tablename__ = "hostel_inventories_v2"

    hostel_id = Column(String, ForeignKey("hostels_v2.id"), nullable=False, index=True)
    room_id = Column(String, ForeignKey("hostel_rooms_v2.id"), nullable=True, index=True)
    item_name = Column(String(150), nullable=False, index=True)
    item_code = Column(String(50), nullable=False, index=True)
    quantity = Column(Integer, default=1, nullable=False)
    condition = Column(String(50), default="GOOD", nullable=False)
    location = Column(String(100), nullable=True)


class MaintenanceRequestDB(BaseEntity):
    """Hostel maintenance / repair request."""
    __tablename__ = "hostel_maintenances_v2"

    hostel_id = Column(String, ForeignKey("hostels_v2.id"), nullable=False, index=True)
    room_id = Column(String, ForeignKey("hostel_rooms_v2.id"), nullable=False, index=True)
    bed_id = Column(String, ForeignKey("hostel_beds_v2.id"), nullable=True)
    issue_description = Column(Text, nullable=False)
    priority = Column(String(50), default="MEDIUM", nullable=False)
    status = Column(SQLEnum(MaintenanceStatus), default=MaintenanceStatus.PENDING, nullable=False)
    cost = Column(Numeric(12, 2), default=0.0, nullable=False)


class HostelDisciplinaryDB(BaseEntity):
    """Hostel disciplinary incident log."""
    __tablename__ = "hostel_disciplinaries_v2"

    student_id = Column(String, nullable=False, index=True)
    hostel_id = Column(String, ForeignKey("hostels_v2.id"), nullable=False, index=True)
    incident_title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    incident_date = Column(Date, default=lambda: date.today(), nullable=False)
    severity = Column(String(50), default="MEDIUM", nullable=False)
    action_taken = Column(String(200), nullable=True)
    fine_amount = Column(Numeric(12, 2), default=0.0, nullable=False)


class HostelAuditDB(BaseEntity):
    """Immutable audit log for all hostel operations."""
    __tablename__ = "hostel_audits_v2"

    event_type = Column(String(100), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    entity_name = Column(String(100), nullable=False)
    entity_id = Column(String, nullable=False)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


class HostelSettingsDB(BaseEntity):
    """Hostel domain tenant settings."""
    __tablename__ = "hostel_settings_v2"

    night_curfew_time = Column(SQLTime, nullable=True)
    visitor_allowed_start_time = Column(SQLTime, nullable=True)
    visitor_allowed_end_time = Column(SQLTime, nullable=True)
    auto_cancel_unclaimed_bed_days = Column(Integer, default=7, nullable=False)
