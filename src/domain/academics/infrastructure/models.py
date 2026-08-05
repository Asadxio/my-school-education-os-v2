import sqlalchemy as sa
from sqlalchemy import Column, String, Integer, JSON, DateTime, ForeignKey, Boolean, UniqueConstraint
from src.shared.events.outbox import BaseEntity, Base
import uuid

# ── DEPRECATED SCHEMAS (College-style Course Catalog - Read-Only) ──

class CourseDB(BaseEntity):
    """
    @deprecated: CourseDB is deprecated. Use SubjectDB for K-12 schemas.
    """
    __tablename__ = "academics_courses"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    code = Column(String, index=True)
    title = Column(String)
    description = Column(String)
    credits = Column(Integer)
    prerequisites = Column(JSON) # List of course codes

    __table_args__ = (
        UniqueConstraint('tenant_id', 'code', name='uq_academics_courses_tenant_code'),
    )


class AcademicTermDB(BaseEntity):
    """
    @deprecated: AcademicTermDB is deprecated. Use AcademicSessionDB for K-12 terms.
    """
    __tablename__ = "academics_terms"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    start_date = Column(DateTime)
    end_date = Column(DateTime)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'name', name='uq_academics_terms_tenant_name'),
    )


class CourseOfferingDB(BaseEntity):
    """
    @deprecated: CourseOfferingDB is deprecated. Use ClassroomDB and SubjectTeacherAssignmentDB instead.
    """
    __tablename__ = "academics_course_offerings"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    course_id = Column(String, index=True)
    term_id = Column(String, index=True)
    capacity = Column(Integer)
    enrolled_count = Column(Integer, default=0)
    time_slots = Column(JSON) # List of string time slots


class RegistrationRequestDB(BaseEntity):
    """
    @deprecated: RegistrationRequestDB is deprecated. Use AcademicEnrollmentDB instead.
    """
    __tablename__ = "academics_registration_requests"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    student_id = Column(String, index=True)
    offering_id = Column(String, index=True)
    status = Column(String)
    rejection_reason = Column(String, nullable=True)


class StudentPassedCourseProjectionDB(BaseEntity):
    """
    @deprecated: StudentPassedCourseProjectionDB is deprecated. Use AcademicYearHistoryDB.
    """
    __tablename__ = "academics_student_passed_courses"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    student_id = Column(String, index=True)
    course_id = Column(String, index=True)
    grade_value = Column(String)
    processed_at = Column(DateTime)


# ── ACADEMIC CORE SCHEMAS (K-12 Platform - Active) ──

class AcademicYearDB(BaseEntity):
    __tablename__ = 'academics_years'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    is_active = Column(Integer, default=0)
    status = Column(String, default="DRAFT", nullable=False) # DRAFT, PLANNING, ACTIVE, LOCKED, ARCHIVED, CLOSED

    __table_args__ = (
        UniqueConstraint('tenant_id', 'name', name='uq_academics_years_tenant_name'),
    )


class AcademicSessionDB(BaseEntity):
    __tablename__ = 'academics_sessions'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    academic_year_id = Column(String, ForeignKey("academics_years.id"), nullable=False, index=True)
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'academic_year_id', 'name', name='uq_academics_sessions_tenant_year_name'),
    )


class CampusDB(BaseEntity):
    __tablename__ = 'academics_campuses'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    address = Column(String)
    contact_info = Column(String)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'name', name='uq_academics_campuses_tenant_name'),
    )


class AcademicClassDB(BaseEntity):
    __tablename__ = 'academics_classes'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    campus_id = Column(String, ForeignKey("academics_campuses.id"), nullable=False, index=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'name', name='uq_academics_classes_tenant_name'),
    )


class AcademicSectionDB(BaseEntity):
    __tablename__ = 'academics_sections'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    academic_class_id = Column(String, ForeignKey("academics_classes.id"), nullable=False, index=True)
    capacity = Column(Integer)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'academic_class_id', 'name', name='uq_academics_sections_tenant_class_name'),
    )


class StreamDB(BaseEntity):
    __tablename__ = 'academics_streams'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    code = Column(String, nullable=False)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'name', name='uq_academics_streams_tenant_name'),
        UniqueConstraint('tenant_id', 'code', name='uq_academics_streams_tenant_code'),
    )


class HouseDB(BaseEntity):
    __tablename__ = 'academics_houses'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    color = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'name', name='uq_academics_houses_tenant_name'),
    )


class SubjectDB(BaseEntity):
    __tablename__ = 'academics_subjects'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    code = Column(String, nullable=False)
    description = Column(String)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'code', name='uq_academics_subjects_tenant_code'),
        UniqueConstraint('tenant_id', 'name', name='uq_academics_subjects_tenant_name'),
    )


