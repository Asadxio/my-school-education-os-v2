from typing import List, Dict, Any, Optional
from datetime import date, datetime, time
import uuid
from sqlalchemy.orm import Session

from src.domain.timetable.infrastructure.models import (
    BellScheduleModel,
    TimeSlotModel,
    ClassroomModel,
    TimetableHeaderModel,
    TimetableSlotModel,
    TeacherSubstitutionModel,
    TeacherPreferenceModel,
)
from src.domain.timetable.infrastructure.repositories import (
    BellScheduleRepository,
    ClassroomRepository,
    TimetableRepository,
    TeacherSubstitutionRepository,
)
from src.domain.attendance.infrastructure.repositories import AcademicCalendarRepository
from src.shared.events.audit import AuditLog

from src.shared.domain.enums import (
    DayOfWeek,
    PeriodType,
    TimetableStatus,
    SubstitutionStatus,
    CalendarDayType,
)



class TimetableService:
    def __init__(self, db: Session):
        self.db = db
        self.bell_repo = BellScheduleRepository(db)
        self.room_repo = ClassroomRepository(db)
        self.tt_repo = TimetableRepository(db)
        self.sub_repo = TeacherSubstitutionRepository(db)
        self.calendar_repo = AcademicCalendarRepository(db)

    # 1. Bell Schedule Management
    def create_bell_schedule(
        self,
        tenant_id: str,
        campus_id: str,
        name: str,
        description: Optional[str] = None,
        slots: Optional[List[Dict[str, Any]]] = None,
    ) -> BellScheduleModel:
        schedule = BellScheduleModel(
            id=str(uuid.uuid4()),
            tenant_id=tenant_id,
            campus_id=campus_id,
            name=name,
            description=description,
        )

        if slots:
            for s in slots:
                raw_pt = s.get("period_type", PeriodType.ACADEMIC)
                pt = PeriodType(raw_pt) if isinstance(raw_pt, str) else raw_pt
                slot = TimeSlotModel(
                    id=str(uuid.uuid4()),
                    tenant_id=tenant_id,
                    bell_schedule_id=schedule.id,
                    period_number=s["period_number"],
                    name=s["name"],
                    start_time=s["start_time"],
                    end_time=s["end_time"],
                    period_type=pt,
                    is_break=s.get("is_break", False),
                    bell_schedule=schedule,
                )

                schedule.time_slots.append(slot)

        self.bell_repo.save_schedule(schedule)
        self._audit(tenant_id, "BellScheduleModel", schedule.id, "CREATE", "Created Bell Schedule")
        # Re-fetch after audit commit expires session identity map; joinedload loads time_slots eagerly
        return self.bell_repo.get_by_id(schedule.id, tenant_id)
















    # 2. Classroom Management
    def create_classroom(
        self,
        tenant_id: str,
        campus_id: str,
        name: str,
        code: str,
        capacity: int = 40,
        room_type: str = "CLASSROOM",
        building: Optional[str] = None,
        floor: Optional[str] = None,
    ) -> ClassroomModel:
        room = ClassroomModel(
            tenant_id=tenant_id,
            campus_id=campus_id,
            name=name,
            code=code,
            capacity=capacity,
            room_type=room_type,
            building=building,
            floor=floor,
        )
        self.room_repo.save(room)
        self._audit(tenant_id, "ClassroomModel", room.id, "CREATE", f"Created classroom {code}")
        return room

    # 3. Validation & Overlap Engine
    def validate_timetable(self, header_id: str, tenant_id: str) -> Dict[str, Any]:
        header = self.tt_repo.get_header_by_id(header_id, tenant_id)
        if not header:
            raise ValueError(f"Timetable header {header_id} not found")

        slots = self.tt_repo.get_slots_by_timetable(header_id, tenant_id)
        conflicts = []

        # Track internal section slot duplicates
        seen_section_slots = set()

        for slot in slots:
            sec_key = (slot.day_of_week, slot.time_slot_id)
            if sec_key in seen_section_slots:
                conflicts.append(
                    {
                        "type": "SECTION_CONFLICT",
                        "slot_id": slot.id,
                        "message": f"Section already has a subject scheduled on {slot.day_of_week} for period {slot.time_slot_id}",
                    }
                )
            seen_section_slots.add(sec_key)

            # External Teacher Conflicts
            teacher_conflicts = self.tt_repo.check_teacher_conflict(
                slot.teacher_id, slot.day_of_week, slot.time_slot_id, tenant_id, exclude_header_id=header_id
            )
            if teacher_conflicts:
                conflicts.append(
                    {
                        "type": "TEACHER_CONFLICT",
                        "slot_id": slot.id,
                        "teacher_id": slot.teacher_id,
                        "message": f"Teacher {slot.teacher_id} is already scheduled in another section on {slot.day_of_week}",
                    }
                )

            # External Room Conflicts
            room_conflicts = self.tt_repo.check_room_conflict(
                slot.room_id, slot.day_of_week, slot.time_slot_id, tenant_id, exclude_header_id=header_id
            )
            if room_conflicts:
                conflicts.append(
                    {
                        "type": "ROOM_CONFLICT",
                        "slot_id": slot.id,
                        "room_id": slot.room_id,
                        "message": f"Room {slot.room_id} is already occupied on {slot.day_of_week}",
                    }
                )

        is_valid = len(conflicts) == 0
        return {
            "header_id": header_id,
            "is_valid": is_valid,
            "conflicts_count": len(conflicts),
            "conflicts": conflicts,
        }

    # 4. Create Draft Timetable
    def create_timetable_header(
        self,
        tenant_id: str,
        campus_id: str,
        academic_year_id: str,
        term_id: str,
        class_id: str,
        section_id: str,
        bell_schedule_id: str,
        name: str,
        effective_from: date,
        effective_to: Optional[date] = None,
    ) -> TimetableHeaderModel:
        # Determine latest version
        latest_header = (
            self.db.query(TimetableHeaderModel)
            .filter(
                TimetableHeaderModel.section_id == section_id,
                TimetableHeaderModel.tenant_id == tenant_id,
            )
            .order_by(TimetableHeaderModel.version.desc())
            .first()
        )
        new_version = (latest_header.version + 1) if latest_header else 1

        header = TimetableHeaderModel(
            tenant_id=tenant_id,
            campus_id=campus_id,
            academic_year_id=academic_year_id,
            term_id=term_id,
            class_id=class_id,
            section_id=section_id,
            bell_schedule_id=bell_schedule_id,
            name=name,
            version=new_version,
            effective_from=effective_from,
            effective_to=effective_to,
            status=TimetableStatus.DRAFT,
        )
        self.tt_repo.save_header(header)
        self._audit(tenant_id, "TimetableHeaderModel", header.id, "CREATE", f"Created draft timetable v{new_version}")
        return header

    def add_slot(
        self,
        tenant_id: str,
        timetable_id: str,
        day_of_week: DayOfWeek,
        time_slot_id: str,
        subject_id: str,
        teacher_id: str,
        room_id: str,
        is_double_period: bool = False,
    ) -> TimetableSlotModel:
        header = self.tt_repo.get_header_by_id(timetable_id, tenant_id)
        if not header:
            raise ValueError(f"Timetable header {timetable_id} not found")
        if header.status == TimetableStatus.PUBLISHED:
            raise ValueError("Cannot modify slots of a PUBLISHED immutable timetable version")

        slot = TimetableSlotModel(
            tenant_id=tenant_id,
            timetable_id=timetable_id,
            day_of_week=day_of_week,
            time_slot_id=time_slot_id,
            subject_id=subject_id,
            teacher_id=teacher_id,
            room_id=room_id,
            is_double_period=is_double_period,
        )
        self.tt_repo.save_slot(slot)
        from src.shared.caching.redis import evict_cache_by_pattern
        evict_cache_by_pattern(f"timetable:daily:{tenant_id}:*")
        return slot

    # 5. Approve & Publish Timetable (Immutable Versioning)
    def approve_and_publish_timetable(
        self, timetable_id: str, tenant_id: str, approved_by: str
    ) -> TimetableHeaderModel:
        header = self.tt_repo.get_header_by_id(timetable_id, tenant_id)
        if not header:
            raise ValueError(f"Timetable header {timetable_id} not found")

        # Run Validation Engine
        val_result = self.validate_timetable(timetable_id, tenant_id)
        if not val_result["is_valid"]:
            raise ValueError(f"Cannot publish timetable due to {val_result['conflicts_count']} conflicts")

        # Archive existing active published header for this section
        existing_active = self.tt_repo.get_active_published_header(
            header.section_id, tenant_id, header.effective_from
        )
        if existing_active and existing_active.id != header.id:
            existing_active.status = TimetableStatus.ARCHIVED
            self.db.add(existing_active)

        # Update current header to PUBLISHED
        header.status = TimetableStatus.PUBLISHED
        header.approved_by = approved_by
        header.approved_at = datetime.utcnow()
        header.published_at = datetime.utcnow()

        self.tt_repo.save_header(header)
        self._audit(
            tenant_id,
            "TimetableHeaderModel",
            header.id,
            "PUBLISH",
            f"Published timetable v{header.version} by {approved_by}",
        )
        from src.shared.caching.redis import evict_cache_by_pattern
        evict_cache_by_pattern(f"timetable:daily:{tenant_id}:*")
        return header

    # 6. Daily Schedule Lookup with Calendar & Substitution Integration
    def get_daily_schedule(
        self, section_id: str, target_date: date, tenant_id: str
    ) -> Dict[str, Any]:
        from src.shared.caching.redis import redis_client, single_flight
        import json
        
        cache_key = f"timetable:daily:{tenant_id}:{section_id}:{target_date.isoformat()}"
        
        if redis_client:
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    return json.loads(cached)
            except Exception as e:
                logger.error(f"Redis get timetable error: {e}")
                
        def _fetch_timetable():
            # Step A: Check Academic Calendar for Holiday / Non-working Day
            cal_day = self.calendar_repo.get_by_date(target_date)

            if cal_day and cal_day.day_type in [CalendarDayType.HOLIDAY, CalendarDayType.EMERGENCY_CLOSURE, CalendarDayType.WEEKEND]:
                return {
                    "date": str(target_date),
                    "is_working_day": False,
                    "day_type": cal_day.day_type.value,
                    "reason": cal_day.name,
                    "slots": [],
                }

            # Step B: Get Active Published Timetable
            header = self.tt_repo.get_active_published_header(section_id, tenant_id, target_date)
            if not header:
                return {
                    "date": str(target_date),
                    "is_working_day": True,
                    "has_timetable": False,
                    "slots": [],
                }

            # Determine Day of Week
            weekday_map = {
                0: DayOfWeek.MONDAY,
                1: DayOfWeek.TUESDAY,
                2: DayOfWeek.WEDNESDAY,
                3: DayOfWeek.THURSDAY,
                4: DayOfWeek.FRIDAY,
                5: DayOfWeek.SATURDAY,
                6: DayOfWeek.SUNDAY,
            }
            dow = weekday_map[target_date.weekday()]

            slots = (
                self.db.query(TimetableSlotModel)
                .filter(
                    TimetableSlotModel.timetable_id == header.id,
                    TimetableSlotModel.day_of_week == dow,
                    TimetableSlotModel.tenant_id == tenant_id,
                )
                .all()
            )

            # Get Substitutions for this date
            substitutions = self.sub_repo.get_substitutions_by_date(target_date, tenant_id)
            sub_map = {s.timetable_slot_id: s for s in substitutions}

            result_slots = []
            for s in slots:
                sub = sub_map.get(s.id)
                effective_teacher = sub.substitute_teacher_id if sub else s.teacher_id
                result_slots.append(
                    {
                        "slot_id": s.id,
                        "time_slot_id": s.time_slot_id,
                        "subject_id": s.subject_id,
                        "original_teacher_id": s.teacher_id,
                        "effective_teacher_id": effective_teacher,
                        "is_substituted": sub is not None,
                        "substitute_reason": sub.reason if sub else None,
                        "room_id": s.room_id,
                    }
                )

            return {
                "date": str(target_date),
                "day_of_week": dow.value,
                "timetable_id": header.id,
                "version": header.version,
                "is_working_day": True,
                "has_timetable": True,
                "slots": result_slots,
            }
            
        res = single_flight.execute(cache_key, _fetch_timetable)
        
        if redis_client and res:
            try:
                redis_client.setex(cache_key, 3600, json.dumps(res))
            except Exception as e:
                logger.error(f"Redis set timetable error: {e}")
                
        return res

    # 7. Substitute Teacher Workflow
    def assign_substitute_teacher(
        self,
        tenant_id: str,
        timetable_slot_id: str,
        target_date: date,
        substitute_teacher_id: str,
        reason: str,
        approved_by: str,
    ) -> TeacherSubstitutionModel:
        slot = (
            self.db.query(TimetableSlotModel)
            .filter(TimetableSlotModel.id == timetable_slot_id, TimetableSlotModel.tenant_id == tenant_id)
            .first()
        )
        if not slot:
            raise ValueError(f"Timetable slot {timetable_slot_id} not found")

        # Circular/Availability Check: Is Substitute free?
        if self.sub_repo.is_substitute_busy(
            substitute_teacher_id, target_date, slot.day_of_week, slot.time_slot_id, tenant_id
        ):
            raise ValueError(f"Substitute teacher {substitute_teacher_id} is already occupied during period {slot.time_slot_id}")

        sub = TeacherSubstitutionModel(
            tenant_id=tenant_id,
            timetable_slot_id=timetable_slot_id,
            date=target_date,
            original_teacher_id=slot.teacher_id,
            substitute_teacher_id=substitute_teacher_id,
            reason=reason,
            status=SubstitutionStatus.ASSIGNED,
            approved_by=approved_by,
        )
        self.sub_repo.save(sub)
        self._audit(
            tenant_id,
            "TeacherSubstitutionModel",
            sub.id,
            "ASSIGN_SUBSTITUTE",
            f"Assigned substitute {substitute_teacher_id} for original {slot.teacher_id} on {target_date}",
        )
        from src.shared.caching.redis import evict_cache_by_pattern
        evict_cache_by_pattern(f"timetable:daily:{tenant_id}:*")
        return sub

    # 8. Free Teachers & Free Rooms Queries
    def get_free_teachers(
        self, day_of_week: DayOfWeek, time_slot_id: str, tenant_id: str, all_teacher_ids: List[str]
    ) -> List[str]:
        busy_slots = (
            self.db.query(TimetableSlotModel.teacher_id)
            .join(TimetableHeaderModel, TimetableSlotModel.timetable_id == TimetableHeaderModel.id)
            .filter(
                TimetableSlotModel.day_of_week == day_of_week,
                TimetableSlotModel.time_slot_id == time_slot_id,
                TimetableSlotModel.tenant_id == tenant_id,
                TimetableHeaderModel.status == TimetableStatus.PUBLISHED,
                TimetableHeaderModel.deleted_at.is_(None),
            )
            .all()
        )
        busy_teacher_ids = {b[0] for b in busy_slots}
        return [t for t in all_teacher_ids if t not in busy_teacher_ids]

    def get_free_rooms(
        self, day_of_week: DayOfWeek, time_slot_id: str, tenant_id: str, campus_id: str
    ) -> List[ClassroomModel]:
        all_rooms = self.room_repo.list_by_campus(campus_id, tenant_id)
        busy_room_ids = {
            b[0]
            for b in self.db.query(TimetableSlotModel.room_id)
            .join(TimetableHeaderModel, TimetableSlotModel.timetable_id == TimetableHeaderModel.id)
            .filter(
                TimetableSlotModel.day_of_week == day_of_week,
                TimetableSlotModel.time_slot_id == time_slot_id,
                TimetableSlotModel.tenant_id == tenant_id,
                TimetableHeaderModel.status == TimetableStatus.PUBLISHED,
                TimetableHeaderModel.deleted_at.is_(None),
            )
            .all()
        }
        return [r for r in all_rooms if r.id not in busy_room_ids]

    def _audit(self, tenant_id: str, entity_name: str, entity_id: str, action: str, details: str):
        log = AuditLog(
            tenant_id=tenant_id,
            entity_name=entity_name,
            entity_id=entity_id,
            action=action,
            changes=details,
            timestamp=datetime.utcnow(),
        )
        self.db.add(log)
        self.db.commit()

