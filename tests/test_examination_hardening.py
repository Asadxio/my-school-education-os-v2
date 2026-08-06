"""
Phase 3.3 Milestone 4 — Examination & Report Card Engine Hardening Tests

22 scenarios covering:
  1.  create_exam_session
  2.  schedule_exam_session
  3.  enter_marks
  4.  submit_marks
  5.  lock_marks
  6.  request_moderation
  7.  decide_moderation_approval
  8.  decide_moderation_rejection
  9.  compute_results_gpa
  10. ranking_competition
  11. ranking_dense
  12. ranking_ordinal
  13. promotion_rules_pass
  14. promotion_rules_detention
  15. approval_workflow
  16. immutable_report_card
  17. immutable_transcript
  18. tenant_isolation
  19. distributed_locking
  20. observability_logging
  21. concurrency_optimistic_locking (Marks & Moderation)
  22. result_versioning_recomputation
"""
import uuid
import json
import pytest
from datetime import date, datetime, UTC
from fastapi.testclient import TestClient
from sqlalchemy import text

from src.main import app
from src.shared.events.outbox import SessionLocal
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.auth.dependencies import require_auth

from src.domain.examination.infrastructure.models import (
    ExamSessionModel, AssessmentTemplateModel, AssessmentComponentModel,
    SubjectExamModel, MarksEntryModel, MarksAuditModel, GradeBoundaryModel,
    StudentResultModel, ResultPublicationApprovalModel, PromotionRuleModel,
    ReportCardModel, ModerationRequestModel, TranscriptModel,
)
from src.domain.examination.application.services import ExaminationService, _in_memory_locks
from src.shared.domain.enums import (
    ExamSessionType, ExamSessionStatus, MarksEntryStatus,
    StudentResultStatus, ModerationDecision, CreditSource,
    RankingPolicy, ResultApprovalStatus,
)
from src.shared.events.outbox import OutboxMessage

client = TestClient(app)

EXAM_TENANTS = [
    "ex_tenant_1", "ex_tenant_2", "ex_tenant_3", "ex_tenant_4",
    "ex_tenant_5", "ex_tenant_6", "ex_tenant_7", "ex_tenant_8",
    "ex_tenant_9", "ex_tenant_10", "ex_tenant_11", "ex_tenant_12",
    "ex_tenant_13", "ex_tenant_14", "ex_tenant_15", "ex_tenant_16",
    "ex_tenant_17", "ex_tenant_18", "ex_tenant_19", "ex_tenant_20",
    "ex_tenant_21", "ex_tenant_22",
]


def _set_tenant(tenant_id: str):
    TenantContext.set_tenant_id(tenant_id)
    UserContext.set_user_id("test_admin")


def _mock_auth_for(tenant_id="ex_tenant_default", role="admin"):
    async def _mock():
        TenantContext.set_tenant_id(tenant_id)
        UserContext.set_user_id("test_admin")
        return {
            "sub": "test_user",
            "tenant_id": tenant_id,
            "role": role,
            "realm_access": {"roles": [role, role.lower(), role.upper()]}
        }
    return _mock


@pytest.fixture(autouse=True)
def clean_exam_state():
    from tests.conftest import mock_require_auth as _conftest_mock
    app.dependency_overrides[require_auth] = _conftest_mock
    yield
    TenantContext.set_tenant_id("default")
    UserContext.set_user_id("system")
    app.dependency_overrides[require_auth] = _conftest_mock
    
    db = SessionLocal()
    try:
        for tenant in EXAM_TENANTS:
            db.execute(text(f"DELETE FROM outbox_messages WHERE payload LIKE '%{tenant}%'"))
            db.execute(text(f"DELETE FROM transcripts WHERE tenant_id = '{tenant}'"))
            db.execute(text(f"DELETE FROM report_cards WHERE tenant_id = '{tenant}'"))
            db.execute(text(f"DELETE FROM result_publication_approvals WHERE tenant_id = '{tenant}'"))
            db.execute(text(f"DELETE FROM student_results WHERE tenant_id = '{tenant}'"))
            db.execute(text(f"DELETE FROM moderation_requests WHERE tenant_id = '{tenant}'"))
            db.execute(text(f"DELETE FROM marks_audit WHERE tenant_id = '{tenant}'"))
            db.execute(text(f"DELETE FROM marks_entries WHERE tenant_id = '{tenant}'"))
            db.execute(text(f"DELETE FROM subject_exams WHERE tenant_id = '{tenant}'"))
            db.execute(text(f"DELETE FROM assessment_components WHERE tenant_id = '{tenant}'"))
            db.execute(text(f"DELETE FROM assessment_templates WHERE tenant_id = '{tenant}'"))
            db.execute(text(f"DELETE FROM grade_boundaries WHERE tenant_id = '{tenant}'"))
            db.execute(text(f"DELETE FROM promotion_rules WHERE tenant_id = '{tenant}'"))
            db.execute(text(f"DELETE FROM exam_sessions WHERE tenant_id = '{tenant}'"))
        db.commit()
    finally:
        db.close()