class SubjectGroupDB(BaseEntity):
    __tablename__ = 'academics_subject_groups'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'name', name='uq_academics_subject_groups_tenant_name'),
    )


class ElectiveGroupDB(BaseEntity):
    __tablename__ = 'academics_elective_groups'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    min_selections = Column(Integer, default=1, nullable=False)
    max_selections = Column(Integer, default=1, nullable=False)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'name', name='uq_academics_elective_groups_tenant_name'),
    )


class SectionSubjectDB(BaseEntity):
    __tablename__ = 'academics_section_subjects'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    section_id = Column(String, ForeignKey("academics_sections.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String, ForeignKey("academics_subjects.id", ondelete="RESTRICT"), nullable=False, index=True)
    is_elective = Column(Boolean, default=False, nullable=False)
    elective_group_id = Column(String, ForeignKey("academics_elective_groups.id", ondelete="SET NULL"), nullable=True, index=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'section_id', 'subject_id', name='uq_academics_sec_sub_tenant_sec_sub'),
    )


class SubjectPrerequisiteDB(BaseEntity):
    __tablename__ = 'academics_subject_prerequisites'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    subject_id = Column(String, ForeignKey("academics_subjects.id", ondelete="CASCADE"), nullable=False, index=True)
    prerequisite_id = Column(String, ForeignKey("academics_subjects.id", ondelete="CASCADE"), nullable=False, index=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'subject_id', 'prerequisite_id', name='uq_academics_prereq_tenant_sub_prereq'),
    )


class CurriculumDB(BaseEntity):
    __tablename__ = 'academics_curriculums'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    grade_id = Column(String, ForeignKey("academics_classes.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"), nullable=False, index=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'grade_id', 'academic_year_id', 'name', name='uq_academics_curr_tenant_grade_year_name'),
    )


class CurriculumVersionDB(BaseEntity):
    __tablename__ = 'academics_curriculum_versions'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    curriculum_id = Column(String, ForeignKey("academics_curriculums.id", ondelete="CASCADE"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False)
    status = Column(String, default="DRAFT", nullable=False) # DRAFT, PUBLISHED, ARCHIVED
    published_at = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'curriculum_id', 'version_number', name='uq_academics_curr_ver_tenant_curr_ver'),
    )


class CurriculumSubjectDB(BaseEntity):
    __tablename__ = 'academics_curriculum_subjects'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    curriculum_version_id = Column(String, ForeignKey("academics_curriculum_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    subject_id = Column(String, ForeignKey("academics_subjects.id", ondelete="RESTRICT"), nullable=False, index=True)
    is_elective = Column(Boolean, default=False, nullable=False)
    elective_group_id = Column(String, ForeignKey("academics_elective_groups.id", ondelete="SET NULL"), nullable=True, index=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'curriculum_version_id', 'subject_id', name='uq_academics_curr_sub_tenant_ver_sub'),
    )


# ── SPATIAL / LOCATION SCHEMAS (K-12 Platform - Active) ──

class BuildingDB(BaseEntity):
    __tablename__ = 'academics_buildings'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    campus_id = Column(String, ForeignKey("academics_campuses.id"), nullable=False, index=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'campus_id', 'name', name='uq_academics_buildings_tenant_campus_name'),
    )


class BlockDB(BaseEntity):
    __tablename__ = 'academics_blocks'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    building_id = Column(String, ForeignKey("academics_buildings.id"), nullable=False, index=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'building_id', 'name', name='uq_academics_blocks_tenant_building_name'),
    )


class FloorDB(BaseEntity):
    __tablename__ = 'academics_floors'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    level = Column(Integer, nullable=False)
    block_id = Column(String, ForeignKey("academics_blocks.id"), nullable=False, index=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'block_id', 'level', name='uq_academics_floors_tenant_block_level'),
    )


class RoomLocationDB(BaseEntity):
    """
    @deprecated: RoomLocationDB is deprecated. Use ClassroomDB.
    """
    __tablename__ = 'academics_room_locations'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    capacity = Column(Integer, nullable=True)
    floor_id = Column(String, ForeignKey("academics_floors.id"), nullable=False, index=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'floor_id', 'name', name='uq_academics_room_loc_tenant_floor_name'),
    )


class ClassroomDB(BaseEntity):
    __tablename__ = 'academics_classrooms'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    name = Column(String, nullable=False)
    capacity = Column(Integer, nullable=False)
    room_type = Column(String, default="STANDARD", nullable=False) # STANDARD, SMART_CLASS, LAB, COMPUTER_LAB, etc.
    attributes = Column(JSON, nullable=True) # AC, Projector, Smart Board list
    floor_id = Column(String, ForeignKey("academics_floors.id"), nullable=False, index=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'floor_id', 'name', name='uq_academics_classrooms_tenant_floor_name'),
    )


