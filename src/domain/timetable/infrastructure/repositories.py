from typing import List, Optional, Tuple
from datetime import date, time, datetime
from sqlalchemy.orm import Session, joinedload

from sqlalchemy import and_, or_, not_, func
from src.domain.timetable.infrastructure.models import (
    BellScheduleModel,
    TimeSlotModel,
    ClassroomModel,
    TimetableHeaderModel,
    TimetableSlotModel,
    TeacherSubstitutionModel,
    SubjectConstraintModel,
    TeacherPreferenceModel,
)
from src.shared.domain.enums import (
    DayOfWeek,
    TimetableStatus,
    SubstitutionStatus,
)


class BellScheduleRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_schedule(self, schedule: BellScheduleModel) -> BellScheduleModel:
        self.db.add(schedule)
        self.db.commit()
        return schedule



    def get_by_id(self, schedule_id: str, tenant_id: str) -> Optional[BellScheduleModel]:
        return (
            self.db.query(BellScheduleModel)
            .options(joinedload(BellScheduleModel.time_slots))
            .filter(
                BellScheduleModel.id == schedule_id,
                BellScheduleModel.tenant_id == tenant_id,
                BellScheduleModel.deleted_at.is_(None),
            )
            .first()
        )

    def list_by_campus(self, campus_id: str, tenant_id: str) -> List[BellScheduleModel]:
        return (
            self.db.query(BellScheduleModel)
            .options(joinedload(BellScheduleModel.time_slots))
            .filter(
                BellScheduleModel.campus_id == campus_id,
                BellScheduleModel.tenant_id == tenant_id,
                BellScheduleModel.deleted_at.is_(None),
            )
            .all()
        )

    def save_time_slot(self, slot: TimeSlotModel) -> TimeSlotModel:
        self.db.add(slot)
        self.db.commit()
        self.db.refresh(slot)
        return slot


class ClassroomRepository:
    def __init__(self, db: Session):
        self.db = db

    def save(self, room: ClassroomModel) -> ClassroomModel:
        self.db.add(room)
        self.db.commit()
        self.db.refresh(room)
        return room

    def get_by_id(self, room_id: str, tenant_id: str) -> Optional[ClassroomModel]:
        return (
            self.db.query(ClassroomModel)
            .filter(
                ClassroomModel.id == room_id,
                ClassroomModel.tenant_id == tenant_id,
                ClassroomModel.deleted_at.is_(None),
            )
            .first()
        )

    def list_by_campus(self, campus_id: str, tenant_id: str) -> List[ClassroomModel]:
        return (
            self.db.query(ClassroomModel)
            .filter(
                ClassroomModel.campus_id == campus_id,
                ClassroomModel.tenant_id == tenant_id,
                ClassroomModel.deleted_at.is_(None),
            )
            .all()
        )


class TimetableRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_header(self, header: TimetableHeaderModel) -> TimetableHeaderModel:
        self.db.add(header)
        self.db.commit()
        self.db.refresh(header)
        return header

    def get_header_by_id(self, header_id: str, tenant_id: str) -> Optional[TimetableHeaderModel]:
        return (
            self.db.query(TimetableHeaderModel)
            .filter(
                TimetableHeaderModel.id == header_id,
                TimetableHeaderModel.tenant_id == tenant_id,
                TimetableHeaderModel.deleted_at.is_(None),
            )
            .first()
        )

    def get_active_published_header(
        self, section_id: str, tenant_id: str, target_date: date
    ) -> Optional[TimetableHeaderModel]:
        return (
            self.db.query(TimetableHeaderModel)
            .filter(
                TimetableHeaderModel.section_id == section_id,
                TimetableHeaderModel.tenant_id == tenant_id,
                TimetableHeaderModel.status == TimetableStatus.PUBLISHED,
                TimetableHeaderModel.effective_from <= target_date,
                or_(
                    TimetableHeaderModel.effective_to.is_(None),
                    TimetableHeaderModel.effective_to >= target_date,
                ),
                TimetableHeaderModel.deleted_at.is_(None),
            )
            .order_by(TimetableHeaderModel.version.desc())
            .first()
        )

    def save_slot(self, slot: TimetableSlotModel) -> TimetableSlotModel:
        self.db.add(slot)
        self.db.commit()
        self.db.refresh(slot)
        return slot

    def get_slots_by_timetable(self, timetable_id: str, tenant_id: str) -> List[TimetableSlotModel]:
        return (
            self.db.query(TimetableSlotModel)
            .filter(
                TimetableSlotModel.timetable_id == timetable_id,
                TimetableSlotModel.tenant_id == tenant_id,
            )
            .all()
        )

    # Overlap Check Queries across Published/Pending Timetables
    def check_teacher_conflict(
        self, teacher_id: str, day_of_week: DayOfWeek, time_slot_id: str, tenant_id: str, exclude_header_id: Optional[str] = None
    ) -> List[TimetableSlotModel]:
        query = (
            self.db.query(TimetableSlotModel)
            .join(TimetableHeaderModel, TimetableSlotModel.timetable_id == TimetableHeaderModel.id)
            .filter(
                TimetableSlotModel.teacher_id == teacher_id,
                TimetableSlotModel.day_of_week == day_of_week,
                TimetableSlotModel.time_slot_id == time_slot_id,
                TimetableSlotModel.tenant_id == tenant_id,
                TimetableHeaderModel.status.in_([TimetableStatus.PUBLISHED, TimetableStatus.PENDING_APPROVAL]),
                TimetableHeaderModel.deleted_at.is_(None),
            )
        )
        if exclude_header_id:
            query = query.filter(TimetableSlotModel.timetable_id != exclude_header_id)
        return query.all()

    def check_room_conflict(
        self, room_id: str, day_of_week: DayOfWeek, time_slot_id: str, tenant_id: str, exclude_header_id: Optional[str] = None
    ) -> List[TimetableSlotModel]:
        query = (
            self.db.query(TimetableSlotModel)
            .join(TimetableHeaderModel, TimetableSlotModel.timetable_id == TimetableHeaderModel.id)
            .filter(
                TimetableSlotModel.room_id == room_id,
                TimetableSlotModel.day_of_week == day_of_week,
                TimetableSlotModel.time_slot_id == time_slot_id,
                TimetableSlotModel.tenant_id == tenant_id,
                TimetableHeaderModel.status.in_([TimetableStatus.PUBLISHED, TimetableStatus.PENDING_APPROVAL]),
                TimetableHeaderModel.deleted_at.is_(None),
            )
        )
        if exclude_header_id:
            query = query.filter(TimetableSlotModel.timetable_id != exclude_header_id)
        return query.all()

    def check_section_conflict(
        self, timetable_id: str, day_of_week: DayOfWeek, time_slot_id: str, tenant_id: str
    ) -> List[TimetableSlotModel]:
        return (
            self.db.query(TimetableSlotModel)
            .filter(
                TimetableSlotModel.timetable_id == timetable_id,
                TimetableSlotModel.day_of_week == day_of_week,
                TimetableSlotModel.time_slot_id == time_slot_id,
                TimetableSlotModel.tenant_id == tenant_id,
            )
            .all()
        )

    def get_teacher_weekly_slots(
        self, teacher_id: str, tenant_id: str, academic_year_id: str
    ) -> List[TimetableSlotModel]:
        return (
            self.db.query(TimetableSlotModel)
            .join(TimetableHeaderModel, TimetableSlotModel.timetable_id == TimetableHeaderModel.id)
            .filter(
                TimetableSlotModel.teacher_id == teacher_id,
                TimetableSlotModel.tenant_id == tenant_id,
                TimetableHeaderModel.academic_year_id == academic_year_id,
                TimetableHeaderModel.status == TimetableStatus.PUBLISHED,
                TimetableHeaderModel.deleted_at.is_(None),
            )
            .all()
        )


class TeacherSubstitutionRepository:
    def __init__(self, db: Session):
        self.db = db

    def save(self, sub: TeacherSubstitutionModel) -> TeacherSubstitutionModel:
        self.db.add(sub)
        self.db.commit()
        self.db.refresh(sub)
        return sub

    def get_substitutions_by_date(
        self, target_date: date, tenant_id: str
    ) -> List[TeacherSubstitutionModel]:
        return (
            self.db.query(TeacherSubstitutionModel)
            .filter(
                TeacherSubstitutionModel.date == target_date,
                TeacherSubstitutionModel.tenant_id == tenant_id,
                TeacherSubstitutionModel.status != SubstitutionStatus.CANCELLED,
            )
            .all()
        )

    def is_substitute_busy(
        self, substitute_teacher_id: str, target_date: date, day_of_week: DayOfWeek, time_slot_id: str, tenant_id: str
    ) -> bool:
        # Check if already booked as substitute
        sub_booked = (
            self.db.query(TeacherSubstitutionModel)
            .join(TimetableSlotModel, TeacherSubstitutionModel.timetable_slot_id == TimetableSlotModel.id)
            .filter(
                TeacherSubstitutionModel.substitute_teacher_id == substitute_teacher_id,
                TeacherSubstitutionModel.date == target_date,
                TeacherSubstitutionModel.tenant_id == tenant_id,
                TeacherSubstitutionModel.status != SubstitutionStatus.CANCELLED,
                TimetableSlotModel.time_slot_id == time_slot_id,
            )
            .first()
        )
        if sub_booked:
            return True

        # Check regular published slots
        regular_slot = (
            self.db.query(TimetableSlotModel)
            .join(TimetableHeaderModel, TimetableSlotModel.timetable_id == TimetableHeaderModel.id)
            .filter(
                TimetableSlotModel.teacher_id == substitute_teacher_id,
                TimetableSlotModel.day_of_week == day_of_week,
                TimetableSlotModel.time_slot_id == time_slot_id,
                TimetableSlotModel.tenant_id == tenant_id,
                TimetableHeaderModel.status == TimetableStatus.PUBLISHED,
                TimetableHeaderModel.deleted_at.is_(None),
            )
            .first()
        )
        return regular_slot is not None
