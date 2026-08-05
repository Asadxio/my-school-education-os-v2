from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

class PaginationParams(BaseModel):
    skip: int = Field(0, ge=0)
    limit: int = Field(100, ge=1, le=1000)

class AcademicYearCreate(BaseModel):
    name: str
    start_date: datetime
    end_date: datetime
    is_active: bool = False
    tenant_id: Optional[str] = None

class AcademicYearUpdate(BaseModel):
    name: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_active: Optional[bool] = None

class AcademicYearResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    start_date: datetime
    end_date: datetime
    is_active: bool
    status: str
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class AcademicSessionCreate(BaseModel):
    name: str
    academic_year_id: str
    start_date: datetime
    end_date: datetime
    tenant_id: Optional[str] = None

class AcademicSessionUpdate(BaseModel):
    name: Optional[str] = None
    academic_year_id: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class AcademicSessionResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    academic_year_id: str
    start_date: datetime
    end_date: datetime
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class CampusCreate(BaseModel):
    name: str
    address: Optional[str] = None
    contact_info: Optional[str] = None
    tenant_id: Optional[str] = None

class CampusUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    contact_info: Optional[str] = None

class CampusResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    address: Optional[str] = None
    contact_info: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class AcademicClassCreate(BaseModel):
    name: str
    campus_id: str
    tenant_id: Optional[str] = None

class AcademicClassUpdate(BaseModel):
    name: Optional[str] = None
    campus_id: Optional[str] = None

class AcademicClassResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    campus_id: str
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class AcademicSectionCreate(BaseModel):
    name: str
    academic_class_id: str
    capacity: Optional[int] = None
    tenant_id: Optional[str] = None

class AcademicSectionUpdate(BaseModel):
    name: Optional[str] = None
    academic_class_id: Optional[str] = None
    capacity: Optional[int] = None

class AcademicSectionResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    academic_class_id: str
    capacity: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class StreamCreate(BaseModel):
    name: str
    code: str
    tenant_id: Optional[str] = None

class StreamUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None

class StreamResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    code: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class HouseCreate(BaseModel):
    name: str
    color: Optional[str] = None
    tenant_id: Optional[str] = None

class HouseUpdate(BaseModel):
    name: Optional[str] = None
    color: Optional[str] = None

class HouseResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    color: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class SubjectCreate(BaseModel):
    name: str
    code: str
    description: Optional[str] = None
    tenant_id: Optional[str] = None

class SubjectUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None

class SubjectResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    code: str
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

# ── SUBJECT ENGINE SCHEMAS ──

class SubjectGroupCreate(BaseModel):
    name: str
    description: Optional[str] = None
    tenant_id: Optional[str] = None

class SubjectGroupUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

class SubjectGroupResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ElectiveGroupCreate(BaseModel):
    name: str
    min_selections: int = 1
    max_selections: int = 1
    tenant_id: Optional[str] = None

class ElectiveGroupUpdate(BaseModel):
    name: Optional[str] = None
    min_selections: Optional[int] = None
    max_selections: Optional[int] = None

class ElectiveGroupResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    min_selections: int
    max_selections: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class SectionSubjectCreate(BaseModel):
    section_id: str
    subject_id: str
    is_elective: bool = False
    elective_group_id: Optional[str] = None
    tenant_id: Optional[str] = None

class SectionSubjectUpdate(BaseModel):
    section_id: Optional[str] = None
    subject_id: Optional[str] = None
    is_elective: Optional[bool] = None
    elective_group_id: Optional[str] = None

class SectionSubjectResponse(BaseModel):
    id: str
    tenant_id: str
    section_id: str
    subject_id: str
    is_elective: bool
    elective_group_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class SubjectPrerequisiteCreate(BaseModel):
    subject_id: str
    prerequisite_id: str
    tenant_id: Optional[str] = None

class SubjectPrerequisiteResponse(BaseModel):
    id: str
    tenant_id: str
    subject_id: str
    prerequisite_id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class CurriculumCreate(BaseModel):
    name: str
    grade_id: str
    academic_year_id: str
    tenant_id: Optional[str] = None

