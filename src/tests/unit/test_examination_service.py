import pytest
from datetime import date, datetime, timedelta
from src.domain.examination.application.services import ExaminationService
from src.shared.domain.enums import (
    ExamSessionType, ExamSessionStatus, MarksEntryStatus,
    StudentResultStatus, ModerationDecision, CreditSource,
    RankingPolicy, ResultApprovalStatus,
)
from src.shared.auth.tenant import TenantContext


TENANT_ID = "tenant_test"
CAMPUS_ID = "campus_01"


@pytest.fixture(autouse=True)
def set_tenant_context():
    """Set TenantContext for every unit test so the global ORM filtering criteria
    scopes queries to the correct tenant."""
    token = TenantContext.set_tenant_id(TENANT_ID)
    yield
    TenantContext.reset_tenant_id(token)


def test_exam_session_and_marks_entry_workflow(db_session):
    service = ExaminationService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    # 1. Create Exam Session
    session = service.create_exam_session(
        tenant_id=tenant_id, campus_id=campus_id,
        academic_year="2026-2027", term="TERM-1", name="Mid-Term 2026",
        session_type=ExamSessionType.MIDTERM,
        start_date=date(2026, 10, 1), end_date=date(2026, 10, 15),
    )
    assert session.id is not None
    assert session.status == ExamSessionStatus.DRAFT

    # Schedule session
    scheduled = service.schedule_exam_session(session.id, tenant_id)
    assert scheduled.status == ExamSessionStatus.SCHEDULED

    # 2. Create Assessment Template with normalized components
    template = service.create_assessment_template(
        tenant_id=tenant_id, name="Standard 100", total_marks=100.0, pass_marks=35.0,
        components=[
            {"name": "Theory", "max_marks": 70.0, "pass_marks": 25.0, "weightage_percent": 70.0, "display_order": 1},
            {"name": "Practical", "max_marks": 30.0, "pass_marks": 10.0, "weightage_percent": 30.0, "display_order": 2},
        ],
    )
    assert template.id is not None
    assert len(template.components) == 2

    # 3. Add Subject Exam
    subject_exam = service.add_subject_exam(
        tenant_id=tenant_id, exam_session_id=session.id,
        subject_id="SUB-MATH", subject_name="Mathematics",
        class_id="CLS-10", section_id="SEC-10A",
        credit_hours=4.0, credit_source=CreditSource.MANUAL,
        template_id=template.id, is_mandatory=True,
    )
    assert subject_exam.id is not None
    assert subject_exam.credit_hours == 4.0

    # 4. Enter Marks for Student 1
    m1 = service.enter_marks(
        tenant_id=tenant_id, subject_exam_id=subject_exam.id,
        student_id="STU-001", component_marks={"Theory": 55.0, "Practical": 25.0},
        entered_by="TCH-MATH",
    )
    assert m1.id is not None
    assert m1.total_marks_obtained == 80.0
    assert m1.entry_status == MarksEntryStatus.DRAFT

    # Enter Marks for Student 2 (Absent)
    m2 = service.enter_marks(
        tenant_id=tenant_id, subject_exam_id=subject_exam.id,
        student_id="STU-002", component_marks={},
        entered_by="TCH-MATH", is_absent=True,
    )
    assert m2.is_absent is True
    assert m2.total_marks_obtained is None

    # 5. Submit Marks
    count = service.submit_marks(tenant_id, subject_exam.id, "TCH-MATH")
    assert count == 2

    m1_updated = service.marks_repo.get_entry_by_id(m1.id, tenant_id)
    assert m1_updated.entry_status == MarksEntryStatus.SUBMITTED

    # Manually transition status to FINALIZED to test locking
    m1_updated.entry_status = MarksEntryStatus.FINALIZED
    db_session.commit()

    # 6. Lock Marks
    locked_count = service.lock_marks(tenant_id, subject_exam.id, "ADMIN-01")
    assert locked_count == 1

    m1_locked = service.marks_repo.get_entry_by_id(m1.id, tenant_id)
    assert m1_locked.entry_status == MarksEntryStatus.LOCKED

    # Attempt to edit locked marks must fail
    with pytest.raises(ValueError, match="Cannot edit LOCKED marks entry"):
        service.enter_marks(
            tenant_id=tenant_id, subject_exam_id=subject_exam.id,
            student_id="STU-001", component_marks={"Theory": 60.0},
            entered_by="TCH-MATH",
        )