# ── ACADEMIC ENROLLMENT SCHEMAS (K-12 Platform - Active) ──

class AcademicEnrollmentDB(BaseEntity):
    __tablename__ = 'academic_enrollments'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    student_id = Column(String, ForeignKey("students_enrollment.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"), nullable=False, index=True)
    class_id = Column(String, ForeignKey("academics_classes.id", ondelete="RESTRICT"), nullable=False, index=True)
    section_id = Column(String, ForeignKey("academics_sections.id", ondelete="RESTRICT"), nullable=False, index=True)
    roll_number = Column(String, nullable=True)
    status = Column(String, default="ACTIVE", nullable=False) # ACTIVE, ARCHIVED, COMPLETED, WITHDRAWN, TRANSFERRED
    joined_on = Column(DateTime, nullable=False)
    left_on = Column(DateTime, nullable=True)
    promotion_reference = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'student_id', 'academic_year_id', name='uq_academic_enrollments_student_year'),
        UniqueConstraint('tenant_id', 'academic_year_id', 'section_id', 'roll_number', name='uq_academic_enrollments_roll_number'),
    )


class AcademicEnrollmentHistoryDB(BaseEntity):
    __tablename__ = 'academic_enrollment_histories'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    enrollment_id = Column(String, ForeignKey("academic_enrollments.id", ondelete="CASCADE"), nullable=False, index=True)
    student_id = Column(String, ForeignKey("students_enrollment.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"), nullable=False, index=True)
    class_id = Column(String, ForeignKey("academics_classes.id", ondelete="RESTRICT"), nullable=False)
    section_id = Column(String, ForeignKey("academics_sections.id", ondelete="RESTRICT"), nullable=False)
    roll_number = Column(String, nullable=True)
    status = Column(String, nullable=False)
    changed_at = Column(DateTime, nullable=False)
    reason = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'enrollment_id', 'changed_at', name='uq_academic_enrollment_hist_changed'),
    )


class AcademicPromotionDB(BaseEntity):
    __tablename__ = 'academic_promotions'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    student_id = Column(String, ForeignKey("students_enrollment.id", ondelete="RESTRICT"), nullable=False, index=True)
    from_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"), nullable=False)
    to_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"), nullable=False)
    from_class_id = Column(String, ForeignKey("academics_classes.id", ondelete="RESTRICT"), nullable=False)
    to_class_id = Column(String, ForeignKey("academics_classes.id", ondelete="RESTRICT"), nullable=False)
    from_section_id = Column(String, ForeignKey("academics_sections.id", ondelete="RESTRICT"), nullable=False)
    to_section_id = Column(String, ForeignKey("academics_sections.id", ondelete="RESTRICT"), nullable=False)
    promoted_on = Column(DateTime, nullable=False)
    is_rolled_back = Column(Boolean, default=False, nullable=False)
    rolled_back_at = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'student_id', 'from_year_id', name='uq_academic_promotions_student_from_year'),
    )


class AcademicTransferDB(BaseEntity):
    __tablename__ = 'academic_transfers'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    student_id = Column(String, ForeignKey("students_enrollment.id", ondelete="RESTRICT"), nullable=False, index=True)
    transfer_type = Column(String, nullable=False) # INTERNAL, EXTERNAL_OUT, EXTERNAL_IN
    from_campus_id = Column(String, ForeignKey("academics_campuses.id", ondelete="RESTRICT"), nullable=True)
    to_campus_id = Column(String, ForeignKey("academics_campuses.id", ondelete="RESTRICT"), nullable=True)
    destination_school = Column(String, nullable=True)
    tc_number = Column(String, nullable=True)
    tc_issued_on = Column(DateTime, nullable=True)
    reason = Column(String, nullable=True)
    transferred_on = Column(DateTime, nullable=False)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'student_id', 'transferred_on', name='uq_academic_transfers_student_date'),
    )


class AcademicWithdrawalDB(BaseEntity):
    __tablename__ = 'academic_withdrawals'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    student_id = Column(String, ForeignKey("students_enrollment.id", ondelete="RESTRICT"), nullable=False, index=True)
    withdrawal_type = Column(String, nullable=False) # GRADUATED, DROPOUT, MEDICAL, DISMISSED
    reason = Column(String, nullable=True)
    withdrawn_on = Column(DateTime, nullable=False)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'student_id', 'withdrawn_on', name='uq_academic_withdrawals_student_date'),
    )