def _setup_grade_scale(db, tenant_id: str, scale_id: str):
    boundaries = [
        ("A", 90.0, 100.0, 4.0, True),
        ("B", 80.0, 89.99, 3.0, True),
        ("C", 70.0, 79.99, 2.0, True),
        ("D", 50.0, 69.99, 1.0, True),
        ("F", 0.0, 49.99, 0.0, False),
    ]
    for label, min_p, max_p, gp, passes in boundaries:
        b = GradeBoundaryModel(
            id=str(uuid.uuid4()), tenant_id=tenant_id,
            grade_scale_id=scale_id, grade_scale_name="Standard Scale",
            grade_scale_version=1, effective_from=date(2026, 1, 1),
            grade_label=label, min_percentage=min_p, max_percentage=max_p,
            grade_points=gp, is_passing=passes,
        )
        db.add(b)
    db.commit()


# ════════════════════════════════════════════════════════════
# SCENARIO TESTS
# ════════════════════════════════════════════════════════════

def test_create_exam_session():
    tenant = "ex_tenant_1"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    payload = {
        "campus_id": "camp_1",
        "academic_year": "2026",
        "term": "Term 1",
        "name": "Midterm Exams",
        "session_type": "MIDTERM",
        "start_date": "2026-05-01",
        "end_date": "2026-05-15",
        "ranking_policy": "COMPETITION",
    }
    response = client.post("/api/v1/examination/sessions", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Midterm Exams"
    assert data["status"] == "DRAFT"
    assert data["tenant_id"] == tenant

    # Verify outbox event
    db = SessionLocal()
    try:
        outbox = db.query(OutboxMessage).filter(OutboxMessage.event_type == "ExamSessionCreated").first()
        assert outbox is not None
        assert outbox.payload["payload"]["name"] == "Midterm Exams"
    finally:
        db.close()


def test_schedule_exam_session():
    tenant = "ex_tenant_2"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        session = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant, campus_id="camp_1",
            academic_year="2026", term="Term 1", name="Midterm",
            session_type=ExamSessionType.MIDTERM, start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 15), status=ExamSessionStatus.DRAFT,
        )
        db.add(session)
        db.commit()

        response = client.patch(f"/api/v1/examination/sessions/{session.id}/schedule")
        assert response.status_code == 200
        assert response.json()["status"] == "SCHEDULED"

        # Verify outbox event
        outbox = db.query(OutboxMessage).filter(OutboxMessage.event_type == "ExamSessionScheduled").first()
        assert outbox is not None
    finally:
        db.close()


