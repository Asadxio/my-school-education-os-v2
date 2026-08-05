from typing import List, Optional, Dict, Any
from datetime import date, datetime
from pydantic import BaseModel, Field
from src.shared.domain.enums import (
    ExamSessionType, ExamSessionStatus, MarksEntryStatus,
    StudentResultStatus, ModerationDecision, CreditSource,
    RankingPolicy, ResultApprovalStatus,
)


# ── Request Schemas ───────────────────────────────────────────

class AssessmentComponentCreateSchema(BaseModel):
    name: str
    max_marks: float
    pass_marks: float = 0.0
    weightage_percent: Optional[float] = None
    is_mandatory: bool = True
    display_order: int = 1

class AssessmentTemplateCreateSchema(BaseModel):
    name: str
    total_marks: float
    pass_marks: float
    description: Optional[str] = None
    components: Optional[List[AssessmentComponentCreateSchema]] = None

class ExamSessionCreateSchema(BaseModel):
    campus_id: str
    academic_year: str
    term: str
    name: str
    session_type: ExamSessionType = ExamSessionType.MIDTERM
    start_date: date
    end_date: date
    ranking_policy: RankingPolicy = RankingPolicy.COMPETITION
    grade_scale_id: Optional[str] = None

class SubjectExamCreateSchema(BaseModel):
    subject_id: str
    subject_name: str
    class_id: str
    section_id: str
    credit_hours: float = 1.0
    credit_source: CreditSource = CreditSource.MANUAL
    template_id: Optional[str] = None
    is_mandatory: bool = True
    exam_date: Optional[date] = None
    duration_minutes: Optional[int] = None
    venue: Optional[str] = None
    invigilator_id: Optional[str] = None

class MarksEntryCreateSchema(BaseModel):
    student_id: str
    component_marks: Dict[str, float] = Field(default_factory=dict)
    is_absent: bool = False
    is_exempted: bool = False
    entered_by: str
    version: Optional[int] = None

class GradeBoundaryCreateSchema(BaseModel):
    grade_scale_id: str
    grade_scale_name: str
    grade_scale_version: int = 1
    effective_from: date
    effective_to: Optional[date] = None
    grade_label: str
    min_percentage: float
    max_percentage: float
    grade_points: float
    is_passing: bool = True
    remarks: Optional[str] = None

class PromotionRuleCreateSchema(BaseModel):
    academic_year: str
    from_class_id: str
    to_class_id: str
    min_attendance_percent: float = 75.0
    min_overall_percentage: float = 35.0
    max_failed_subjects: int = 2
    compartment_max_subjects: int = 2
    mandatory_subject_ids: Optional[List[str]] = None
    optional_subject_ids: Optional[List[str]] = None

class ComputeResultsSchema(BaseModel):
    class_id: str
    section_id: str
    grade_scale_id: str
    student_ids: List[str]

class SubmitForApprovalSchema(BaseModel):
    section_id: str
    submitted_by: str

class HODApproveSchema(BaseModel):
    section_id: str
    hod_id: str
    remarks: Optional[str] = None

class PrincipalApproveSchema(BaseModel):
    section_id: str
    principal_id: str
    remarks: Optional[str] = None

class GenerateReportCardsSchema(BaseModel):
    section_id: str
    student_ids: List[str]
    generated_by: str

class GenerateTranscriptSchema(BaseModel):
    student_id: str
    academic_year: str
    exam_session_ids: List[str]
    generated_by: str
    is_official: bool = False

class ModerationRequestCreateSchema(BaseModel):
    marks_entry_id: str
    requested_by: str
    reason: str
    proposed_marks: Optional[float] = None
    version: Optional[int] = None

class ModerationDecideSchema(BaseModel):
    decided_by: str
    decision: ModerationDecision
    decision_remarks: Optional[str] = None
    approved_marks: Optional[float] = None
    version: Optional[int] = None
    entry_version: Optional[int] = None

class LockMarksSchema(BaseModel):
    locked_by: str

class RecomputeResultsSchema(BaseModel):
    section_id: str
    class_id: str
    grade_scale_id: str
    student_ids: List[str]


# ── Response Schemas ──────────────────────────────────────────

