import uuid
from datetime import datetime, date, time
from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    Date,
    Time,
    DateTime,
    Enum as SQLEnum,
    ForeignKey,
    Index,
    JSON,
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base
from src.shared.domain.enums import (
    DayOfWeek,
    PeriodType,
    TimetableStatus,
    RoomType,
    SubstitutionStatus,
)


class BellScheduleModel(Base):
    """Represents a schedule shift (e.g. Morning, Evening, Ramadan, Special Exam)."""

    __tablename__ = "bell_schedules"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    created_by = Column(String, nullable=True)
    updated_by = Column(String, nullable=True)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(String, nullable=True)

    time_slots = relationship(
        "TimeSlotModel",
        back_populates="bell_schedule",
        cascade="all, delete-orphan",
        lazy="joined",
    )



class TimeSlotModel(Base):
    """Specific periods within a Bell Schedule."""

    __tablename__ = "timetable_time_slots"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    bell_schedule_id = Column(
        String, ForeignKey("bell_schedules.id"), nullable=False, index=True
    )
    period_number = Column(Integer, nullable=False)
    name = Column(String, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    period_type = Column(SQLEnum(PeriodType), default=PeriodType.ACADEMIC, nullable=False)
    is_break = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    bell_schedule = relationship("BellScheduleModel", back_populates="time_slots")


class ClassroomModel(Base):
    """Rooms and physical spaces for class/lab allocations."""

    __tablename__ = "classrooms"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    code = Column(String, nullable=False)
    capacity = Column(Integer, default=40, nullable=False)
    room_type = Column(SQLEnum(RoomType), default=RoomType.CLASSROOM, nullable=False)
    building = Column(String, nullable=True)
    floor = Column(String, nullable=True)
    equipment = Column(JSON, nullable=True)
    is_accessible = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(String, nullable=True)


class TimetableHeaderModel(Base):
    """Header record representing a versioned, published or draft timetable."""

    __tablename__ = "timetable_headers"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    campus_id = Column(String, nullable=False, index=True)
    academic_year_id = Column(String, nullable=False, index=True)
    term_id = Column(String, nullable=False, index=True)
    class_id = Column(String, nullable=False, index=True)
    section_id = Column(String, nullable=False, index=True)
    bell_schedule_id = Column(
        String, ForeignKey("bell_schedules.id"), nullable=False, index=True
    )

    name = Column(String, nullable=False)
    version = Column(Integer, default=1, nullable=False)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)
    status = Column(
        SQLEnum(TimetableStatus), default=TimetableStatus.DRAFT, nullable=False, index=True
    )

    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    published_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    created_by = Column(String, nullable=True)
    updated_by = Column(String, nullable=True)
    deleted_at = Column(DateTime, nullable=True)
    deleted_by = Column(String, nullable=True)

    slots = relationship(
        "TimetableSlotModel", back_populates="timetable", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_tt_header_status_section", "tenant_id", "section_id", "status"),
        Index("ix_tt_header_campus_term", "tenant_id", "campus_id", "academic_year_id", "term_id"),
    )


class TimetableSlotModel(Base):
    """Individual assigned slot in a timetable (section, subject, teacher, room, time slot)."""

    __tablename__ = "timetable_slots"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    timetable_id = Column(
        String, ForeignKey("timetable_headers.id"), nullable=False, index=True
    )
    day_of_week = Column(SQLEnum(DayOfWeek), nullable=False)
    time_slot_id = Column(
        String, ForeignKey("timetable_time_slots.id"), nullable=False, index=True
    )
    subject_id = Column(String, nullable=False, index=True)
    teacher_id = Column(String, nullable=False, index=True)  # employee_id
    room_id = Column(
        String, ForeignKey("classrooms.id"), nullable=False, index=True
    )
    is_double_period = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    timetable = relationship("TimetableHeaderModel", back_populates="slots")
    time_slot = relationship("TimeSlotModel")
    room = relationship("ClassroomModel")

    __table_args__ = (
        Index("ix_tt_slots_teacher_time", "tenant_id", "teacher_id", "day_of_week", "time_slot_id"),
        Index("ix_tt_slots_room_time", "tenant_id", "room_id", "day_of_week", "time_slot_id"),
        Index("ix_tt_slots_section_time", "tenant_id", "timetable_id", "day_of_week", "time_slot_id"),
    )


class TeacherSubstitutionModel(Base):
    """Substitute teacher allocations for specific dates/slots."""

    __tablename__ = "teacher_substitutions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    timetable_slot_id = Column(
        String, ForeignKey("timetable_slots.id"), nullable=False, index=True
    )
    date = Column(Date, nullable=False, index=True)
    original_teacher_id = Column(String, nullable=False, index=True)
    substitute_teacher_id = Column(String, nullable=False, index=True)
    reason = Column(String, nullable=True)
    status = Column(
        SQLEnum(SubstitutionStatus),
        default=SubstitutionStatus.ASSIGNED,
        nullable=False,
        index=True,
    )
    approved_by = Column(String, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    timetable_slot = relationship("TimetableSlotModel")

    __table_args__ = (
        Index("ix_substitutions_date_substitute", "tenant_id", "date", "substitute_teacher_id"),
    )


class SubjectConstraintModel(Base):
    """Subject requirements (weekly frequency, lab requirements, double periods)."""

    __tablename__ = "subject_constraints"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    subject_id = Column(String, nullable=False, index=True)
    class_id = Column(String, nullable=False, index=True)
    weekly_frequency = Column(Integer, default=4, nullable=False)
    is_double_period = Column(Boolean, default=False, nullable=False)
    requires_lab = Column(Boolean, default=False, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )


class TeacherPreferenceModel(Base):
    """Teacher availability preferences and maximum daily workload constraints."""

    __tablename__ = "teacher_preferences"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    tenant_id = Column(String, nullable=False, index=True)
    teacher_id = Column(String, nullable=False, unique=True, index=True)
    preferred_days = Column(JSON, nullable=True)
    unavailable_days = Column(JSON, nullable=True)
    max_daily_periods = Column(Integer, default=6, nullable=False)
    max_consecutive_periods = Column(Integer, default=3, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