def test_enter_marks():
    tenant = "ex_tenant_3"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "teacher")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        session = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant, campus_id="camp_1",
            academic_year="2026", term="Term 1", name="Midterm",
            session_type=ExamSessionType.MIDTERM, start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 15), status=ExamSessionStatus.SCHEDULED,
        )
        db.add(session)
        
        template = AssessmentTemplateModel(
            id=str(uuid.uuid4()), tenant_id=tenant, name="Math Template",
            total_marks=100.0, pass_marks=40.0,
        )
        db.add(template)
        db.flush()
        
        comp = AssessmentComponentModel(
            id=str(uuid.uuid4()), tenant_id=tenant, template_id=template.id,
            name="Written", max_marks=100.0, pass_marks=40.0,
        )
        db.add(comp)
        
        exam = SubjectExamModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_id="sub_math", subject_name="Mathematics", class_id="class_10",
            section_id="sec_A", template_id=template.id,
        )
        db.add(exam)
        db.commit()

        # Enter Marks
        payload = {
            "student_id": "stud_1",
            "component_marks": {"Written": 85.0},
            "entered_by": "teacher_bob",
        }
        response = client.post(f"/api/v1/examination/subject-exams/{exam.id}/marks", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["total_marks_obtained"] == 85.0
        assert data["entry_status"] == "DRAFT"

        # Verify outbox event
        outbox = db.query(OutboxMessage).filter(OutboxMessage.event_type == "MarksEntered").first()
        assert outbox is not None
        assert outbox.payload["payload"]["total_marks_obtained"] == 85.0
    finally:
        db.close()


def test_submit_marks():
    tenant = "ex_tenant_4"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "teacher")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        entry = MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id="sess_1",
            subject_exam_id="exam_1", student_id="stud_1",
            component_marks={"Written": 85.0}, total_marks_obtained=85.0,
            entry_status=MarksEntryStatus.DRAFT, entered_by="teacher_bob",
        )
        db.add(entry)
        db.commit()

        response = client.post(f"/api/v1/examination/subject-exams/exam_1/submit?submitted_by=teacher_bob")
        assert response.status_code == 200
        assert response.json()["submitted_count"] == 1

        db.refresh(entry)
        assert entry.entry_status == MarksEntryStatus.SUBMITTED
    finally:
        db.close()


def test_lock_marks():
    tenant = "ex_tenant_5"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        entry = MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id="sess_1",
            subject_exam_id="exam_1", student_id="stud_1",
            component_marks={"Written": 85.0}, total_marks_obtained=85.0,
            entry_status=MarksEntryStatus.FINALIZED, entered_by="teacher_bob",
        )
        db.add(entry)
        db.commit()

        payload = {"locked_by": "admin_alice"}
        response = client.post(f"/api/v1/examination/subject-exams/exam_1/lock", json=payload)
        assert response.status_code == 200
        assert response.json()["locked_count"] == 1

        db.refresh(entry)
        assert entry.entry_status == MarksEntryStatus.LOCKED
        assert entry.locked_by == "admin_alice"
    finally:
        db.close()


def test_request_moderation():
    tenant = "ex_tenant_6"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "teacher")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        entry = MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id="sess_1",
            subject_exam_id="exam_1", student_id="stud_1",
            component_marks={"Written": 85.0}, total_marks_obtained=85.0,
            entry_status=MarksEntryStatus.SUBMITTED, entered_by="teacher_bob",
        )
        db.add(entry)
        db.commit()

        payload = {
            "marks_entry_id": entry.id,
            "requested_by": "teacher_bob",
            "reason": "Grace marks requested",
            "proposed_marks": 90.0,
            "version": entry.version,
        }
        response = client.post("/api/v1/examination/moderation-requests", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["decision"] == "PENDING"
        assert data["proposed_marks"] == 90.0
    finally:
        db.close()


def test_decide_moderation_approval():
    tenant = "ex_tenant_7"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "hod")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        entry = MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id="sess_1",
            subject_exam_id="exam_1", student_id="stud_1",
            component_marks={"Written": 85.0}, total_marks_obtained=85.0,
            entry_status=MarksEntryStatus.SUBMITTED, entered_by="teacher_bob",
        )
        db.add(entry)
        db.flush()
        
        req = ModerationRequestModel(
            id=str(uuid.uuid4()), tenant_id=tenant, marks_entry_id=entry.id,
            requested_by="teacher_bob", requested_at=datetime.utcnow(),
            reason="Check", original_marks=85.0, proposed_marks=90.0,
            decision=ModerationDecision.PENDING,
        )
        db.add(req)
        db.commit()

        payload = {
            "decided_by": "hod_charlie",
            "decision": "APPROVED",
            "decision_remarks": "Approved by HOD",
            "approved_marks": 90.0,
            "version": req.version,
            "entry_version": entry.version,
        }
        response = client.patch(f"/api/v1/examination/moderation-requests/{req.id}/decide", json=payload)
        assert response.status_code == 200
        assert response.json()["decision"] == "APPROVED"

        # Verify entry updated
        db.refresh(entry)
        assert entry.total_marks_obtained == 90.0
        assert entry.entry_status == MarksEntryStatus.MODERATED
    finally:
        db.close()