class CurriculumUpdate(BaseModel):
    name: Optional[str] = None
    grade_id: Optional[str] = None
    academic_year_id: Optional[str] = None

class CurriculumResponse(BaseModel):
    id: str
    tenant_id: str
    name: str
    grade_id: str
    academic_year_id: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class CurriculumVersionCreate(BaseModel):
    curriculum_id: str
    tenant_id: Optional[str] = None

class CurriculumVersionUpdate(BaseModel):
    status: str # DRAFT, PUBLISHED, ARCHIVED

class CurriculumVersionResponse(BaseModel):
    id: str
    tenant_id: str
    curriculum_id: str
    version_number: int
    status: str
    published_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class CurriculumSubjectCreate(BaseModel):
    curriculum_version_id: str
    subject_id: str
    is_elective: bool = False
    elective_group_id: Optional[str] = None
    tenant_id: Optional[str] = None

class CurriculumSubjectResponse(BaseModel):
    id: str
    tenant_id: str
    curriculum_version_id: str
    subject_id: str
    is_elective: bool
    elective_group_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

# ── ENROLLMENT ENGINE SCHEMAS ──

class AcademicEnrollmentCreate(BaseModel):
    student_id: str
    academic_year_id: str
    class_id: str
    section_id: str
    roll_number: Optional[str] = None
    tenant_id: Optional[str] = None

class AcademicEnrollmentResponse(BaseModel):
    id: str
    tenant_id: str
    student_id: str
    academic_year_id: str
    class_id: str
    section_id: str
    roll_number: Optional[str] = None
    status: str
    joined_on: datetime
    left_on: Optional[datetime] = None
    promotion_reference: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class StudentPromotionCreate(BaseModel):
    student_id: str
    from_year_id: str
    to_year_id: str
    from_class_id: str
    to_class_id: str
    from_section_id: str
    to_section_id: str
    tenant_id: Optional[str] = None

class StudentPromotionResponse(BaseModel):
    id: str
    tenant_id: str
    student_id: str
    from_year_id: str
    to_year_id: str
    from_class_id: str
    to_class_id: str
    from_section_id: str
    to_section_id: str
    promoted_on: datetime
    is_rolled_back: bool
    rolled_back_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class StudentTransferCreate(BaseModel):
    student_id: str
    transfer_type: str # INTERNAL, EXTERNAL_OUT, EXTERNAL_IN
    from_campus_id: Optional[str] = None
    to_campus_id: Optional[str] = None
    destination_school: Optional[str] = None
    tc_number: Optional[str] = None
    reason: Optional[str] = None
    tenant_id: Optional[str] = None

class StudentTransferResponse(BaseModel):
    id: str
    tenant_id: str
    student_id: str
    transfer_type: str
    from_campus_id: Optional[str] = None
    to_campus_id: Optional[str] = None
    destination_school: Optional[str] = None
    tc_number: Optional[str] = None
    tc_issued_on: Optional[datetime] = None
    reason: Optional[str] = None
    transferred_on: datetime
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class StudentWithdrawalCreate(BaseModel):
    student_id: str
    withdrawal_type: str # GRADUATED, DROPOUT, MEDICAL, DISMISSED
    reason: Optional[str] = None
    tenant_id: Optional[str] = None

class StudentWithdrawalResponse(BaseModel):
    id: str
    tenant_id: str
    student_id: str
    withdrawal_type: str
    reason: Optional[str] = None
    withdrawn_on: datetime
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# MILESTONE 5 -- TEACHER ASSIGNMENT ENGINE  (+ M5 Hardening)
# ---------------------------------------------------------------------------

class ClassTeacherAssignmentCreate(BaseModel):
    teacher_id: str
    section_id: str
    academic_year_id: str
    class_id: str
    notes: Optional[str] = None
    priority: int = 1
    # M5 Hardening: future scheduling window
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None

class ClassTeacherAssignmentRelieve(BaseModel):
    assignment_id: str
    version: int = 1
    reason: Optional[str] = None