# -- MILESTONE 5: TEACHER ASSIGNMENT ENGINE (+ M5 Hardening) -----------------


class ClassTeacherAssignmentDB(BaseEntity):
    """Assigns one teacher as homeroom/class teacher for a section in an academic year.

    M5 Hardening:
      effective_from/to  -- future scheduling: assignment becomes active on effective_from.
                            If None, treated as immediately active (backward-compatible).
    """
    __tablename__ = 'academics_class_teacher_assignments'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    teacher_id = Column(String, ForeignKey("hr_employees.id", ondelete="RESTRICT"), nullable=False, index=True)
    section_id = Column(String, ForeignKey("academics_sections.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"), nullable=False, index=True)
    class_id = Column(String, ForeignKey("academics_classes.id", ondelete="RESTRICT"), nullable=False)

    # ACTIVE | RELIEVED
    status = Column(String, default="ACTIVE", nullable=False)
    assigned_on = Column(DateTime, nullable=False)
    relieved_on = Column(DateTime, nullable=True)
    notes = Column(String, nullable=True)
    priority = Column(Integer, default=1, nullable=False)

    # -- M5 Hardening: Effective date range (timetable-ready, substitute-ready) --
    # Null effective_from => active from assigned_on (backward-compatible)
    # Null effective_to   => indefinitely active
    effective_from = Column(DateTime, nullable=True)
    effective_to = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'section_id', 'academic_year_id', 'status',
                         name='uq_class_teacher_section_year_active'),
        UniqueConstraint('tenant_id', 'teacher_id', 'section_id', 'academic_year_id',
                         name='uq_class_teacher_teacher_section_year'),
    )


class SubjectTeacherAssignmentDB(BaseEntity):
    """Assigns a teacher to teach a specific section-subject per academic year.

    M5 Hardening:
      effective_from/to    -- future scheduling window
      is_substitute        -- TRUE when this is a temporary substitute assignment
      substitute_for_id    -- references the original SubjectTeacherAssignment being substituted;
                             enables the ORIGINAL -> SUBSTITUTE -> RESTORE flow without
                             mutating the original record
    """
    __tablename__ = 'academics_subject_teacher_assignments'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    teacher_id = Column(String, ForeignKey("hr_employees.id", ondelete="RESTRICT"), nullable=False, index=True)
    section_subject_id = Column(String, ForeignKey("academics_section_subjects.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"), nullable=False, index=True)

    # Scheduling slot — nullable until a timetable allocates a fixed period
    day_of_week = Column(Integer, nullable=True)
    period_number = Column(Integer, nullable=True)

    # ACTIVE | RELIEVED | SUBSTITUTED
    status = Column(String, default="ACTIVE", nullable=False)
    assigned_on = Column(DateTime, nullable=False)
    relieved_on = Column(DateTime, nullable=True)
    notes = Column(String, nullable=True)
    priority = Column(Integer, default=1, nullable=False)

    # -- M5 Hardening: Effective date range --
    effective_from = Column(DateTime, nullable=True)
    effective_to = Column(DateTime, nullable=True)

    # -- M5 Hardening: Substitute teacher support --
    # is_substitute=True + substitute_for_id -> substitute assignment
    # Original assignment status = SUBSTITUTED while substitute is ACTIVE
    # On restore: substitute RELIEVED, original back to ACTIVE
    is_substitute = Column(Boolean, default=False, nullable=False)
    substitute_for_id = Column(String, nullable=True, index=True)  # soft-ref to original assignment id

    __table_args__ = (
        # NOTE: 'status' deliberately omitted from unique key — the service-level
        # overlap check prevents duplicate ACTIVE assignments. Including status
        # would prevent valid SUBSTITUTED → restore → ACTIVE state transitions.
        UniqueConstraint('tenant_id', 'teacher_id', 'academic_year_id', 'day_of_week', 'period_number',
                         name='uq_subject_teacher_conflict_guard'),
    )


class TeacherWorkloadDB(BaseEntity):
    """Tracks cumulative period-count workload per teacher per academic year.

    M5 Hardening:
      workload_category -- allows multiple workload dimensions per teacher per year
                          without redesigning this model. Future categories:
                          TEACHING_PERIODS | LAB_HOURS | ADMIN_DUTIES |
                          EXAMINATION_DUTIES | CO_CURRICULAR
      Current implementation uses only TEACHING_PERIODS; other categories can be
      inserted as additional rows with the same (tenant_id, teacher_id, academic_year_id).
    """
    __tablename__ = 'academics_teacher_workloads'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    teacher_id = Column(String, ForeignKey("hr_employees.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"), nullable=False, index=True)

    # -- M5 Hardening: workload category for extensibility --
    # Each (teacher, year, category) combination has its own counter + cap
    workload_category = Column(String, default="TEACHING_PERIODS", nullable=False)

    total_periods_per_week = Column(Integer, default=0, nullable=False)
    max_weekly_periods = Column(Integer, default=30, nullable=False)
    remaining_periods = Column(Integer, default=30, nullable=False)

    __table_args__ = (
        # Category included: one row per (teacher, year, category)
        UniqueConstraint('tenant_id', 'teacher_id', 'academic_year_id', 'workload_category',
                         name='uq_teacher_workload_teacher_year_category'),
    )