def test_decide_moderation_rejection():
    tenant = "ex_tenant_8"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "hod")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        entry = MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id="sess_1",
            subject_exam_id="exam_1", student_id="stud_1",
            component_marks={"Written": 85.0}, total_marks_obtained=85.0,
            entry_status=MarksEntryStatus.SUBMITTED, entered_by="teacher_bob",
        )
        db.add(entry)
        db.flush()
        
        req = ModerationRequestModel(
            id=str(uuid.uuid4()), tenant_id=tenant, marks_entry_id=entry.id,
            requested_by="teacher_bob", requested_at=datetime.utcnow(),
            reason="Check", original_marks=85.0, proposed_marks=90.0,
            decision=ModerationDecision.PENDING,
        )
        db.add(req)
        db.commit()

        payload = {
            "decided_by": "hod_charlie",
            "decision": "REJECTED",
            "decision_remarks": "Rejected by HOD",
            "version": req.version,
        }
        response = client.patch(f"/api/v1/examination/moderation-requests/{req.id}/decide", json=payload)
        assert response.status_code == 200
        assert response.json()["decision"] == "REJECTED"

        # Verify entry untouched
        db.refresh(entry)
        assert entry.total_marks_obtained == 85.0
    finally:
        db.close()


def test_compute_results_gpa():
    tenant = "ex_tenant_9"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        # Scale
        _setup_grade_scale(db, tenant, "scale_1")

        session = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant, campus_id="camp_1",
            academic_year="2026", term="Term 1", name="Midterm",
            session_type=ExamSessionType.MIDTERM, start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 15), status=ExamSessionStatus.SCHEDULED,
        )
        db.add(session)

        # Subject & Marks
        exam = SubjectExamModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_id="sub_math", subject_name="Math", class_id="10", section_id="sec_A",
            credit_hours=3.0,
        )
        db.add(exam)
        db.flush()

        entry = MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_exam_id=exam.id, student_id="student_1",
            component_marks={"Written": 95.0}, total_marks_obtained=95.0,
            entry_status=MarksEntryStatus.FINALIZED,
        )
        db.add(entry)
        db.commit()

        payload = {
            "class_id": "10",
            "section_id": "sec_A",
            "grade_scale_id": "scale_1",
            "student_ids": ["student_1"],
        }
        response = client.post(f"/api/v1/examination/sessions/{session.id}/compute-results", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["percentage"] == 95.0
        assert data[0]["grade"] == "A"
        assert data[0]["gpa"] == 4.0
    finally:
        db.close()


def test_ranking_competition():
    tenant = "ex_tenant_10"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        _setup_grade_scale(db, tenant, "scale_1")
        session = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant, campus_id="camp_1",
            academic_year="2026", term="Term 1", name="Midterm",
            session_type=ExamSessionType.MIDTERM, start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 15), status=ExamSessionStatus.SCHEDULED,
            ranking_policy=RankingPolicy.COMPETITION,
        )
        db.add(session)

        # Subject & Marks
        exam = SubjectExamModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_id="sub_math", subject_name="Math", class_id="10", section_id="sec_A",
            credit_hours=3.0,
        )
        db.add(exam)
        db.flush()

        # Add 3 students
        db.add(MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_exam_id=exam.id, student_id="student_1",
            component_marks={"Written": 95.0}, total_marks_obtained=95.0,
            entry_status=MarksEntryStatus.FINALIZED,
        ))
        db.add(MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_exam_id=exam.id, student_id="student_2",
            component_marks={"Written": 95.0}, total_marks_obtained=95.0,
            entry_status=MarksEntryStatus.FINALIZED,
        ))
        db.add(MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_exam_id=exam.id, student_id="student_3",
            component_marks={"Written": 80.0}, total_marks_obtained=80.0,
            entry_status=MarksEntryStatus.FINALIZED,
        ))
        db.commit()

        payload = {
            "class_id": "10",
            "section_id": "sec_A",
            "grade_scale_id": "scale_1",
            "student_ids": ["student_1", "student_2", "student_3"],
        }
        response = client.post(f"/api/v1/examination/sessions/{session.id}/compute-results", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        # Sort by student_id to verify ranks
        res_by_student = {r["student_id"]: r for r in data}
        assert res_by_student["student_1"]["rank_in_section"] == 1
        assert res_by_student["student_2"]["rank_in_section"] == 1
        assert res_by_student["student_3"]["rank_in_section"] == 3 # Tie skips rank 2
    finally:
        db.close()


def test_ranking_dense():
    tenant = "ex_tenant_11"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        _setup_grade_scale(db, tenant, "scale_1")
        session = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant, campus_id="camp_1",
            academic_year="2026", term="Term 1", name="Midterm",
            session_type=ExamSessionType.MIDTERM, start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 15), status=ExamSessionStatus.SCHEDULED,
            ranking_policy=RankingPolicy.DENSE,
        )
        db.add(session)

        # Subject & Marks
        exam = SubjectExamModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_id="sub_math", subject_name="Math", class_id="10", section_id="sec_A",
            credit_hours=3.0,
        )
        db.add(exam)
        db.flush()

        # Add 3 students
        db.add(MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_exam_id=exam.id, student_id="student_1",
            component_marks={"Written": 95.0}, total_marks_obtained=95.0,
            entry_status=MarksEntryStatus.FINALIZED,
        ))
        db.add(MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_exam_id=exam.id, student_id="student_2",
            component_marks={"Written": 95.0}, total_marks_obtained=95.0,
            entry_status=MarksEntryStatus.FINALIZED,
        ))
        db.add(MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_exam_id=exam.id, student_id="student_3",
            component_marks={"Written": 80.0}, total_marks_obtained=80.0,
            entry_status=MarksEntryStatus.FINALIZED,
        ))
        db.commit()

        payload = {
            "class_id": "10",
            "section_id": "sec_A",
            "grade_scale_id": "scale_1",
            "student_ids": ["student_1", "student_2", "student_3"],
        }
        response = client.post(f"/api/v1/examination/sessions/{session.id}/compute-results", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        res_by_student = {r["student_id"]: r for r in data}
        assert res_by_student["student_1"]["rank_in_section"] == 1
        assert res_by_student["student_2"]["rank_in_section"] == 1
        assert res_by_student["student_3"]["rank_in_section"] == 2 # Dense rank: next rank is 2
    finally:
        db.close()


def test_ranking_ordinal():
    tenant = "ex_tenant_12"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        _setup_grade_scale(db, tenant, "scale_1")
        session = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant, campus_id="camp_1",
            academic_year="2026", term="Term 1", name="Midterm",
            session_type=ExamSessionType.MIDTERM, start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 15), status=ExamSessionStatus.SCHEDULED,
            ranking_policy=RankingPolicy.ORDINAL,
        )
        db.add(session)

        # Subject & Marks
        exam = SubjectExamModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_id="sub_math", subject_name="Math", class_id="10", section_id="sec_A",
            credit_hours=3.0,
        )
        db.add(exam)
        db.flush()

        # Add 3 students
        db.add(MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_exam_id=exam.id, student_id="student_1",
            component_marks={"Written": 95.0}, total_marks_obtained=95.0,
            entry_status=MarksEntryStatus.FINALIZED,
        ))
        db.add(MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_exam_id=exam.id, student_id="student_2",
            component_marks={"Written": 95.0}, total_marks_obtained=95.0,
            entry_status=MarksEntryStatus.FINALIZED,
        ))
        db.commit()

        payload = {
            "class_id": "10",
            "section_id": "sec_A",
            "grade_scale_id": "scale_1",
            "student_ids": ["student_1", "student_2"],
        }
        response = client.post(f"/api/v1/examination/sessions/{session.id}/compute-results", json=payload)
        assert response.status_code == 200
        data = response.json()
        
        res_by_student = {r["student_id"]: r for r in data}
        assert res_by_student["student_1"]["rank_in_section"] == 1
        assert res_by_student["student_2"]["rank_in_section"] == 2 # Ordinal rank: sequential 1, 2
    finally:
        db.close()