def test_gpa_grading_promotion_and_rank_computation(db_session):
    service = ExaminationService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    # 1. Configure Grade Scale & Boundaries
    scale_id = "SCALE-4.0"
    service.configure_grade_boundary(
        tenant_id=tenant_id, grade_scale_id=scale_id, grade_scale_name="Standard 4.0 Scale",
        grade_scale_version=1, effective_from=date(2026, 1, 1),
        grade_label="A+", min_percentage=90.0, max_percentage=100.0, grade_points=4.0, is_passing=True,
    )
    service.configure_grade_boundary(
        tenant_id=tenant_id, grade_scale_id=scale_id, grade_scale_name="Standard 4.0 Scale",
        grade_scale_version=1, effective_from=date(2026, 1, 1),
        grade_label="A", min_percentage=80.0, max_percentage=89.99, grade_points=3.5, is_passing=True,
    )
    service.configure_grade_boundary(
        tenant_id=tenant_id, grade_scale_id=scale_id, grade_scale_name="Standard 4.0 Scale",
        grade_scale_version=1, effective_from=date(2026, 1, 1),
        grade_label="B", min_percentage=60.0, max_percentage=79.99, grade_points=3.0, is_passing=True,
    )
    service.configure_grade_boundary(
        tenant_id=tenant_id, grade_scale_id=scale_id, grade_scale_name="Standard 4.0 Scale",
        grade_scale_version=1, effective_from=date(2026, 1, 1),
        grade_label="C", min_percentage=35.0, max_percentage=59.99, grade_points=2.0, is_passing=True,
    )
    service.configure_grade_boundary(
        tenant_id=tenant_id, grade_scale_id=scale_id, grade_scale_name="Standard 4.0 Scale",
        grade_scale_version=1, effective_from=date(2026, 1, 1),
        grade_label="F", min_percentage=0.0, max_percentage=34.99, grade_points=0.0, is_passing=False,
    )

    # 2. Configure Promotion Rule
    service.configure_promotion_rule(
        tenant_id=tenant_id, academic_year="2026-2027", from_class_id="CLS-10", to_class_id="CLS-11",
        min_attendance_percent=75.0, min_overall_percentage=35.0, max_failed_subjects=2,
        compartment_max_subjects=2, mandatory_subject_ids=["SUB-MATH"],
    )

    # 3. Create Session & Subject Exams
    session = service.create_exam_session(
        tenant_id=tenant_id, campus_id=campus_id, academic_year="2026-2027",
        term="TERM-1", name="Annual Exam 2026", session_type=ExamSessionType.ANNUAL,
        start_date=date(2026, 11, 1), end_date=date(2026, 11, 20),
        ranking_policy=RankingPolicy.COMPETITION, grade_scale_id=scale_id,
    )

    se_math = service.add_subject_exam(
        tenant_id=tenant_id, exam_session_id=session.id, subject_id="SUB-MATH",
        subject_name="Mathematics", class_id="CLS-10", section_id="SEC-10A",
        credit_hours=4.0, is_mandatory=True,
    )
    se_sci = service.add_subject_exam(
        tenant_id=tenant_id, exam_session_id=session.id, subject_id="SUB-SCI",
        subject_name="Science", class_id="CLS-10", section_id="SEC-10A",
        credit_hours=3.0, is_mandatory=False,
    )

    # Enter marks for STU-A (Top performer: Math 95, Sci 92)
    service.enter_marks(tenant_id, se_math.id, "STU-A", {"main": 95.0}, "TCH-1")
    service.enter_marks(tenant_id, se_sci.id, "STU-A", {"main": 92.0}, "TCH-1")

    # Enter marks for STU-B (Mid performer: Math 70, Sci 65)
    service.enter_marks(tenant_id, se_math.id, "STU-B", {"main": 70.0}, "TCH-1")
    service.enter_marks(tenant_id, se_sci.id, "STU-B", {"main": 65.0}, "TCH-1")

    # Enter marks for STU-C (Compartment: Math 40, Sci 20 -> Fail Sci)
    service.enter_marks(tenant_id, se_math.id, "STU-C", {"main": 40.0}, "TCH-1")
    service.enter_marks(tenant_id, se_sci.id, "STU-C", {"main": 20.0}, "TCH-1")

    # 4. Compute Section Results
    results = service.compute_section_results(
        tenant_id=tenant_id, exam_session_id=session.id,
        class_id="CLS-10", section_id="SEC-10A",
        grade_scale_id=scale_id, student_ids=["STU-A", "STU-B", "STU-C"],
    )
    assert len(results) == 3

    r_a = next(r for r in results if r.student_id == "STU-A")
    assert r_a.percentage == 93.5
    assert r_a.grade == "A+"
    assert r_a.gpa == 4.0
    assert r_a.rank_in_section == 1

    r_b = next(r for r in results if r.student_id == "STU-B")
    assert r_b.rank_in_section == 2

    # 5. Apply Promotion Rules
    promoted_results = service.apply_promotion_rules(
        tenant_id=tenant_id, exam_session_id=session.id,
        academic_year="2026-2027", class_id="CLS-10", section_id="SEC-10A",
    )
    pr_a = next(r for r in promoted_results if r.student_id == "STU-A")
    assert pr_a.is_promoted is True
    assert pr_a.result_status == StudentResultStatus.PASS

    pr_c = next(r for r in promoted_results if r.student_id == "STU-C")
    assert pr_c.result_status == StudentResultStatus.COMPARTMENT
    assert pr_c.is_promoted is False

    # 6. Analytics
    analytics = service.get_rank_analytics(tenant_id, session.id, "SEC-10A")
    assert analytics["student_count"] == 3
    assert analytics["highest_percentage"] == 93.5
    assert len(analytics["topper_list"]) == 3


