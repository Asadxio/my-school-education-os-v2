import logging
import time as time_module
import uuid
import json
from typing import List, Dict, Any, Optional
from datetime import date, datetime, time, timedelta
from collections import defaultdict
from sqlalchemy.orm import Session
from sqlalchemy import func

from src.domain.timetable.infrastructure.models import (
    BellScheduleModel,
    TimeSlotModel,
    ClassroomModel,
    TimetableHeaderModel,
    TimetableSlotModel,
    TeacherSubstitutionModel,
    TeacherPreferenceModel,
    SubjectConstraintModel,
)
from src.domain.timetable.infrastructure.repositories import (
    BellScheduleRepository,
    ClassroomRepository,
    TimetableRepository,
    TeacherSubstitutionRepository,
)
from src.domain.attendance.infrastructure.repositories import AcademicCalendarRepository
from src.shared.events.audit import AuditLog
from src.shared.events.outbox import OutboxMessage
from src.shared.domain.enums import (
    DayOfWeek,
    PeriodType,
    TimetableStatus,
    SubstitutionStatus,
    CalendarDayType,
    RoomType,
)

logger = logging.getLogger(__name__)

# ── In-memory lock/rate-limit fallbacks (Redis-first, in-memory fallback) ────
import threading
_in_memory_locks: Dict[str, float] = {}
_in_memory_locks_mutex = threading.Lock()


def _get_distributed_lock(lock_key: str, expire_seconds: int = 30):
    """Context manager: acquire Redis lock, fall back to in-memory threading lock."""
    from contextlib import contextmanager

    @contextmanager
    def _lock():
        redis_acquired = False
        in_memory_acquired = False

        try:
            from src.shared.caching.redis import redis_client
        except Exception:
            redis_client = None

        if redis_client:
            try:
                redis_acquired = bool(redis_client.set(lock_key, "1", nx=True, ex=expire_seconds))
            except Exception:
                redis_acquired = False  # Fall through to in-memory

        if not redis_acquired:
            # In-memory fallback (used when Redis is unavailable or fails)
            now = time_module.time()
            with _in_memory_locks_mutex:
                # Clean expired entries
                expired = [k for k, exp in _in_memory_locks.items() if exp < now]
                for k in expired:
                    del _in_memory_locks[k]
                if lock_key in _in_memory_locks:
                    in_memory_acquired = False
                else:
                    _in_memory_locks[lock_key] = now + expire_seconds
                    in_memory_acquired = True

        if not redis_acquired and not in_memory_acquired:
            raise RuntimeError(f"LOCK_CONTENTION: {lock_key}")
        try:
            yield
        finally:
            # Release from whichever store was used
            if redis_acquired:
                try:
                    redis_client.delete(lock_key)
                except Exception:
                    pass
            if in_memory_acquired:
                with _in_memory_locks_mutex:
                    _in_memory_locks.pop(lock_key, None)

    return _lock()



def _log_timetable_operation(
    operation: str,
    status: str,
    entity_type: str,
    entity_id: str,
    tenant_id: str,
    start_time: float,
    user_id: str = "system",
    correlation_id: Optional[str] = None,
):
    """Emit a structured log entry for every timetable write operation."""
    duration_ms = round((time_module.time() - start_time) * 1000, 2)
    log_entry = {
        "event": "timetable_operation",
        "tenant_id": tenant_id,
        "user_id": user_id,
        "correlation_id": correlation_id or str(uuid.uuid4()),
        "operation": operation,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "status": status,
        "duration_ms": duration_ms,
    }
    logger.info(json.dumps(log_entry))


# ── Outbox event factories ─────────────────────────────────────────────────────

def _build_outbox(event_type: str, topic: str, payload: dict) -> OutboxMessage:
    return OutboxMessage(
        id=str(uuid.uuid4()),
        topic=topic,
        event_type=event_type,
        payload=payload,
    )