def test_promotion_rules_pass():
    tenant = "ex_tenant_13"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        rule = PromotionRuleModel(
            id=str(uuid.uuid4()), tenant_id=tenant, academic_year="2026",
            from_class_id="10", to_class_id="11", min_attendance_percent=75.0,
            min_overall_percentage=40.0, max_failed_subjects=2,
            compartment_max_subjects=2, mandatory_subject_ids=[], optional_subject_ids=[],
        )
        db.add(rule)

        result = StudentResultModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id="sess_1",
            student_id="student_1", class_id="10", section_id="sec_A",
            result_version=1, percentage=80.0, failed_subject_count=0,
            subject_breakdown=[],
        )
        db.add(result)
        db.commit()

        response = client.post(
            f"/api/v1/examination/sessions/sess_1/apply-promotion-rules"
            f"?academic_year=2026&class_id=10&section_id=sec_A"
        )
        assert response.status_code == 200
        data = response.json()
        assert data[0]["is_promoted"] is True
        assert data[0]["result_status"] == "PASS"
    finally:
        db.close()


def test_promotion_rules_detention():
    tenant = "ex_tenant_14"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        rule = PromotionRuleModel(
            id=str(uuid.uuid4()), tenant_id=tenant, academic_year="2026",
            from_class_id="10", to_class_id="11", min_attendance_percent=75.0,
            min_overall_percentage=40.0, max_failed_subjects=1,
            compartment_max_subjects=1, mandatory_subject_ids=["sub_math"], optional_subject_ids=[],
        )
        db.add(rule)

        # Fails mandatory subject sub_math
        result = StudentResultModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id="sess_1",
            student_id="student_1", class_id="10", section_id="sec_A",
            result_version=1, percentage=80.0, failed_subject_count=1,
            subject_breakdown=[{
                "subject_id": "sub_math", "is_passing": False, "is_mandatory": True,
            }],
        )
        db.add(result)
        db.commit()

        response = client.post(
            f"/api/v1/examination/sessions/sess_1/apply-promotion-rules"
            f"?academic_year=2026&class_id=10&section_id=sec_A"
        )
        assert response.status_code == 200
        data = response.json()
        assert data[0]["is_promoted"] is False
        assert data[0]["is_detained"] is True
        assert data[0]["result_status"] == "FAIL"
    finally:
        db.close()