class TeacherAvailabilityDB(BaseEntity):
    """Per-slot availability for a teacher. Conflict detector reads this before every assignment.

    M5 Hardening:
      recurrence_type  -- ONE_TIME | WEEKLY | MONTHLY | HOLIDAY
                         allows recurring availability rules in future; current default is ONE_TIME
      availability_type -- SLOT | FULL_DAY | HALF_DAY | LEAVE
                          current implementation uses SLOT; others are reserved for
                          leave management integration
    """
    __tablename__ = 'academics_teacher_availability'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    teacher_id = Column(String, ForeignKey("hr_employees.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"), nullable=False, index=True)
    day_of_week = Column(Integer, nullable=False)
    period_number = Column(Integer, nullable=False)

    # AVAILABLE | UNAVAILABLE | LEAVE
    availability_status = Column(String, default="AVAILABLE", nullable=False)
    reason = Column(String, nullable=True)

    # -- M5 Hardening: extensibility columns --
    recurrence_type = Column(String, default="ONE_TIME", nullable=False)   # ONE_TIME | WEEKLY | MONTHLY | HOLIDAY
    availability_type = Column(String, default="SLOT", nullable=False)     # SLOT | FULL_DAY | HALF_DAY | LEAVE

    __table_args__ = (
        UniqueConstraint('tenant_id', 'teacher_id', 'academic_year_id', 'day_of_week', 'period_number',
                         name='uq_teacher_availability_slot'),
    )


class TeacherAssignmentHistoryDB(BaseEntity):
    """Immutable audit trail for every assignment state change. Write-once, never updated or deleted."""
    __tablename__ = 'academics_teacher_assignment_history'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    assignment_type = Column(String, nullable=False)   # CLASS_TEACHER | SUBJECT_TEACHER
    assignment_id = Column(String, nullable=False, index=True)
    teacher_id = Column(String, ForeignKey("hr_employees.id", ondelete="RESTRICT"), nullable=False, index=True)
    action = Column(String, nullable=False)            # ASSIGNED | RELIEVED | SUBSTITUTED | REINSTATED
    previous_status = Column(String, nullable=True)
    new_status = Column(String, nullable=False)
    reason = Column(String, nullable=True)
    changed_at = Column(DateTime, nullable=False)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'assignment_id', 'changed_at',
                         name='uq_teacher_assignment_history_slot'),
    )


class TeacherConflictLogDB(BaseEntity):
    """Audit log for detected scheduling conflicts written by TeacherConflictDetector."""
    __tablename__ = 'academics_teacher_conflict_logs'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    teacher_id = Column(String, ForeignKey("hr_employees.id", ondelete="RESTRICT"), nullable=False, index=True)
    academic_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"), nullable=False, index=True)
    conflict_type = Column(String, nullable=False)     # PERIOD_CLASH | WORKLOAD_EXCEEDED | UNAVAILABLE
    severity = Column(String, default="ERROR", nullable=False)   # INFO | WARNING | ERROR | CRITICAL
    day_of_week = Column(Integer, nullable=True)
    period_number = Column(Integer, nullable=True)
    conflicting_assignment_id = Column(String, nullable=True)
    description = Column(String, nullable=True)
    detected_at = Column(DateTime, nullable=False)
    resolved = Column(Boolean, default=False, nullable=False)
    resolved_at = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'teacher_id', 'academic_year_id', 'detected_at',
                         name='uq_teacher_conflict_log_slot'),
    )


# -- MILESTONE 6: CALENDAR ENGINE ─────────────────────────────────────────────