class TimetableService:
    def __init__(self, db: Session):
        self.db = db
        self.bell_repo = BellScheduleRepository(db)
        self.room_repo = ClassroomRepository(db)
        self.tt_repo = TimetableRepository(db)
        self.sub_repo = TeacherSubstitutionRepository(db)
        self.calendar_repo = AcademicCalendarRepository(db)

    # ── 1. Bell Schedule Management ───────────────────────────────────────────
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
        return self.bell_repo.get_by_id(schedule.id, tenant_id)

    # ── 2. Classroom Management ───────────────────────────────────────────────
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

    # ── 3. Extended Validation Engine (10 rules) ──────────────────────────────
    def validate_timetable(self, header_id: str, tenant_id: str) -> Dict[str, Any]:
        """Validate a timetable against all 10 enterprise conflict rules.

        Returns a structured result with ERROR / WARNING / INFO severity levels.
        Only ERRORs block publication. WARNINGs are informational.
        """
        start = time_module.time()
        header = self.tt_repo.get_header_by_id(header_id, tenant_id)
        if not header:
            raise ValueError(f"Timetable header {header_id} not found")

        slots = self.tt_repo.get_slots_by_timetable(header_id, tenant_id)
        conflicts: List[Dict] = []

        # Pre-load time slot metadata for break/lunch checks
        ts_ids = list({s.time_slot_id for s in slots})
        ts_meta: Dict[str, TimeSlotModel] = {}
        if ts_ids:
            ts_rows = self.db.query(TimeSlotModel).filter(
                TimeSlotModel.id.in_(ts_ids)
            ).all()
            ts_meta = {t.id: t for t in ts_rows}

        # Pre-load subject constraints (weekly frequency)
        subj_class_pairs = {(s.subject_id, header.class_id) for s in slots}
        sc_map: Dict[tuple, SubjectConstraintModel] = {}
        for subj_id, class_id in subj_class_pairs:
            sc = self.db.query(SubjectConstraintModel).filter(
                SubjectConstraintModel.subject_id == subj_id,
                SubjectConstraintModel.class_id == class_id,
                SubjectConstraintModel.tenant_id == tenant_id,
            ).first()
            if sc:
                sc_map[(subj_id, class_id)] = sc

        # Pre-load teacher preferences (max daily periods)
        teacher_ids = list({s.teacher_id for s in slots})
        tp_map: Dict[str, TeacherPreferenceModel] = {}
        if teacher_ids:
            tp_rows = self.db.query(TeacherPreferenceModel).filter(
                TeacherPreferenceModel.teacher_id.in_(teacher_ids),
                TeacherPreferenceModel.tenant_id == tenant_id,
            ).all()
            tp_map = {t.teacher_id: t for t in tp_rows}

        # Pre-load room info for lab capacity checks
        room_ids = list({s.room_id for s in slots})
        room_map: Dict[str, ClassroomModel] = {}
        if room_ids:
            rm_rows = self.db.query(ClassroomModel).filter(
                ClassroomModel.id.in_(room_ids),
                ClassroomModel.tenant_id == tenant_id,
            ).all()
            room_map = {r.id: r for r in rm_rows}

        # Track internal duplicates
        seen_section: Dict[tuple, str] = {}    # (day, ts_id) → slot_id
        seen_teacher: Dict[tuple, str] = {}    # (teacher_id, day, ts_id) → slot_id
        seen_room: Dict[tuple, str] = {}       # (room_id, day, ts_id) → slot_id
        teacher_day_count: Dict[tuple, int] = defaultdict(int)  # (teacher_id, day)
        subject_weekly_count: Dict[str, int] = defaultdict(int)  # subject_id

        for slot in slots:
            day = slot.day_of_week
            ts_id = slot.time_slot_id
            ts = ts_meta.get(ts_id)

            # Rule 3: Student group (section) clashes — same section, day, period
            sec_key = (day, ts_id)
            if sec_key in seen_section:
                conflicts.append({
                    "type": "SECTION_CONFLICT",
                    "severity": "ERROR",
                    "slot_id": slot.id,
                    "entity_id": header.section_id,
                    "day": day.value if hasattr(day, "value") else str(day),
                    "period": ts_id,
                    "message": (
                        f"Section {header.section_id} is double-booked on"
                        f" {day} for period {ts_id}"
                    ),
                })
            else:
                seen_section[sec_key] = slot.id

            # Rule 1 (internal): Teacher clashes within this timetable
            t_key = (slot.teacher_id, day, ts_id)
            if t_key in seen_teacher:
                conflicts.append({
                    "type": "TEACHER_CLASH",
                    "severity": "ERROR",
                    "slot_id": slot.id,
                    "entity_id": slot.teacher_id,
                    "day": day.value if hasattr(day, "value") else str(day),
                    "period": ts_id,
                    "message": (
                        f"Teacher {slot.teacher_id} is assigned twice within"
                        f" this timetable on {day} period {ts_id}"
                    ),
                })
            else:
                seen_teacher[t_key] = slot.id

            # Rule 4: Classroom clashes (internal)
            r_key = (slot.room_id, day, ts_id)
            if r_key in seen_room:
                conflicts.append({
                    "type": "ROOM_CLASH",
                    "severity": "ERROR",
                    "slot_id": slot.id,
                    "entity_id": slot.room_id,
                    "day": day.value if hasattr(day, "value") else str(day),
                    "period": ts_id,
                    "message": (
                        f"Room {slot.room_id} is double-booked within this"
                        f" timetable on {day} period {ts_id}"
                    ),
                })
            else:
                seen_room[r_key] = slot.id

            # Rule 2: Cross-section teacher clashes (other published timetables)
            teacher_conflicts = self.tt_repo.check_teacher_conflict(
                slot.teacher_id, day, ts_id, tenant_id, exclude_header_id=header_id
            )
            if teacher_conflicts:
                other_tt_id = teacher_conflicts[0].timetable_id
                conflicts.append({
                    "type": "TEACHER_CLASH",
                    "severity": "ERROR",
                    "slot_id": slot.id,
                    "entity_id": slot.teacher_id,
                    "day": day.value if hasattr(day, "value") else str(day),
                    "period": ts_id,
                    "message": (
                        f"Teacher {slot.teacher_id} is already scheduled in"
                        f" timetable {other_tt_id} on {day} period {ts_id}"
                    ),
                })

            # Cross-section room clashes
            room_conflicts = self.tt_repo.check_room_conflict(
                slot.room_id, day, ts_id, tenant_id, exclude_header_id=header_id
            )
            if room_conflicts:
                conflicts.append({
                    "type": "ROOM_CLASH",
                    "severity": "ERROR",
                    "slot_id": slot.id,
                    "entity_id": slot.room_id,
                    "day": day.value if hasattr(day, "value") else str(day),
                    "period": ts_id,
                    "message": (
                        f"Room {slot.room_id} is already occupied in another"
                        f" timetable on {day} period {ts_id}"
                    ),
                })

            # Rule 8 & 9: Lunch break / Prayer break enforcement
            if ts and ts.period_type in (PeriodType.LUNCH, PeriodType.BREAK):
                break_type = "Lunch break" if ts.period_type == PeriodType.LUNCH else "Prayer/Assembly break"
                conflicts.append({
                    "type": "LUNCH_BREAK" if ts.period_type == PeriodType.LUNCH else "PRAYER_BREAK",
                    "severity": "ERROR",
                    "slot_id": slot.id,
                    "entity_id": ts_id,
                    "day": day.value if hasattr(day, "value") else str(day),
                    "period": ts_id,
                    "message": (
                        f"{break_type} period {ts_id} cannot have an academic slot"
                        f" (subject {slot.subject_id})"
                    ),
                })

            # Rule 5: Lab capacity — resolve from enrollment engine
            room = room_map.get(slot.room_id)
            if room and room.room_type == RoomType.LABORATORY:
                enrollment_count = self._get_section_enrollment_count(
                    header.section_id, tenant_id
                )
                if enrollment_count is None:
                    # Enrollment data unavailable — emit WARNING, do not block
                    conflicts.append({
                        "type": "LAB_CAPACITY_UNKNOWN",
                        "severity": "WARNING",
                        "slot_id": slot.id,
                        "entity_id": slot.room_id,
                        "day": day.value if hasattr(day, "value") else str(day),
                        "period": ts_id,
                        "message": (
                            "Section enrollment is unavailable. Lab capacity"
                            " validation deferred."
                        ),
                    })
                elif enrollment_count > room.capacity:
                    conflicts.append({
                        "type": "LAB_CAPACITY",
                        "severity": "ERROR",
                        "slot_id": slot.id,
                        "entity_id": slot.room_id,
                        "day": day.value if hasattr(day, "value") else str(day),
                        "period": ts_id,
                        "message": (
                            f"Lab {room.name} (capacity {room.capacity}) cannot"
                            f" accommodate {enrollment_count} enrolled students"
                            f" in section {header.section_id}"
                        ),
                    })

            # Count teacher daily slots (for Rule 7)
            teacher_day_count[(slot.teacher_id, day)] += 1

            # Count subject weekly slots (for Rule 6)
            subject_weekly_count[slot.subject_id] += 1

        # Rule 7: Teacher workload limits
        for (teacher_id, day), count in teacher_day_count.items():
            pref = tp_map.get(teacher_id)
            max_daily = pref.max_daily_periods if pref else 6  # default
            if count > max_daily:
                conflicts.append({
                    "type": "WORKLOAD_LIMIT",
                    "severity": "ERROR",
                    "slot_id": None,
                    "entity_id": teacher_id,
                    "day": day.value if hasattr(day, "value") else str(day),
                    "period": None,
                    "message": (
                        f"Teacher {teacher_id} has {count} periods on {day},"
                        f" exceeding max_daily_periods={max_daily}"
                    ),
                })
            elif pref and count >= round(max_daily * 0.9):
                # Warning at 90% threshold
                conflicts.append({
                    "type": "WORKLOAD_LIMIT",
                    "severity": "WARNING",
                    "slot_id": None,
                    "entity_id": teacher_id,
                    "day": day.value if hasattr(day, "value") else str(day),
                    "period": None,
                    "message": (
                        f"Teacher {teacher_id} has {count}/{max_daily}"
                        f" periods on {day} (approaching daily limit)"
                    ),
                })

        # Rule 6: Weekly curriculum hours
        for subject_id, count in subject_weekly_count.items():
            sc = sc_map.get((subject_id, header.class_id))
            if sc and count > sc.weekly_frequency:
                conflicts.append({
                    "type": "WEEKLY_HOURS",
                    "severity": "ERROR",
                    "slot_id": None,
                    "entity_id": subject_id,
                    "day": None,
                    "period": None,
                    "message": (
                        f"Subject {subject_id} has {count} weekly periods but"
                        f" constraint allows only {sc.weekly_frequency}"
                    ),
                })

        # Rule 10: Holiday / Emergency closure conflicts
        holiday_conflicts = self._check_holiday_conflicts(header, tenant_id)
        conflicts.extend(holiday_conflicts)

        errors = [c for c in conflicts if c.get("severity") == "ERROR"]
        warnings = [c for c in conflicts if c.get("severity") in ("WARNING", "INFO")]

        is_valid = len(errors) == 0

        _log_timetable_operation(
            operation="VALIDATE",
            status="VALID" if is_valid else "INVALID",
            entity_type="TimetableHeaderModel",
            entity_id=header_id,
            tenant_id=tenant_id,
            start_time=start,
        )

        return {
            "header_id": header_id,
            "is_valid": is_valid,
            "has_warnings": len(warnings) > 0,
            "conflicts_count": len(errors),
            "warnings_count": len(warnings),
            "conflicts": conflicts,
        }

    def _get_section_enrollment_count(self, section_id: str, tenant_id: str) -> Optional[int]:
        """Count active students enrolled in a section from AcademicEnrollmentDB.
        Returns None if enrollment data is unavailable (e.g. count is 0 or query fails).
        """
        try:
            from src.domain.academics.infrastructure.models import AcademicEnrollmentDB
            count = (
                self.db.query(func.count(AcademicEnrollmentDB.id))
                .filter(
                    AcademicEnrollmentDB.section_id == section_id,
                    AcademicEnrollmentDB.tenant_id == tenant_id,
                    AcademicEnrollmentDB.status == "ACTIVE",
                )
                .scalar()
            )
            return count if (count is not None and count > 0) else None
        except Exception as e:
            logger.warning(f"Could not resolve enrollment for section {section_id}: {e}")
            return None

    def _check_holiday_conflicts(
        self, header: TimetableHeaderModel, tenant_id: str
    ) -> List[Dict]:
        """Rule 10: Check if timetable effective period overlaps with holidays/emergency closures."""
        conflicts = []
        try:
            # Query calendar days that fall within the timetable's effective range
            from src.domain.attendance.infrastructure.models import AcademicCalendarModel
            blocked_types = [CalendarDayType.HOLIDAY, CalendarDayType.EMERGENCY_CLOSURE]
            blocked_days = (
                self.db.query(AcademicCalendarModel)
                .filter(
                    AcademicCalendarModel.tenant_id == tenant_id,
                    AcademicCalendarModel.day_type.in_(blocked_types),
                    AcademicCalendarModel.date >= header.effective_from,
                )
                .all()
            )
            if header.effective_to:
                blocked_days = [
                    d for d in blocked_days if d.date <= header.effective_to
                ]
            for bd in blocked_days:
                conflicts.append({
                    "type": "HOLIDAY_CONFLICT",
                    "severity": "WARNING",
                    "slot_id": None,
                    "entity_id": str(bd.date),
                    "day": bd.date.strftime("%A").upper(),
                    "period": None,
                    "message": (
                        f"Timetable effective period includes"
                        f" {bd.day_type.value}: {bd.name} on {bd.date}"
                    ),
                })
        except Exception as e:
            logger.warning(f"Holiday conflict check skipped: {e}")
        return conflicts

    # ── 4. Create Draft Timetable ─────────────────────────────────────────────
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
        self._audit(
            tenant_id,
            "TimetableHeaderModel",
            header.id,
            "CREATE",
            f"Created draft timetable v{new_version}",
        )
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
            raise ValueError(
                "Cannot modify slots of a PUBLISHED immutable timetable version"
            )
        if header.status == TimetableStatus.ARCHIVED:
            raise ValueError(
                "Cannot modify slots of an ARCHIVED read-only timetable"
            )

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
        try:
            from src.shared.caching.redis import evict_cache_by_pattern
            evict_cache_by_pattern(f"timetable:daily:{tenant_id}:*")
        except Exception:
            pass
        return slot

    # ── 5. Approve & Publish — State Machine with Distributed Lock ────────────
    def approve_and_publish_timetable(
        self,
        timetable_id: str,
        tenant_id: str,
        approved_by: str,
        correlation_id: Optional[str] = None,
    ) -> TimetableHeaderModel:
        """State Machine: DRAFT → PUBLISHED (atomically archives previous PUBLISHED).

        Enforces:
        - Distributed lock per (tenant, section) to prevent concurrent publishes
        - Full 10-rule validation before publish
        - Only one PUBLISHED timetable per (section_id, term_id)
        - Emits TimetablePublished + TimetableArchived outbox events
        """
        start = time_module.time()
        corr_id = correlation_id or str(uuid.uuid4())

        header = self.tt_repo.get_header_by_id(timetable_id, tenant_id)
        if not header:
            raise ValueError(f"Timetable header {timetable_id} not found")

        if header.status == TimetableStatus.ARCHIVED:
            raise ValueError("Cannot publish an ARCHIVED timetable")
        if header.status == TimetableStatus.PUBLISHED:
            raise ValueError("Timetable is already PUBLISHED")

        lock_key = f"timetable:publish:{tenant_id}:{header.section_id}"

        try:
            with _get_distributed_lock(lock_key, expire_seconds=30):
                # Run full validation
                val_result = self.validate_timetable(timetable_id, tenant_id)
                if not val_result["is_valid"]:
                    raise ValueError(
                        f"Cannot publish timetable: {val_result['conflicts_count']}"
                        f" conflict(s) detected"
                    )

                # Archive existing active PUBLISHED header for this section
                existing_active = self.tt_repo.get_active_published_header(
                    header.section_id, tenant_id, header.effective_from
                )
                archived_id = None
                if existing_active and existing_active.id != header.id:
                    existing_active.status = TimetableStatus.ARCHIVED
                    self.db.add(existing_active)
                    archived_id = existing_active.id

                    # Emit TimetableArchived event
                    archived_evt = _build_outbox(
                        event_type="TimetableArchived",
                        topic="timetable.lifecycle",
                        payload={
                            "timetable_id": existing_active.id,
                            "section_id": header.section_id,
                            "tenant_id": tenant_id,
                            "archived_by": approved_by,
                            "archived_at": datetime.utcnow().isoformat(),
                            "correlation_id": corr_id,
                        },
                    )
                    self.db.add(archived_evt)

                # Publish current header
                header.status = TimetableStatus.PUBLISHED
                header.approved_by = approved_by
                header.approved_at = datetime.utcnow()
                header.published_at = datetime.utcnow()
                self.db.add(header)

                # Emit TimetablePublished event
                published_evt = _build_outbox(
                    event_type="TimetablePublished",
                    topic="timetable.lifecycle",
                    payload={
                        "timetable_id": header.id,
                        "section_id": header.section_id,
                        "class_id": header.class_id,
                        "campus_id": header.campus_id,
                        "academic_year_id": header.academic_year_id,
                        "term_id": header.term_id,
                        "version": header.version,
                        "tenant_id": tenant_id,
                        "approved_by": approved_by,
                        "published_at": datetime.utcnow().isoformat(),
                        "correlation_id": corr_id,
                        "supersedes_timetable_id": archived_id,
                    },
                )
                self.db.add(published_evt)

                self.db.commit()

        except RuntimeError as e:
            if "LOCK_CONTENTION" in str(e):
                raise ValueError(
                    "Another publish operation is already in progress for this section."
                    " Please try again in a moment."
                )
            raise

        self._audit(
            tenant_id,
            "TimetableHeaderModel",
            header.id,
            "PUBLISH",
            f"Published timetable v{header.version} by {approved_by}",
        )

        _log_timetable_operation(
            operation="PUBLISH",
            status="SUCCESS",
            entity_type="TimetableHeaderModel",
            entity_id=timetable_id,
            tenant_id=tenant_id,
            start_time=start,
            user_id=approved_by,
            correlation_id=corr_id,
        )

        try:
            from src.shared.caching.redis import evict_cache_by_pattern
            evict_cache_by_pattern(f"timetable:daily:{tenant_id}:*")
        except Exception:
            pass

        return self.tt_repo.get_header_by_id(header.id, tenant_id)

    # ── 6. Daily Schedule Lookup ──────────────────────────────────────────────
    def get_daily_schedule(
        self, section_id: str, target_date: date, tenant_id: str
    ) -> Dict[str, Any]:
        try:
            from src.shared.caching.redis import redis_client, single_flight
        except Exception:
            redis_client = None
            single_flight = None

        cache_key = f"timetable:daily:{tenant_id}:{section_id}:{target_date.isoformat()}"

        if redis_client:
            try:
                cached = redis_client.get(cache_key)
                if cached:
                    return json.loads(cached)
            except Exception as e:
                logger.error(f"Redis get timetable error: {e}")

        def _fetch_timetable():
            cal_day = self.calendar_repo.get_by_date(target_date)
            if cal_day and cal_day.day_type in [
                CalendarDayType.HOLIDAY,
                CalendarDayType.EMERGENCY_CLOSURE,
                CalendarDayType.WEEKEND,
            ]:
                return {
                    "date": str(target_date),
                    "is_working_day": False,
                    "day_type": cal_day.day_type.value,
                    "reason": cal_day.name,
                    "slots": [],
                }

            header = self.tt_repo.get_active_published_header(
                section_id, tenant_id, target_date
            )
            if not header:
                return {
                    "date": str(target_date),
                    "is_working_day": True,
                    "has_timetable": False,
                    "slots": [],
                }

            weekday_map = {
                0: DayOfWeek.MONDAY, 1: DayOfWeek.TUESDAY, 2: DayOfWeek.WEDNESDAY,
                3: DayOfWeek.THURSDAY, 4: DayOfWeek.FRIDAY,
                5: DayOfWeek.SATURDAY, 6: DayOfWeek.SUNDAY,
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

            substitutions = self.sub_repo.get_substitutions_by_date(
                target_date, tenant_id
            )
            sub_map = {s.timetable_slot_id: s for s in substitutions}

            result_slots = []
            for s in slots:
                sub = sub_map.get(s.id)
                effective_teacher = sub.substitute_teacher_id if sub else s.teacher_id
                result_slots.append({
                    "slot_id": s.id,
                    "time_slot_id": s.time_slot_id,
                    "subject_id": s.subject_id,
                    "original_teacher_id": s.teacher_id,
                    "effective_teacher_id": effective_teacher,
                    "is_substituted": sub is not None,
                    "substitute_reason": sub.reason if sub else None,
                    "room_id": s.room_id,
                })

            return {
                "date": str(target_date),
                "day_of_week": dow.value,
                "timetable_id": header.id,
                "version": header.version,
                "is_working_day": True,
                "has_timetable": True,
                "slots": result_slots,
            }

        if single_flight:
            res = single_flight.execute(cache_key, _fetch_timetable)
        else:
            res = _fetch_timetable()

        if redis_client and res:
            try:
                redis_client.setex(cache_key, 3600, json.dumps(res))
            except Exception as e:
                logger.error(f"Redis set timetable error: {e}")

        return res

    # ── 7. Substitute Teacher Workflow ────────────────────────────────────────
    def assign_substitute_teacher(
        self,
        tenant_id: str,
        timetable_slot_id: str,
        target_date: date,
        substitute_teacher_id: str,
        reason: str,
        approved_by: str,
        correlation_id: Optional[str] = None,
    ) -> TeacherSubstitutionModel:
        start = time_module.time()
        corr_id = correlation_id or str(uuid.uuid4())

        slot = (
            self.db.query(TimetableSlotModel)
            .filter(
                TimetableSlotModel.id == timetable_slot_id,
                TimetableSlotModel.tenant_id == tenant_id,
            )
            .first()
        )
        if not slot:
            raise ValueError(f"Timetable slot {timetable_slot_id} not found")

        # Prevent substitute conflicts
        if self.sub_repo.is_substitute_busy(
            substitute_teacher_id, target_date, slot.day_of_week,
            slot.time_slot_id, tenant_id
        ):
            raise ValueError(
                f"Substitute teacher {substitute_teacher_id} is already"
                f" occupied during period {slot.time_slot_id} on {target_date}"
            )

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
        self.db.add(sub)

        # Emit TeacherSubstituted outbox event
        evt = _build_outbox(
            event_type="TeacherSubstituted",
            topic="timetable.substitutions",
            payload={
                "substitution_id": sub.id,
                "timetable_slot_id": timetable_slot_id,
                "date": str(target_date),
                "original_teacher_id": slot.teacher_id,
                "substitute_teacher_id": substitute_teacher_id,
                "reason": reason,
                "approved_by": approved_by,
                "tenant_id": tenant_id,
                "correlation_id": corr_id,
            },
        )
        self.db.add(evt)
        self.db.commit()
        self.db.refresh(sub)

        self._audit(
            tenant_id,
            "TeacherSubstitutionModel",
            sub.id,
            "ASSIGN_SUBSTITUTE",
            f"Assigned substitute {substitute_teacher_id} for {slot.teacher_id} on {target_date}",
        )

        _log_timetable_operation(
            operation="ASSIGN_SUBSTITUTE",
            status="SUCCESS",
            entity_type="TeacherSubstitutionModel",
            entity_id=sub.id,
            tenant_id=tenant_id,
            start_time=start,
            user_id=approved_by,
            correlation_id=corr_id,
        )

        try:
            from src.shared.caching.redis import evict_cache_by_pattern
            evict_cache_by_pattern(f"timetable:daily:{tenant_id}:*")
        except Exception:
            pass
        return sub

    def remove_substitute_teacher(
        self,
        substitution_id: str,
        tenant_id: str,
        removed_by: str = "system",
        correlation_id: Optional[str] = None,
    ) -> TeacherSubstitutionModel:
        """Cancel a substitution and emit TeacherSubstitutionRemoved event."""
        start = time_module.time()
        corr_id = correlation_id or str(uuid.uuid4())

        sub = (
            self.db.query(TeacherSubstitutionModel)
            .filter(
                TeacherSubstitutionModel.id == substitution_id,
                TeacherSubstitutionModel.tenant_id == tenant_id,
            )
            .first()
        )
        if not sub:
            raise ValueError(f"Substitution {substitution_id} not found")
        if sub.status == SubstitutionStatus.CANCELLED:
            raise ValueError(f"Substitution {substitution_id} is already cancelled")

        sub.status = SubstitutionStatus.CANCELLED
        self.db.add(sub)

        # Emit TeacherSubstitutionRemoved event
        evt = _build_outbox(
            event_type="TeacherSubstitutionRemoved",
            topic="timetable.substitutions",
            payload={
                "substitution_id": substitution_id,
                "timetable_slot_id": sub.timetable_slot_id,
                "date": str(sub.date),
                "original_teacher_id": sub.original_teacher_id,
                "substitute_teacher_id": sub.substitute_teacher_id,
                "removed_by": removed_by,
                "tenant_id": tenant_id,
                "correlation_id": corr_id,
            },
        )
        self.db.add(evt)
        self.db.commit()
        self.db.refresh(sub)

        _log_timetable_operation(
            operation="REMOVE_SUBSTITUTE",
            status="SUCCESS",
            entity_type="TeacherSubstitutionModel",
            entity_id=substitution_id,
            tenant_id=tenant_id,
            start_time=start,
            user_id=removed_by,
            correlation_id=corr_id,
        )
        try:
            from src.shared.caching.redis import evict_cache_by_pattern
            evict_cache_by_pattern(f"timetable:daily:{tenant_id}:*")
        except Exception:
            pass
        return sub

    def get_effective_teacher(
        self, slot_id: str, target_date: date, tenant_id: str
    ) -> Dict[str, Any]:
        """Return the effective teacher for a slot on a given date.
        Returns substitute if one is ASSIGNED, otherwise original teacher.
        """
        slot = (
            self.db.query(TimetableSlotModel)
            .filter(
                TimetableSlotModel.id == slot_id,
                TimetableSlotModel.tenant_id == tenant_id,
            )
            .first()
        )
        if not slot:
            raise ValueError(f"Timetable slot {slot_id} not found")

        active_sub = (
            self.db.query(TeacherSubstitutionModel)
            .filter(
                TeacherSubstitutionModel.timetable_slot_id == slot_id,
                TeacherSubstitutionModel.date == target_date,
                TeacherSubstitutionModel.tenant_id == tenant_id,
                TeacherSubstitutionModel.status == SubstitutionStatus.ASSIGNED,
            )
            .first()
        )

        return {
            "slot_id": slot_id,
            "target_date": str(target_date),
            "original_teacher_id": slot.teacher_id,
            "effective_teacher_id": (
                active_sub.substitute_teacher_id if active_sub else slot.teacher_id
            ),
            "is_substituted": active_sub is not None,
            "substitution_id": active_sub.id if active_sub else None,
            "reason": active_sub.reason if active_sub else None,
        }

    # ── 8. Room Availability Engine ───────────────────────────────────────────
    def get_room_availability(
        self, room_id: str, week_start: date, tenant_id: str
    ) -> Dict[str, Any]:
        """Calculate occupied/available/blocked/holiday slots for a room over a week."""
        room = self.room_repo.get_by_id(room_id, tenant_id)
        if not room:
            raise ValueError(f"Room {room_id} not found")

        week_end = week_start + timedelta(days=6)

        # Get all active time slots across all bell schedules for this tenant
        all_time_slots = (
            self.db.query(TimeSlotModel)
            .filter(TimeSlotModel.tenant_id == tenant_id)
            .all()
        )

        # Get all PUBLISHED timetable slots for this room
        published_room_slots = (
            self.db.query(TimetableSlotModel)
            .join(TimetableHeaderModel,
                  TimetableSlotModel.timetable_id == TimetableHeaderModel.id)
            .filter(
                TimetableSlotModel.room_id == room_id,
                TimetableSlotModel.tenant_id == tenant_id,
                TimetableHeaderModel.status == TimetableStatus.PUBLISHED,
                TimetableHeaderModel.effective_from <= week_end,
                TimetableHeaderModel.deleted_at.is_(None),
            )
            .all()
        )

        # Build lookup: (day_of_week, time_slot_id) → TimetableSlotModel
        occupied_map: Dict[tuple, TimetableSlotModel] = {}
        for rs in published_room_slots:
            occupied_map[(rs.day_of_week, rs.time_slot_id)] = rs

        # Check calendar for holiday days
        holiday_dates: Dict[date, str] = {}
        try:
            from src.domain.attendance.infrastructure.models import AcademicCalendarModel
            cal_entries = (
                self.db.query(AcademicCalendarModel)
                .filter(
                    AcademicCalendarModel.tenant_id == tenant_id,
                    AcademicCalendarModel.date >= week_start,
                    AcademicCalendarModel.date <= week_end,
                    AcademicCalendarModel.day_type.in_([
                        CalendarDayType.HOLIDAY,
                        CalendarDayType.EMERGENCY_CLOSURE,
                    ]),
                )
                .all()
            )
            for ce in cal_entries:
                holiday_dates[ce.date] = ce.day_type.value
        except Exception as e:
            logger.warning(f"Calendar check skipped for room availability: {e}")

        weekday_to_dow = {
            0: DayOfWeek.MONDAY, 1: DayOfWeek.TUESDAY, 2: DayOfWeek.WEDNESDAY,
            3: DayOfWeek.THURSDAY, 4: DayOfWeek.FRIDAY,
            5: DayOfWeek.SATURDAY, 6: DayOfWeek.SUNDAY,
        }

        result_slots = []
        for ts in all_time_slots:
            # Check each day of the week
            for day_offset in range(7):
                current_date = week_start + timedelta(days=day_offset)
                dow = weekday_to_dow[current_date.weekday()]

                # Determine slot status
                if current_date in holiday_dates:
                    slot_status = "HOLIDAY"
                    tts_id = None
                    section_id = None
                    subj_id = None
                    teacher_id = None
                elif (dow, ts.id) in occupied_map:
                    occ = occupied_map[(dow, ts.id)]
                    slot_status = "OCCUPIED"
                    tts_id = occ.id
                    # Get section_id from timetable header
                    tt_header = self.tt_repo.get_header_by_id(
                        occ.timetable_id, tenant_id
                    )
                    section_id = tt_header.section_id if tt_header else None
                    subj_id = occ.subject_id
                    teacher_id = occ.teacher_id
                else:
                    slot_status = "AVAILABLE"
                    tts_id = None
                    section_id = None
                    subj_id = None
                    teacher_id = None

                result_slots.append({
                    "day": dow.value,
                    "period_id": ts.id,
                    "period_name": ts.name,
                    "start_time": str(ts.start_time) if ts.start_time else None,
                    "end_time": str(ts.end_time) if ts.end_time else None,
                    "status": slot_status,
                    "timetable_slot_id": tts_id,
                    "section_id": section_id,
                    "subject_id": subj_id,
                    "teacher_id": teacher_id,
                })

        occupied_count = sum(1 for s in result_slots if s["status"] == "OCCUPIED")
        available_count = sum(1 for s in result_slots if s["status"] == "AVAILABLE")
        blocked_count = sum(1 for s in result_slots if s["status"] in ("HOLIDAY", "BLOCKED"))

        return {
            "room_id": room_id,
            "room_name": room.name,
            "capacity": room.capacity,
            "week_start": str(week_start),
            "week_end": str(week_end),
            "total_slots": len(result_slots),
            "occupied_slots": occupied_count,
            "available_slots": available_count,
            "blocked_slots": blocked_count,
            "slots": result_slots,
        }

    # ── 9. Teacher Clash Detection with Severity Classification ──────────────
    def get_teacher_clashes(
        self, teacher_id: str, tenant_id: str
    ) -> Dict[str, Any]:
        """Detect all clash types for a teacher with ERROR/WARNING/INFO severity.

        ERROR   — overlapping periods, duplicate allocations, substitute conflicts
        WARNING — workload approaching daily limit (≥90%)
        INFO    — substitute assignments (informational awareness)
        """
        clashes = []

        # All published slots for this teacher
        teacher_slots = (
            self.db.query(TimetableSlotModel)
            .join(TimetableHeaderModel,
                  TimetableSlotModel.timetable_id == TimetableHeaderModel.id)
            .filter(
                TimetableSlotModel.teacher_id == teacher_id,
                TimetableSlotModel.tenant_id == tenant_id,
                TimetableHeaderModel.status == TimetableStatus.PUBLISHED,
                TimetableHeaderModel.deleted_at.is_(None),
            )
            .all()
        )

        # Check overlapping periods: same day+period in multiple timetables
        slot_key_map: Dict[tuple, list] = defaultdict(list)
        for s in teacher_slots:
            slot_key_map[(s.day_of_week, s.time_slot_id)].append(s)

        for (day, ts_id), slot_list in slot_key_map.items():
            if len(slot_list) > 1:
                for i, s in enumerate(slot_list):
                    for j, other in enumerate(slot_list):
                        if i < j:
                            clashes.append({
                                "type": "OVERLAPPING_PERIODS",
                                "severity": "ERROR",
                                "slot_id": s.id,
                                "conflicting_slot_id": other.id,
                                "day": day.value if hasattr(day, "value") else str(day),
                                "period_id": ts_id,
                                "message": (
                                    f"Teacher {teacher_id} is assigned to overlapping"
                                    f" slots in timetable {s.timetable_id} and"
                                    f" {other.timetable_id} on {day} period {ts_id}"
                                ),
                            })

        # Duplicate allocations within same timetable same section
        seen_within: Dict[tuple, str] = {}
        for s in teacher_slots:
            key = (s.timetable_id, s.day_of_week, s.time_slot_id)
            if key in seen_within:
                clashes.append({
                    "type": "DUPLICATE_ALLOCATION",
                    "severity": "ERROR",
                    "slot_id": s.id,
                    "conflicting_slot_id": seen_within[key],
                    "day": s.day_of_week.value if hasattr(s.day_of_week, "value") else str(s.day_of_week),
                    "period_id": s.time_slot_id,
                    "message": (
                        f"Teacher {teacher_id} has duplicate allocation in"
                        f" timetable {s.timetable_id} on"
                        f" {s.day_of_week} period {s.time_slot_id}"
                    ),
                })
            else:
                seen_within[key] = s.id

        # Workload: count per day, compare to preference
        pref = (
            self.db.query(TeacherPreferenceModel)
            .filter(
                TeacherPreferenceModel.teacher_id == teacher_id,
                TeacherPreferenceModel.tenant_id == tenant_id,
            )
            .first()
        )
        max_daily = pref.max_daily_periods if pref else 6
        day_counts: Dict[str, int] = defaultdict(int)
        for s in teacher_slots:
            day_key = s.day_of_week.value if hasattr(s.day_of_week, "value") else str(s.day_of_week)
            day_counts[day_key] += 1

        for day_name, count in day_counts.items():
            if count > max_daily:
                clashes.append({
                    "type": "OVERLOAD",
                    "severity": "ERROR",
                    "slot_id": None,
                    "conflicting_slot_id": None,
                    "day": day_name,
                    "period_id": None,
                    "message": (
                        f"Teacher {teacher_id} has {count} periods on {day_name},"
                        f" exceeding max_daily_periods={max_daily}"
                    ),
                })
            elif count >= round(max_daily * 0.9):
                clashes.append({
                    "type": "OVERLOAD_WARNING",
                    "severity": "WARNING",
                    "slot_id": None,
                    "conflicting_slot_id": None,
                    "day": day_name,
                    "period_id": None,
                    "message": (
                        f"Teacher {teacher_id} has {count}/{max_daily} periods"
                        f" on {day_name} — approaching daily limit"
                    ),
                })

        # Substitute conflicts: teacher is also assigned as substitute on same period
        sub_entries = (
            self.db.query(TeacherSubstitutionModel)
            .join(TimetableSlotModel,
                  TeacherSubstitutionModel.timetable_slot_id == TimetableSlotModel.id)
            .filter(
                TeacherSubstitutionModel.substitute_teacher_id == teacher_id,
                TeacherSubstitutionModel.tenant_id == tenant_id,
                TeacherSubstitutionModel.status != SubstitutionStatus.CANCELLED,
            )
            .all()
        )

        for sub in sub_entries:
            sub_slot = (
                self.db.query(TimetableSlotModel)
                .filter(TimetableSlotModel.id == sub.timetable_slot_id)
                .first()
            )
            if not sub_slot:
                continue

            # Check if teacher also has a regular slot on that period + date weekday
            day_for_sub = sub_slot.day_of_week
            clash_key = (day_for_sub, sub_slot.time_slot_id)
            if clash_key in slot_key_map and slot_key_map[clash_key]:
                clashes.append({
                    "type": "SUBSTITUTE_CONFLICT",
                    "severity": "ERROR",
                    "slot_id": slot_key_map[clash_key][0].id,
                    "conflicting_slot_id": sub.id,
                    "day": day_for_sub.value if hasattr(day_for_sub, "value") else str(day_for_sub),
                    "period_id": sub_slot.time_slot_id,
                    "message": (
                        f"Teacher {teacher_id} is assigned as substitute"
                        f" on {sub.date} but also has a regular slot at the"
                        f" same period ({sub_slot.time_slot_id})"
                    ),
                })
            else:
                # INFO: informational substitute awareness
                clashes.append({
                    "type": "SUBSTITUTE_INFO",
                    "severity": "INFO",
                    "slot_id": None,
                    "conflicting_slot_id": sub.id,
                    "day": day_for_sub.value if hasattr(day_for_sub, "value") else str(day_for_sub),
                    "period_id": sub_slot.time_slot_id,
                    "message": (
                        f"Teacher {teacher_id} is scheduled as substitute"
                        f" on {sub.date} period {sub_slot.time_slot_id}"
                    ),
                })

        errors = [c for c in clashes if c["severity"] == "ERROR"]
        warnings = [c for c in clashes if c["severity"] == "WARNING"]
        infos = [c for c in clashes if c["severity"] == "INFO"]

        return {
            "teacher_id": teacher_id,
            "tenant_id": tenant_id,
            "error_count": len(errors),
            "warning_count": len(warnings),
            "info_count": len(infos),
            "clash_count": len(clashes),
            "clashes": clashes,
        }

    # ── 10. Free Teachers & Free Rooms ────────────────────────────────────────
    def get_free_teachers(
        self,
        day_of_week: DayOfWeek,
        time_slot_id: str,
        tenant_id: str,
        all_teacher_ids: List[str],
    ) -> List[str]:
        busy_slots = (
            self.db.query(TimetableSlotModel.teacher_id)
            .join(TimetableHeaderModel,
                  TimetableSlotModel.timetable_id == TimetableHeaderModel.id)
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
        self,
        day_of_week: DayOfWeek,
        time_slot_id: str,
        tenant_id: str,
        campus_id: str,
    ) -> List[ClassroomModel]:
        all_rooms = self.room_repo.list_by_campus(campus_id, tenant_id)
        busy_room_ids = {
            b[0]
            for b in self.db.query(TimetableSlotModel.room_id)
            .join(TimetableHeaderModel,
                  TimetableSlotModel.timetable_id == TimetableHeaderModel.id)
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

    # ── Audit Helper ──────────────────────────────────────────────────────────
    def _audit(
        self,
        tenant_id: str,
        entity_name: str,
        entity_id: str,
        action: str,
        details: str,
    ):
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