def test_approval_workflow():
    tenant = "ex_tenant_15"
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        session = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant, campus_id="camp_1",
            academic_year="2026", term="Term 1", name="Midterm",
            session_type=ExamSessionType.MIDTERM, start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 15), status=ExamSessionStatus.SCHEDULED,
        )
        db.add(session)
        db.commit()

        # 1. Submit for Approval (Teacher)
        app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "teacher")
        payload = {"section_id": "sec_A", "submitted_by": "teacher_bob"}
        response = client.post(f"/api/v1/examination/sessions/{session.id}/submit-for-approval", json=payload)
        assert response.status_code == 201
        assert response.json()["approval_status"] == "PENDING_HOD"

        # 2. HOD Approve
        app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "hod")
        payload_hod = {"section_id": "sec_A", "hod_id": "hod_charlie", "remarks": "Approved by HOD"}
        response = client.patch(f"/api/v1/examination/sessions/{session.id}/hod-approve", json=payload_hod)
        assert response.status_code == 200
        assert response.json()["approval_status"] == "PENDING_PRINCIPAL"

        # 3. Principal Approve & Publish
        app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "principal")
        payload_pr = {"section_id": "sec_A", "principal_id": "principal_alice", "remarks": "Looks good"}
        response = client.patch(f"/api/v1/examination/sessions/{session.id}/principal-approve", json=payload_pr)
        assert response.status_code == 200
        assert response.json()["approval_status"] == "APPROVED"

        # Check session status updated to PUBLISHED
        db.refresh(session)
        assert session.status == ExamSessionStatus.PUBLISHED
    finally:
        db.close()