class AcademicCalendarDB(BaseEntity):
    """Master calendar anchored to an academic year.
    One primary calendar per tenant per academic year (status=PUBLISHED).
    Draft calendars may coexist during editing.
    """
    __tablename__ = 'academics_calendars'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    academic_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"),
                              nullable=False, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)

    # DRAFT | PUBLISHED | ARCHIVED
    status = Column(String, default="DRAFT", nullable=False)

    # Effective date window for this calendar
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)

    # Working day defaults for this calendar
    default_working_days = Column(String, nullable=True)   # JSON: ["MON","TUE","WED","THU","FRI"]
    default_start_time = Column(String, nullable=True)     # "08:00"
    default_end_time = Column(String, nullable=True)       # "15:00"

    # M6 Hardening: timezone readiness
    # Stores IANA timezone name (e.g., 'Asia/Karachi', 'Africa/Cairo', 'UTC').
    # All stored datetimes remain UTC; this field is used at the application layer
    # for display conversion and recurring event expansion (items 2 & 3).
    timezone = Column(String, default="UTC", nullable=False)

    # M6 Hardening: search readiness — comma-separated tags for Universal Search
    # e.g., "annual,2026-27,primary,foundation". Not analysed at DB level.
    tags = Column(String, nullable=True)

    __table_args__ = (
        # Only one calendar with a given name per (tenant, academic_year)
        # Multiple DRAFT calendars are allowed; service layer enforces one PUBLISHED.
        UniqueConstraint('tenant_id', 'academic_year_id', 'name',
                         name='uq_calendar_year_name'),
    )


class WorkingDayDB(BaseEntity):
    """A single configured working day within a calendar.
    Overrides the calendar's default_working_days for special days (e.g., Saturday makeup class).
    """
    __tablename__ = 'academics_working_days'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    calendar_id = Column(String, ForeignKey("academics_calendars.id", ondelete="CASCADE"),
                         nullable=False, index=True)

    # ISO date of the working day
    date = Column(DateTime, nullable=False)

    # MON | TUE | WED | THU | FRI | SAT | SUN
    day_of_week = Column(String, nullable=False)

    # REGULAR | MAKEUP | COMPENSATORY
    day_type = Column(String, default="REGULAR", nullable=False)

    # Optional period-level override
    start_time = Column(String, nullable=True)
    end_time = Column(String, nullable=True)

    notes = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'calendar_id', 'date',
                         name='uq_working_day_calendar_date'),
    )


class HolidayDB(BaseEntity):
    """A non-working day (public holiday, school holiday, exam break).
    Holidays override working days — if a date is in both WorkingDayDB and HolidayDB,
    HolidayDB takes precedence.
    """
    __tablename__ = 'academics_holidays'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    calendar_id = Column(String, ForeignKey("academics_calendars.id", ondelete="CASCADE"),
                         nullable=False, index=True)

    name = Column(String, nullable=False)

    # Inclusive date range
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)

    # NATIONAL | RELIGIOUS | SCHOOL | EXAM_BREAK | EMERGENCY
    holiday_type = Column(String, default="SCHOOL", nullable=False)

    is_optional = Column(Boolean, default=False, nullable=False)
    notes = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'calendar_id', 'name', 'start_date',
                         name='uq_holiday_calendar_name_date'),
    )


class CalendarEventDB(BaseEntity):
    """A scheduled event in the academic calendar (exam, parent meeting, sports day etc).
    Events are informational; they do not automatically block working days.
    """
    __tablename__ = 'academics_calendar_events'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    calendar_id = Column(String, ForeignKey("academics_calendars.id", ondelete="CASCADE"),
                         nullable=False, index=True)

    title = Column(String, nullable=False)
    description = Column(String, nullable=True)

    # EXAM | PARENT_MEETING | SPORTS | CULTURAL | ADMIN | OTHER
    event_type = Column(String, default="OTHER", nullable=False)

    start_datetime = Column(DateTime, nullable=False)
    end_datetime = Column(DateTime, nullable=False)

    location = Column(String, nullable=True)

    # Optional: scope event to a specific class/section/stream
    academic_class_id = Column(String, nullable=True, index=True)
    section_id = Column(String, nullable=True, index=True)

    # DRAFT | PUBLISHED | CANCELLED
    status = Column(String, default="DRAFT", nullable=False)

    # Recurrence — reserved for future recurring event support
    # ONE_TIME | DAILY | WEEKLY | MONTHLY
    recurrence_type = Column(String, default="ONE_TIME", nullable=False)
    recurrence_end_date = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'calendar_id', 'title', 'start_datetime',
                         name='uq_calendar_event_calendar_title_start'),
    )


class CalendarEventExceptionDB(BaseEntity):
    """Exception override for a recurring calendar event (cancel one occurrence, change time etc).
    Only valid when parent CalendarEventDB.recurrence_type != ONE_TIME.
    """
    __tablename__ = 'academics_calendar_event_exceptions'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    event_id = Column(String, ForeignKey("academics_calendar_events.id", ondelete="CASCADE"),
                      nullable=False, index=True)

    # The occurrence date this exception applies to
    occurrence_date = Column(DateTime, nullable=False)

    # CANCELLED | RESCHEDULED
    exception_type = Column(String, nullable=False)

    # Override fields (populated when exception_type=RESCHEDULED)
    new_start_datetime = Column(DateTime, nullable=True)
    new_end_datetime = Column(DateTime, nullable=True)
    reason = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'event_id', 'occurrence_date',
                         name='uq_event_exception_event_date'),
    )