def test_report_card_approval_and_transcript_generation(db_session):
    service = ExaminationService(db_session)
    tenant_id = TENANT_ID
    campus_id = CAMPUS_ID

    scale_id = "SCALE-STD"
    service.configure_grade_boundary(
        tenant_id=tenant_id, grade_scale_id=scale_id, grade_scale_name="Standard",
        grade_scale_version=1, effective_from=date(2026, 1, 1),
        grade_label="Pass", min_percentage=35.0, max_percentage=100.0, grade_points=3.0, is_passing=True,
    )

    session = service.create_exam_session(
        tenant_id=tenant_id, campus_id=campus_id, academic_year="2026-2027",
        term="TERM-1", name="Term 1 Final", session_type=ExamSessionType.FINAL,
        start_date=date(2026, 12, 1), end_date=date(2026, 12, 15),
        grade_scale_id=scale_id,
    )

    se = service.add_subject_exam(
        tenant_id=tenant_id, exam_session_id=session.id, subject_id="SUB-ENG",
        subject_name="English", class_id="CLS-9", section_id="SEC-9A", credit_hours=3.0,
    )

    # Enter & Submit Marks
    m = service.enter_marks(tenant_id, se.id, "STU-100", {"written": 75.0}, "TCH-ENG")
    service.submit_marks(tenant_id, se.id, "TCH-ENG")

    # Compute result
    service.compute_section_results(tenant_id, session.id, "CLS-9", "SEC-9A", scale_id, ["STU-100"])

    # 1. Moderation Workflow
    mod_req = service.request_moderation(
        tenant_id=tenant_id, marks_entry_id=m.id, requested_by="TCH-ENG",
        reason="Writing section re-evaluation", proposed_marks=80.0,
    )
    assert mod_req.decision == ModerationDecision.PENDING

    # HOD approves moderation -> updates total marks
    decided = service.decide_moderation(
        tenant_id=tenant_id, moderation_request_id=mod_req.id, decided_by="HOD-ENG",
        decision=ModerationDecision.APPROVED, decision_remarks="Approved +5 marks",
        approved_marks=80.0,
    )
    assert decided.decision == ModerationDecision.APPROVED

    # Recompute result after moderation
    service.recompute_results(tenant_id, session.id, "SEC-9A", "CLS-9", scale_id, ["STU-100"])

    # 2. Result Publication Approval Workflow (Teacher -> HOD -> Principal)
    appr = service.submit_for_approval(tenant_id, session.id, "SEC-9A", "TCH-ENG")
    assert appr.approval_status == ResultApprovalStatus.PENDING_HOD

    appr_hod = service.hod_approve(tenant_id, session.id, "SEC-9A", "HOD-ENG", "Looks good")
    assert appr_hod.approval_status == ResultApprovalStatus.PENDING_PRINCIPAL

    appr_p = service.principal_approve_and_publish(tenant_id, session.id, "SEC-9A", "PRIN-01", "Final approval")
    assert appr_p.approval_status == ResultApprovalStatus.APPROVED

    published_session = service.session_repo.get_by_id(session.id, tenant_id)
    assert published_session.status == ExamSessionStatus.PUBLISHED

    # 3. Report Card Generation & Publishing
    card = service.generate_report_card(tenant_id, session.id, "STU-100", "ADMIN-01")
    assert card.id is not None
    assert card.version == 1
    assert card.data_snapshot["student_id"] == "STU-100"
    assert card.is_published is False

    pub_count = service.publish_report_cards(tenant_id, session.id, "ADMIN-01")
    assert pub_count == 1

    # 4. Cumulative Transcript Generation
    trn = service.generate_transcript(
        tenant_id=tenant_id, student_id="STU-100", academic_year="2026-2027",
        exam_session_ids=[session.id], generated_by="REGISTRAR", is_official=True,
    )
    assert trn.id is not None
    assert trn.official_number is not None
    assert trn.official_number.startswith("TRN-2026-")
    assert trn.is_official is True