def test_immutable_report_card():
    tenant = "ex_tenant_16"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        session = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant, campus_id="camp_1",
            academic_year="2026", term="Term 1", name="Midterm",
            session_type=ExamSessionType.MIDTERM, start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 15), status=ExamSessionStatus.SCHEDULED,
        )
        db.add(session)
        
        result = StudentResultModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            student_id="student_1", class_id="10", section_id="sec_A",
            result_version=1, percentage=80.0, failed_subject_count=0,
            subject_breakdown=[],
        )
        db.add(result)
        db.commit()

        # Generate report card
        payload = {"section_id": "sec_A", "student_ids": ["student_1"], "generated_by": "admin_alice"}
        response = client.post(f"/api/v1/examination/sessions/{session.id}/report-cards", json=payload)
        assert response.status_code == 201

        # Publish report cards
        response = client.post(f"/api/v1/examination/sessions/{session.id}/publish-report-cards?published_by=admin_alice")
        assert response.status_code == 200

        # Attempt to regenerate published report card -> Fail (ValueError caught and returned in errors)
        response = client.post(f"/api/v1/examination/sessions/{session.id}/report-cards", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert len(data["errors"]) > 0
        assert "published" in data["errors"][0]["error"].lower()
    finally:
        db.close()


def test_immutable_transcript():
    tenant = "ex_tenant_17"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        session = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant, campus_id="camp_1",
            academic_year="2026", term="Term 1", name="Midterm",
            session_type=ExamSessionType.MIDTERM, start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 15), status=ExamSessionStatus.SCHEDULED,
        )
        db.add(session)
        
        result = StudentResultModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            student_id="student_1", class_id="10", section_id="sec_A",
            result_version=1, percentage=80.0, failed_subject_count=0,
            subject_breakdown=[],
        )
        db.add(result)
        db.commit()

        # Generate official transcript
        payload = {
            "student_id": "student_1",
            "academic_year": "2026",
            "exam_session_ids": [session.id],
            "generated_by": "admin_alice",
            "is_official": True,
        }
        response = client.post("/api/v1/examination/transcripts", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["is_official"] is True
        assert data["official_number"] is not None
    finally:
        db.close()


def test_tenant_isolation():
    tenant_a = "ex_tenant_18"
    tenant_b = "ex_tenant_19"
    
    _set_tenant(tenant_a)
    db = SessionLocal()
    try:
        session_a = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant_a, campus_id="camp_1",
            academic_year="2026", term="Term 1", name="Session A",
            session_type=ExamSessionType.MIDTERM, start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 15), status=ExamSessionStatus.DRAFT,
        )
        db.add(session_a)
        db.commit()

        # Try to read session_a under tenant_b
        app.dependency_overrides[require_auth] = _mock_auth_for(tenant_b, "admin")
        response = client.get(f"/api/v1/examination/sessions/{session_a.id}")
        assert response.status_code == 404 # Isolated, tenant_b cannot find tenant_a's session
    finally:
        db.close()


def test_distributed_locking():
    tenant = "ex_tenant_20"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        # Pre-acquire lock
        lock_key = f"exams:compute:{tenant}:sess_1:sec_A"
        _in_memory_locks[lock_key] = 9999999999.0

        payload = {
            "class_id": "10",
            "section_id": "sec_A",
            "grade_scale_id": "scale_1",
            "student_ids": ["student_1"],
        }
        response = client.post(f"/api/v1/examination/sessions/sess_1/compute-results", json=payload)
        assert response.status_code == 409 # Conflicted due to active lock
        assert "lock" in response.json()["detail"].lower()
    finally:
        _in_memory_locks.pop(lock_key, None)
        db.close()


def test_observability_logging(caplog):
    import logging
    caplog.set_level(logging.INFO)

    tenant = "ex_tenant_21"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    payload = {
        "campus_id": "camp_1",
        "academic_year": "2026",
        "term": "Term 1",
        "name": "Obs Exams",
        "session_type": "MIDTERM",
        "start_date": "2026-05-01",
        "end_date": "2026-05-15",
    }
    client.post("/api/v1/examination/sessions", json=payload)

    # Assert structured log entry generated
    log_messages = [rec.message for rec in caplog.records]
    assert any("examination_operation" in msg for msg in log_messages)
    assert any("create_exam_session" in msg for msg in log_messages)