class ClassTeacherAssignmentResponse(BaseModel):
    id: str
    tenant_id: str
    teacher_id: str
    section_id: str
    academic_year_id: str
    class_id: str
    status: str
    assigned_on: datetime
    relieved_on: Optional[datetime] = None
    notes: Optional[str] = None
    priority: int
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SubjectTeacherAssignmentCreate(BaseModel):
    teacher_id: str
    section_subject_id: str
    academic_year_id: str
    day_of_week: Optional[int] = None
    period_number: Optional[int] = None
    notes: Optional[str] = None
    priority: int = 1
    # M5 Hardening: scheduling window
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None
    # M5 Hardening: substitute support (caller sets these for a substitute assignment)
    is_substitute: bool = False
    substitute_for_id: Optional[str] = None

class SubjectTeacherAssignmentRelieve(BaseModel):
    assignment_id: str
    version: int = 1
    reason: Optional[str] = None

class SubjectTeacherAssignmentResponse(BaseModel):
    id: str
    tenant_id: str
    teacher_id: str
    section_subject_id: str
    academic_year_id: str
    day_of_week: Optional[int] = None
    period_number: Optional[int] = None
    status: str
    assigned_on: datetime
    relieved_on: Optional[datetime] = None
    notes: Optional[str] = None
    priority: int
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None
    is_substitute: bool = False
    substitute_for_id: Optional[str] = None
    version: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TeacherWorkloadCreate(BaseModel):
    teacher_id: str
    academic_year_id: str
    max_weekly_periods: int = 30
    # M5 Hardening: workload category for extensibility
    workload_category: str = "TEACHING_PERIODS"

class TeacherWorkloadResponse(BaseModel):
    id: str
    tenant_id: str
    teacher_id: str
    academic_year_id: str
    workload_category: str
    total_periods_per_week: int
    max_weekly_periods: int
    remaining_periods: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TeacherAvailabilityCreate(BaseModel):
    teacher_id: str
    academic_year_id: str
    day_of_week: int
    period_number: int
    availability_status: str = "AVAILABLE"
    reason: Optional[str] = None
    # M5 Hardening: extensibility
    recurrence_type: str = "ONE_TIME"    # ONE_TIME | WEEKLY | MONTHLY | HOLIDAY
    availability_type: str = "SLOT"      # SLOT | FULL_DAY | HALF_DAY | LEAVE

class TeacherAvailabilityResponse(BaseModel):
    id: str
    tenant_id: str
    teacher_id: str
    academic_year_id: str
    day_of_week: int
    period_number: int
    availability_status: str
    reason: Optional[str] = None
    recurrence_type: str
    availability_type: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TeacherAssignmentHistoryResponse(BaseModel):
    id: str
    tenant_id: str
    assignment_type: str
    assignment_id: str
    teacher_id: str
    action: str
    previous_status: Optional[str] = None
    new_status: str
    reason: Optional[str] = None
    changed_at: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TeacherConflictLogResponse(BaseModel):
    id: str
    tenant_id: str
    teacher_id: str
    academic_year_id: str
    conflict_type: str
    severity: str
    day_of_week: Optional[int] = None
    period_number: Optional[int] = None
    conflicting_assignment_id: Optional[str] = None
    description: Optional[str] = None
    detected_at: datetime
    resolved: bool
    resolved_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# MILESTONE 6 -- CALENDAR ENGINE
# ---------------------------------------------------------------------------

class AcademicCalendarCreate(BaseModel):
    academic_year_id: str
    name: str
    description: Optional[str] = None
    start_date: datetime
    end_date: datetime
    default_working_days: Optional[str] = None   # JSON string: '["MON","TUE","WED","THU","FRI"]'
    default_start_time: Optional[str] = None
    default_end_time: Optional[str] = None
    # M6 Hardening: timezone readiness
    timezone: str = "UTC"                        # IANA timezone e.g. 'Asia/Karachi'
    # M6 Hardening: search tags
    tags: Optional[str] = None

class AcademicCalendarUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    default_working_days: Optional[str] = None
    default_start_time: Optional[str] = None
    default_end_time: Optional[str] = None
    timezone: Optional[str] = None
    tags: Optional[str] = None

class AcademicCalendarPublish(BaseModel):
    calendar_id: str

class AcademicCalendarResponse(BaseModel):
    id: str
    tenant_id: str
    academic_year_id: str
    name: str
    description: Optional[str] = None
    status: str
    start_date: datetime
    end_date: datetime
    default_working_days: Optional[str] = None
    default_start_time: Optional[str] = None
    default_end_time: Optional[str] = None
    timezone: str = "UTC"
    tags: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class WorkingDayCreate(BaseModel):
    calendar_id: str
    date: datetime
    day_of_week: str
    day_type: str = "REGULAR"
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    notes: Optional[str] = None

class WorkingDayUpdate(BaseModel):
    day_type: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    notes: Optional[str] = None

class WorkingDayResponse(BaseModel):
    id: str
    tenant_id: str
    calendar_id: str
    date: datetime
    day_of_week: str
    day_type: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class HolidayCreate(BaseModel):
    calendar_id: str
    name: str
    start_date: datetime
    end_date: datetime
    holiday_type: str = "SCHOOL"
    is_optional: bool = False
    notes: Optional[str] = None

class HolidayUpdate(BaseModel):
    name: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    holiday_type: Optional[str] = None
    is_optional: Optional[bool] = None
    notes: Optional[str] = None

class HolidayResponse(BaseModel):
    id: str
    tenant_id: str
    calendar_id: str
    name: str
    start_date: datetime
    end_date: datetime
    holiday_type: str
    is_optional: bool
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CalendarEventCreate(BaseModel):
    calendar_id: str
    title: str
    description: Optional[str] = None
    event_type: str = "OTHER"
    start_datetime: datetime
    end_datetime: datetime
    location: Optional[str] = None
    academic_class_id: Optional[str] = None
    section_id: Optional[str] = None
    recurrence_type: str = "ONE_TIME"
    recurrence_end_date: Optional[datetime] = None

class CalendarEventUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    event_type: Optional[str] = None
    start_datetime: Optional[datetime] = None
    end_datetime: Optional[datetime] = None
    location: Optional[str] = None
    academic_class_id: Optional[str] = None
    section_id: Optional[str] = None
    status: Optional[str] = None

class CalendarEventPublish(BaseModel):
    event_id: str

class CalendarEventCancel(BaseModel):
    event_id: str
    reason: Optional[str] = None

class CalendarEventResponse(BaseModel):
    id: str
    tenant_id: str
    calendar_id: str
    title: str
    description: Optional[str] = None
    event_type: str
    start_datetime: datetime
    end_datetime: datetime
    location: Optional[str] = None
    academic_class_id: Optional[str] = None
    section_id: Optional[str] = None
    status: str
    recurrence_type: str
    recurrence_end_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CalendarEventExceptionCreate(BaseModel):
    event_id: str
    occurrence_date: datetime
    exception_type: str          # CANCELLED | RESCHEDULED
    new_start_datetime: Optional[datetime] = None
    new_end_datetime: Optional[datetime] = None
    reason: Optional[str] = None

class CalendarEventExceptionResponse(BaseModel):
    id: str
    tenant_id: str
    event_id: str
    occurrence_date: datetime
    exception_type: str
    new_start_datetime: Optional[datetime] = None
    new_end_datetime: Optional[datetime] = None
    reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# MILESTONE 7 -- POLICIES ENGINE
# ---------------------------------------------------------------------------

class GradingScaleCreate(BaseModel):
    academic_year_id: str
    name: str
    description: Optional[str] = None
    status: str = "DRAFT"
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None

class GradingScaleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None

class GradingScaleResponse(BaseModel):
    id: str
    tenant_id: str
    academic_year_id: str
    name: str
    description: Optional[str] = None
    status: str
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class GradingScaleRuleCreate(BaseModel):
    grading_scale_id: str
    grade_letter: str
    min_score: float
    max_score: float
    grade_point: float
    is_passing: bool = True