class AssessmentComponentResponseSchema(BaseModel):
    id: str
    name: str
    max_marks: float
    pass_marks: float
    weightage_percent: Optional[float]
    is_mandatory: bool
    display_order: int
    model_config = {"from_attributes": True}

class AssessmentTemplateResponseSchema(BaseModel):
    id: str
    tenant_id: str
    name: str
    total_marks: float
    pass_marks: float
    description: Optional[str]
    components: List[AssessmentComponentResponseSchema] = []
    model_config = {"from_attributes": True}

class ExamSessionResponseSchema(BaseModel):
    id: str
    tenant_id: str
    campus_id: str
    academic_year: str
    term: str
    name: str
    session_type: ExamSessionType
    start_date: date
    end_date: date
    status: ExamSessionStatus
    ranking_policy: RankingPolicy
    grade_scale_id: Optional[str]
    result_published_at: Optional[datetime]
    model_config = {"from_attributes": True}

class SubjectExamResponseSchema(BaseModel):
    id: str
    tenant_id: str
    exam_session_id: str
    subject_id: str
    subject_name: str
    class_id: str
    section_id: str
    credit_hours: float
    credit_source: CreditSource
    is_mandatory: bool
    exam_date: Optional[date]
    duration_minutes: Optional[int]
    venue: Optional[str]
    model_config = {"from_attributes": True}

class MarksEntryResponseSchema(BaseModel):
    id: str
    student_id: str
    subject_exam_id: str
    component_marks: Optional[Dict[str, float]]
    total_marks_obtained: Optional[float]
    is_absent: bool
    is_exempted: bool
    entry_status: MarksEntryStatus
    entered_by: Optional[str]
    locked_at: Optional[datetime]
    model_config = {"from_attributes": True}

class StudentResultResponseSchema(BaseModel):
    id: str
    student_id: str
    exam_session_id: str
    class_id: str
    section_id: str
    result_version: int
    previous_result_id: Optional[str] = None
    percentage: Optional[float]
    grade: Optional[str]
    gpa: Optional[float]
    rank_in_section: Optional[int]
    failed_subject_count: Optional[int]
    result_status: Optional[StudentResultStatus]
    is_promoted: Optional[bool]
    is_detained: Optional[bool]
    remarks: Optional[str]
    subject_breakdown: Optional[List[Dict[str, Any]]]
    computed_at: Optional[datetime]
    model_config = {"from_attributes": True}

class ReportCardResponseSchema(BaseModel):
    id: str
    student_id: str
    exam_session_id: str
    version: int
    generated_from_result_version: int
    generated_at: datetime
    is_published: bool
    published_at: Optional[datetime]
    data_snapshot: Dict[str, Any]
    model_config = {"from_attributes": True}

class TranscriptResponseSchema(BaseModel):
    id: str
    student_id: str
    academic_year: str
    official_number: Optional[str]
    cumulative_gpa: Optional[float]
    cumulative_cgpa: Optional[float]
    is_official: bool
    issued_at: Optional[datetime]
    revoked_at: Optional[datetime]
    data_snapshot: Dict[str, Any]
    model_config = {"from_attributes": True}

class ModerationResponseSchema(BaseModel):
    id: str
    marks_entry_id: str
    requested_by: str
    reason: str
    original_marks: Optional[float]
    proposed_marks: Optional[float]
    decision: ModerationDecision
    decided_by: Optional[str]
    decided_at: Optional[datetime]
    model_config = {"from_attributes": True}

class ApprovalResponseSchema(BaseModel):
    id: str
    exam_session_id: str
    section_id: str
    submitted_by: str
    approval_status: ResultApprovalStatus
    hod_approved_at: Optional[datetime]
    principal_approved_at: Optional[datetime]
    model_config = {"from_attributes": True}

class AnalyticsResponseSchema(BaseModel):
    section_id: str
    student_count: int
    pass_count: Optional[int] = None
    fail_count: Optional[int] = None
    compartment_count: Optional[int] = None
    pass_percentage: Optional[float] = None
    average_percentage: Optional[float] = None
    highest_percentage: Optional[float] = None
    lowest_percentage: Optional[float] = None
    grade_histogram: Optional[Dict[str, int]] = None
    topper_list: Optional[List[Dict[str, Any]]] = None