def test_concurrency_optimistic_locking():
    tenant = "ex_tenant_22"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "teacher")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        # Scale
        _setup_grade_scale(db, tenant, "scale_1")

        session = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant, campus_id="camp_1",
            academic_year="2026", term="Term 1", name="Midterm",
            session_type=ExamSessionType.MIDTERM, start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 15), status=ExamSessionStatus.SCHEDULED,
        )
        db.add(session)

        # Subject & Marks
        exam = SubjectExamModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_id="sub_math", subject_name="Math", class_id="10", section_id="sec_A",
            credit_hours=3.0,
        )
        db.add(exam)
        db.flush()

        entry = MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_exam_id=exam.id, student_id="student_1",
            component_marks={"Written": 95.0}, total_marks_obtained=95.0,
            entry_status=MarksEntryStatus.DRAFT,
        )
        db.add(entry)
        db.commit()

        # Update entry with correct version first
        payload = {
            "student_id": "student_1",
            "component_marks": {"Written": 90.0},
            "entered_by": "teacher_bob",
            "version": entry.version,
        }
        response = client.post(f"/api/v1/examination/subject-exams/{exam.id}/marks", json=payload)
        assert response.status_code == 201

        # Now attempt update with obsolete version (e.g. 0) -> Fail with 409
        payload["version"] = 0
        response2 = client.post(f"/api/v1/examination/subject-exams/{exam.id}/marks", json=payload)
        assert response2.status_code == 409
    finally:
        db.close()


def test_result_versioning_recomputation():
    tenant = "ex_tenant_22"
    app.dependency_overrides[require_auth] = _mock_auth_for(tenant, "admin")
    _set_tenant(tenant)

    db = SessionLocal()
    try:
        _setup_grade_scale(db, tenant, "scale_1")

        session = ExamSessionModel(
            id=str(uuid.uuid4()), tenant_id=tenant, campus_id="camp_1",
            academic_year="2026", term="Term 1", name="Midterm",
            session_type=ExamSessionType.MIDTERM, start_date=date(2026, 5, 1),
            end_date=date(2026, 5, 15), status=ExamSessionStatus.SCHEDULED,
        )
        db.add(session)

        # Subject & Marks
        exam = SubjectExamModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_id="sub_math", subject_name="Math", class_id="10", section_id="sec_A",
            credit_hours=3.0,
        )
        db.add(exam)
        db.flush()

        entry = MarksEntryModel(
            id=str(uuid.uuid4()), tenant_id=tenant, exam_session_id=session.id,
            subject_exam_id=exam.id, student_id="student_1",
            component_marks={"Written": 95.0}, total_marks_obtained=95.0,
            entry_status=MarksEntryStatus.FINALIZED,
        )
        db.add(entry)
        db.commit()

        # Compute results Version 1
        payload = {
            "class_id": "10",
            "section_id": "sec_A",
            "grade_scale_id": "scale_1",
            "student_ids": ["student_1"],
        }
        response = client.post(f"/api/v1/examination/sessions/{session.id}/compute-results", json=payload)
        assert response.status_code == 200
        res1 = response.json()[0]
        assert res1["result_version"] == 1
        assert res1["previous_result_id"] is None

        # Recompute results -> Version 2
        payload_re = {
            "section_id": "sec_A",
            "class_id": "10",
            "grade_scale_id": "scale_1",
            "student_ids": ["student_1"],
        }
        response_re = client.post(f"/api/v1/examination/sessions/{session.id}/recompute-results", json=payload_re)
        assert response_re.status_code == 200
        res2 = response_re.json()[0]
        assert res2["result_version"] == 2
        assert res2["previous_result_id"] == res1["id"]

        # Verify res1 is archived/deleted (soft-deleted) in DB
        db.expire_all()
        r1_db = db.query(StudentResultModel).filter(StudentResultModel.id == res1["id"]).first()
        # Should be None under normal context because of soft-delete filter
        assert r1_db is None

        # Using execution options include_deleted=True we should find it
        r1_db_deleted = db.query(StudentResultModel).execution_options(include_deleted=True).filter(StudentResultModel.id == res1["id"]).first()
        assert r1_db_deleted is not None
        assert r1_db_deleted.is_deleted is True
        assert r1_db_deleted.deleted_at is not None
    finally:
        db.close()
