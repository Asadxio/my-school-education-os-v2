from sqlalchemy import Column, String, Date, Time, DateTime, ForeignKey, Enum, Boolean, Index, UniqueConstraint, Integer
from src.shared.events.outbox import BaseEntity
from src.shared.domain.enums import (
    AttendanceStatus,
    AttendanceType,
    ApprovalStatus,
    PersonType,
    CalendarDayType,
    LeaveStatus,
)

class AttendanceModel(BaseEntity):
    __tablename__ = "attendance_records"

    person_id = Column(String, nullable=False, index=True)
    person_type = Column(Enum(PersonType), nullable=False, index=True)
    date = Column(Date, nullable=False, index=True)
    attendance_type = Column(Enum(AttendanceType), nullable=False, default=AttendanceType.DAILY, index=True)
    status = Column(Enum(AttendanceStatus), nullable=False, index=True)
    remarks = Column(String, nullable=True)
    arrival_time = Column(Time, nullable=True)
    departure_time = Column(Time, nullable=True)
    approval_status = Column(Enum(ApprovalStatus), nullable=False, default=ApprovalStatus.PENDING, index=True)
    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)

    academic_year_id = Column(String, ForeignKey("academics_years.id"), nullable=True, index=True)
    session_id = Column(String, ForeignKey("academics_sessions.id"), nullable=True, index=True)
    campus_id = Column(String, ForeignKey("academics_campuses.id"), nullable=True, index=True)
    class_id = Column(String, ForeignKey("academics_classes.id"), nullable=True, index=True)
    section_id = Column(String, ForeignKey("academics_sections.id"), nullable=True, index=True)
    period_id = Column(String, nullable=True, index=True)

    __table_args__ = (
        Index("idx_attendance_tenant_date_person", "tenant_id", "date", "person_id", "person_type"),
        Index("idx_attendance_tenant_class_section", "tenant_id", "date", "class_id", "section_id"),
        Index("idx_attendance_tenant_type_status", "tenant_id", "date", "person_type", "status"),
    )


class AttendanceCorrectionModel(BaseEntity):
    __tablename__ = "attendance_corrections"

    attendance_record_id = Column(String, ForeignKey("attendance_records.id", ondelete="CASCADE"), nullable=False, index=True)
    old_status = Column(Enum(AttendanceStatus), nullable=False)
    new_status = Column(Enum(AttendanceStatus), nullable=False)
    reason = Column(String, nullable=False)
    requested_by = Column(String, nullable=False)
    status = Column(Enum(ApprovalStatus), nullable=False, default=ApprovalStatus.PENDING, index=True)
    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)


class AttendanceDeviceQueueModel(BaseEntity):
    __tablename__ = "attendance_device_queue"

    device_id = Column(String, nullable=False, index=True)
    scan_sequence = Column(sa_Integer := sa_Integer if 'sa_Integer' in locals() else Integer, nullable=False)
    rfid_card_id = Column(String, nullable=False, index=True)
    scan_time = Column(DateTime, nullable=False)
    sync_status = Column(String, nullable=False, default="PENDING", index=True)
    retry_count = Column(Integer, nullable=False, default=0)
    last_sync_at = Column(DateTime, nullable=True)
    device_timestamp = Column(DateTime, nullable=True)
    server_timestamp = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint("device_id", "scan_sequence", "tenant_id", name="uq_device_sequence"),
    )


class AcademicCalendarModel(BaseEntity):
    __tablename__ = "academic_calendar"

    date = Column(Date, nullable=False, index=True)
    day_type = Column(Enum(CalendarDayType), nullable=False, default=CalendarDayType.WORKING_DAY)
    name = Column(String, nullable=True)

    __table_args__ = (
        Index("idx_calendar_tenant_date", "tenant_id", "date", unique=True),
    )


class LeaveRequestModel(BaseEntity):
    __tablename__ = "leave_requests"

    person_id = Column(String, nullable=False, index=True)
    person_type = Column(Enum(PersonType), nullable=False, index=True)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    status = Column(Enum(LeaveStatus), nullable=False, default=LeaveStatus.DRAFT, index=True)
    reason = Column(String, nullable=True)
    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)