class GradingScaleRuleUpdate(BaseModel):
    grade_letter: Optional[str] = None
    min_score: Optional[float] = None
    max_score: Optional[float] = None
    grade_point: Optional[float] = None
    is_passing: Optional[bool] = None

class GradingScaleRuleResponse(BaseModel):
    id: str
    tenant_id: str
    grading_scale_id: str
    grade_letter: str
    min_score: float
    max_score: float
    grade_point: float
    is_passing: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class PromotionPolicyCreate(BaseModel):
    academic_year_id: str
    name: str
    min_cgpa: Optional[float] = None
    min_attendance_percentage: Optional[float] = None
    max_failed_subjects: Optional[int] = None
    status: str = "DRAFT"
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None

class PromotionPolicyUpdate(BaseModel):
    name: Optional[str] = None
    min_cgpa: Optional[float] = None
    min_attendance_percentage: Optional[float] = None
    max_failed_subjects: Optional[int] = None
    status: Optional[str] = None
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None

class PromotionPolicyResponse(BaseModel):
    id: str
    tenant_id: str
    academic_year_id: str
    name: str
    min_cgpa: Optional[float] = None
    min_attendance_percentage: Optional[float] = None
    max_failed_subjects: Optional[int] = None
    status: str
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AttendancePolicyCreate(BaseModel):
    academic_year_id: str
    name: str
    minimum_attendance_percent: float
    warn_attendance_percent: Optional[float] = None
    allow_medical_leaves: bool = True
    status: str = "DRAFT"
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None

class AttendancePolicyUpdate(BaseModel):
    name: Optional[str] = None
    minimum_attendance_percent: Optional[float] = None
    warn_attendance_percent: Optional[float] = None
    allow_medical_leaves: Optional[bool] = None
    status: Optional[str] = None
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None

class AttendancePolicyResponse(BaseModel):
    id: str
    tenant_id: str
    academic_year_id: str
    name: str
    minimum_attendance_percent: float
    warn_attendance_percent: Optional[float] = None
    allow_medical_leaves: bool
    status: str
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


# ---------------------------------------------------------------------------
# MILESTONE 8 -- UNIVERSAL SEARCH & ANALYTICS ENGINE
# ---------------------------------------------------------------------------

class SearchResultItem(BaseModel):
    id: str
    entity_type: str  # "subject", "class", "section", "calendar", "policy"
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None

class UniversalSearchResponse(BaseModel):
    items: List[SearchResultItem]
    page: int
    page_size: int
    total: int
    has_next: bool


class AcademicOverviewMetrics(BaseModel):
    total_subjects: int
    total_classes: int
    total_sections: int
    total_enrolled_students: int
    total_assigned_teachers: int

class CalendarMetrics(BaseModel):
    total_working_days: int
    total_holidays: int
    upcoming_events_count: int

class PoliciesMetrics(BaseModel):
    total_grading_scales: int
    total_promotion_policies: int
    total_attendance_policies: int

class TeacherWorkloadMetric(BaseModel):
    teacher_id: str
    total_periods_per_week: int
    max_weekly_periods: int
    workload_category: str

class BulkJobsMetrics(BaseModel):
    running_jobs: int
    completed_jobs: int
    failed_jobs: int
    avg_duration_ms: float
    avg_throughput: float

class ArchivalMetrics(BaseModel):
    archived_records: int
    pending_purge: int
    legal_holds: int
    restore_operations: int
    avg_retention_age_days: float
    
    # Hardening fields (Item 9)
    restore_success_rate: float
    purge_success_rate: float
    avg_archive_duration: float
    records_under_legal_hold: int
    oldest_archived_record: str
    retention_backlog: int


class AcademicAnalyticsResponse(BaseModel):
    overview: AcademicOverviewMetrics
    calendar: CalendarMetrics
    policies: PoliciesMetrics
    teacher_workloads: List[TeacherWorkloadMetric]
    bulk_jobs: BulkJobsMetrics
    archival: ArchivalMetrics