# -- MILESTONE 7: POLICIES ENGINE ─────────────────────────────────────────────

class GradingScaleDB(BaseEntity):
    """Represents a school grading scale (e.g., standard letter grading)."""
    __tablename__ = 'academics_grading_scales'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    academic_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"),
                              nullable=False, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=True)

    # M7 Hardening columns
    status = Column(String, default="DRAFT", nullable=False)  # DRAFT | PUBLISHED | ARCHIVED
    effective_from = Column(DateTime, nullable=True)
    effective_to = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'academic_year_id', 'name',
                         name='uq_grading_scale_year_name'),
    )


class GradingScaleRuleDB(BaseEntity):
    """Rules/boundaries for a specific grading scale (e.g. A: 90-100, B: 80-89)."""
    __tablename__ = 'academics_grading_scale_rules'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    grading_scale_id = Column(String, ForeignKey("academics_grading_scales.id", ondelete="CASCADE"),
                              nullable=False, index=True)
    grade_letter = Column(String, nullable=False)
    min_score = Column(sa.Float() if 'sa' in globals() or 'sa' in locals() else Column(String).type, nullable=False)
    max_score = Column(sa.Float() if 'sa' in globals() or 'sa' in locals() else Column(String).type, nullable=False)
    grade_point = Column(sa.Float() if 'sa' in globals() or 'sa' in locals() else Column(String).type, nullable=False)
    is_passing = Column(Boolean, default=True, nullable=False)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'grading_scale_id', 'grade_letter',
                         name='uq_grading_scale_rule_letter'),
    )


class PromotionPolicyDB(BaseEntity):
    """Rules for student promotion to the next grade at the end of the year."""
    __tablename__ = 'academics_promotion_policies'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    academic_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"),
                              nullable=False, index=True)
    name = Column(String, nullable=False)
    min_cgpa = Column(sa.Float() if 'sa' in globals() or 'sa' in locals() else Column(String).type, nullable=True)
    min_attendance_percentage = Column(sa.Float() if 'sa' in globals() or 'sa' in locals() else Column(String).type, nullable=True)
    max_failed_subjects = Column(Integer, nullable=True)

    # M7 Hardening columns
    status = Column(String, default="DRAFT", nullable=False)  # DRAFT | PUBLISHED | ARCHIVED
    effective_from = Column(DateTime, nullable=True)
    effective_to = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'academic_year_id', 'name',
                         name='uq_promotion_policy_year_name'),
    )


class AttendancePolicyDB(BaseEntity):
    """Enforces attendance compliance limits (minimum required attendance)."""
    __tablename__ = 'academics_attendance_policies'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    academic_year_id = Column(String, ForeignKey("academics_years.id", ondelete="RESTRICT"),
                              nullable=False, index=True)
    name = Column(String, nullable=False)
    minimum_attendance_percent = Column(sa.Float() if 'sa' in globals() or 'sa' in locals() else Column(String).type, nullable=False)
    warn_attendance_percent = Column(sa.Float() if 'sa' in globals() or 'sa' in locals() else Column(String).type, nullable=True)
    allow_medical_leaves = Column(Boolean, default=True, nullable=False)

    # M7 Hardening columns
    status = Column(String, default="DRAFT", nullable=False)  # DRAFT | PUBLISHED | ARCHIVED
    effective_from = Column(DateTime, nullable=True)
    effective_to = Column(DateTime, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'academic_year_id', 'name',
                         name='uq_attendance_policy_year_name'),
    )


# -- MILESTONE 9: BULK OPERATIONS ENGINE ──────────────────────────────────────

class BulkJobDB(BaseEntity):
    """Represents a bulk job header tracking status, progress, and execution counts."""
    __tablename__ = 'academic_bulk_jobs'
    id = Column(String, primary_key=True)  # job_id (UUIDv7)
    operation_type = Column(String, nullable=False)  # "PROMOTION" | "ENROLLMENT" | "TEACHER_ASSIGNMENT" | "ARCHIVE"
    total_records = Column(Integer, default=0, nullable=False)
    processed_records = Column(Integer, default=0, nullable=False)
    failed_records = Column(Integer, default=0, nullable=False)
    skipped_records = Column(Integer, default=0, nullable=False)
    
    # QUEUED | RUNNING | PARTIAL_SUCCESS | SUCCESS | FAILED | CANCELLED
    status = Column(String, default="QUEUED", nullable=False)
    
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    error_message = Column(String, nullable=True)
    
    # Concurrency key (e.g. "promotion-yr-2026") to block concurrent duplicate bulk runs
    concurrency_key = Column(String, nullable=True, index=True)
    
    # Request fingerprint for idempotency lookup
    idempotency_key = Column(String, nullable=True, index=True)
    
    # Serialized payload and response cache
    payload_data = Column(JSON, nullable=True)
    response_cache = Column(JSON, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'idempotency_key', name='uq_bulk_job_idempotency'),
    )


class BulkJobItemDB(BaseEntity):
    """Represents individual record line items processed within a bulk job."""
    __tablename__ = 'academic_bulk_job_items'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid7()))
    job_id = Column(String, ForeignKey("academic_bulk_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Key identifying the resource (e.g. student_id, teacher_id, or entity_id)
    record_key = Column(String, nullable=False)
    
    # SUCCESS | FAILED | SKIPPED
    status = Column(String, default="QUEUED", nullable=False)
    
    record_payload = Column(JSON, nullable=True)
    error_message = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'job_id', 'record_key', name='uq_bulk_job_item_key'),
    )


# -- MILESTONE 10: ARCHIVAL & PURGING ENGINE ──────────────────────────────────

class ArchivedRecordDB(BaseEntity):
    """Ledger tracking all archived records, their original state, retention, and legal holds."""
    __tablename__ = 'academic_archived_records'
    id = Column(String, primary_key=True)  # job_id (UUIDv7)
    entity_type = Column(String, nullable=False)  # "subject" | "class" | "section" | "calendar" | "policy" | "academic_year"
    entity_id = Column(String, nullable=False, index=True)
    original_data = Column(JSON, nullable=False)  # Serialized entity & children data
    archived_at = Column(DateTime, nullable=False)
    archived_by = Column(String, nullable=False)
    retention_expires_at = Column(DateTime, nullable=True)
    legal_hold = Column(Boolean, default=False, nullable=False)
    
    # Ledger Integrity Fields (Item 1)
    archive_reason = Column(String, nullable=True)
    archive_source = Column(String, nullable=True)  # e.g., "API", "BULK_JOB", "SCHEDULER"
    archive_version = Column(Integer, default=1, nullable=False)
    checksum = Column(String, nullable=True)
    schema_version = Column(String, nullable=True)

    # Legal Hold Hardening Fields (Item 6)
    legal_hold_reason = Column(String, nullable=True)
    legal_hold_expires_at = Column(DateTime, nullable=True)
    legal_hold_created_by = Column(String, nullable=True)
    legal_hold_approved_by = Column(String, nullable=True)
    legal_hold_notes = Column(String, nullable=True)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'entity_type', 'entity_id', name='uq_archived_record'),
    )


class RetentionPolicyDB(BaseEntity):
    """Configurable retention policies per tenant and resource type supporting granular periods."""
    __tablename__ = 'academic_retention_policies'
    id = Column(String, primary_key=True)  # UUIDv7
    resource_type = Column(String, nullable=False)  # "attendance" | "exams" | "audit_logs" | "temp_files" | "academic_year"
    
    # Retention Engine Hardening Fields (Item 5)
    retention_unit = Column(String, default="YEARS", nullable=False)  # "YEARS", "MONTHS", "DAYS", "HOURS"
    retention_value = Column(Integer, default=7, nullable=False)
    
    is_active = Column(Boolean, default=True, nullable=False)

    __table_args__ = (
        UniqueConstraint('tenant_id', 'resource_type', name='uq_retention_policy_resource'),
    )


class PurgeRequestDB(BaseEntity):
    """Two-step purge tracking request header for safe physical deletes (Item 3)."""
    __tablename__ = 'academic_purge_requests'
    id = Column(String, primary_key=True)  # UUIDv7
    entity_type = Column(String, nullable=False)
    entity_id = Column(String, nullable=False, index=True)
    status = Column(String, default="PENDING", nullable=False)  # PENDING | APPROVED | EXECUTED | REJECTED
    reason = Column(String, nullable=False)
    operator_id = Column(String, nullable=False)
    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    execution_job_id = Column(String, nullable=True)


from sqlalchemy import event

@event.listens_for(TeacherAssignmentHistoryDB, "before_update")
def prevent_history_update(mapper, connection, target):
    raise ValueError("History records are immutable and cannot be updated.")

@event.listens_for(TeacherAssignmentHistoryDB, "before_delete")
def prevent_history_delete(mapper, connection, target):
    raise ValueError("History records are immutable and cannot be deleted.")