# ---------------------------------------------------------------------------
# MILESTONE 9 -- BULK OPERATIONS ENGINE
# ---------------------------------------------------------------------------

class BulkPromotionRecord(BaseModel):
    student_id: str
    target_year_id: str
    target_section_id: str

class BulkPromotionRequest(BaseModel):
    source_year_id: str
    target_year_id: str
    records: List[BulkPromotionRecord]


class BulkEnrollmentRecord(BaseModel):
    student_id: str
    academic_year_id: str
    class_id: str
    section_id: str

class BulkEnrollmentRequest(BaseModel):
    records: List[BulkEnrollmentRecord]


class BulkTeacherAssignmentRecord(BaseModel):
    teacher_id: str
    academic_year_id: str
    section_subject_id: str
    day_of_week: int
    period_number: int

class BulkTeacherAssignmentRequest(BaseModel):
    records: List[BulkTeacherAssignmentRecord]


class BulkArchiveRecord(BaseModel):
    entity_id: str
    entity_type: str  # "subject" | "class" | "section" | "calendar" | "policy"

class BulkArchiveRequest(BaseModel):
    records: List[BulkArchiveRecord]


class BulkJobResponse(BaseModel):
    job_id: str
    tenant_id: str
    operation_type: str
    total_records: int
    processed_records: int
    failed_records: int
    skipped_records: int
    status: str
    percentage: float
    eta_seconds: Optional[int] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    error_message: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class ArchiveRequest(BaseModel):
    entity_type: str  # "subject" | "class" | "section" | "calendar" | "policy" | "academic_year"
    entity_id: str
    reason: str
    force_archive: bool = False
    archive_source: Optional[str] = "API"

class RestoreRequest(BaseModel):
    entity_type: str
    entity_id: str

class RestorePreviewResponse(BaseModel):
    conflicts: List[str]
    missing_parents: List[str]
    duplicate_keys: List[str]
    objects_to_restore: List[str]

class PurgeRequest(BaseModel):
    entity_type: str
    entity_id: str
    confirmation_token: str
    reason: str

class PurgeRequestResponse(BaseModel):
    id: str
    tenant_id: str
    entity_type: str
    entity_id: str
    status: str
    reason: str
    operator_id: str
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    execution_job_id: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class LegalHoldRequest(BaseModel):
    entity_type: str
    entity_id: str
    reason: Optional[str] = None
    expiration_days: Optional[int] = None
    notes: Optional[str] = None

class ArchivedRecordResponse(BaseModel):
    id: str
    tenant_id: str
    entity_type: str
    entity_id: str
    archived_at: datetime
    archived_by: str
    retention_expires_at: Optional[datetime] = None
    legal_hold: bool
    
    # Ledger integrity fields
    archive_reason: Optional[str] = None
    archive_source: Optional[str] = None
    archive_version: int
    checksum: Optional[str] = None
    schema_version: Optional[str] = None

    # Legal hold details
    legal_hold_reason: Optional[str] = None
    legal_hold_expires_at: Optional[datetime] = None
    legal_hold_created_by: Optional[str] = None
    legal_hold_approved_by: Optional[str] = None
    legal_hold_notes: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class RetentionPolicyCreate(BaseModel):
    resource_type: str
    retention_unit: str  # "YEARS", "MONTHS", "DAYS", "HOURS"
    retention_value: int

class RetentionPolicyResponse(BaseModel):
    id: str
    tenant_id: str
    resource_type: str
    retention_unit: str
    retention_value: int
    is_active: bool
    model_config = ConfigDict(from_attributes=True)


class TeacherTimelineResponse(BaseModel):
    teacher_id: str
    class_assignments: List[ClassTeacherAssignmentResponse]
    subject_assignments: List[SubjectTeacherAssignmentResponse]
    workloads: List[TeacherWorkloadResponse]
    availabilities: List[TeacherAvailabilityResponse]
    history: List[TeacherAssignmentHistoryResponse]
    conflicts: List[TeacherConflictLogResponse]

