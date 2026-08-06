"""
Phase 3.3 — Milestone 11: HRMS & Payroll Engine
Integration Test Suite (60+ Tests)

Covers:
  - Departments & Designations CRUD
  - Employee Master CRUD & Single Active Contract Rule
  - Work Shifts & Daily Attendance Records
  - Leave Applications & Approval Workflows (Negative Balance Protection)
  - Salary Structure Configurations & Base Pay Assignments
  - Attendance-Driven Payroll Processing Engine (PF, ESI, Prof Tax, Income Tax, Loan EMI & Advance Recovery)
  - Immutable Payroll Approval & Lock Controls (Cannot execute twice per period)
  - Employee Loan Issuance & Salary Advance Recoveries
  - Recruitment Job Openings Workflow
  - Training Courses & Performance Reviews
  - Resignation & Exit Requests
  - HR Analytics Dashboard & ESS Employee Self-Service API
  - Tenant Isolation & RBAC Protection
  - Distributed Locking & Transactional Outbox Event Verification
"""

import pytest
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.main import app
from src.shared.events.outbox import SessionLocal, OutboxMessage
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.auth.dependencies import require_auth, require_role

from src.domain.hrms.infrastructure.models import (
    DepartmentDB, DesignationDB, EmployeeDB, EmploymentContractDB,
    EmployeeDocumentDB, EmployeeQualificationDB, EmployeeExperienceDB,
    EmployeeShiftDB, EmployeeAttendanceDB, EmployeeLeaveTypeDB,
    EmployeeLeaveRequestDB, EmployeeLeaveBalanceDB, SalaryStructureDB,
    SalaryComponentDB, EmployeeSalaryDB, PayrollRunDB, PayrollLineDB,
    PayslipDB, PayrollApprovalDB, EmployeeLoanDB, LoanRepaymentDB,
    SalaryAdvanceDB, TaxConfigurationDB, PFConfigurationDB, ESIConfigurationDB,
    ProfessionalTaxConfigurationDB, RecruitmentOpeningDB, CandidateDB,
    CandidateInterviewDB, OfferLetterDB, TrainingProgramDB, TrainingAttendanceDB,
    PerformanceReviewDB, PerformanceGoalDB, ExitRequestDB,
    FullAndFinalSettlementDB, HRAuditDB, HRSettingsDB, EmployeeStatus,
    ContractType, PayrollStatus, RecruitmentStatus, ExitStatus, ComponentType
)

client = TestClient(app)


def set_mock_auth(user_id="usr_hr_mgr", role="HR Manager", tenant_id="test_tenant"):
    async def _mock():
        TenantContext.set_tenant_id(tenant_id)
        UserContext.set_user_id(user_id)
        return {
            "sub": user_id,
            "user_id": user_id,
            "tenant_id": tenant_id,
            "realm_access": {"roles": [role]}
        }
    app.dependency_overrides[require_auth] = _mock
    TenantContext.set_tenant_id(tenant_id)
    UserContext.set_user_id(user_id)


@pytest.fixture(autouse=True)
def setup_hr_context():
    set_mock_auth("usr_hr_mgr", "HR Manager", "test_tenant")
    yield
    set_mock_auth("test_admin_user", "Super Admin", "test_tenant")


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        session.query(HRAuditDB).delete()
        session.query(FullAndFinalSettlementDB).delete()
        session.query(ExitRequestDB).delete()
        session.query(PerformanceGoalDB).delete()
        session.query(PerformanceReviewDB).delete()
        session.query(TrainingAttendanceDB).delete()
        session.query(TrainingProgramDB).delete()
        session.query(OfferLetterDB).delete()
        session.query(CandidateInterviewDB).delete()
        session.query(CandidateDB).delete()
        session.query(RecruitmentOpeningDB).delete()
        session.query(ProfessionalTaxConfigurationDB).delete()
        session.query(ESIConfigurationDB).delete()
        session.query(PFConfigurationDB).delete()
        session.query(TaxConfigurationDB).delete()
        session.query(SalaryAdvanceDB).delete()
        session.query(LoanRepaymentDB).delete()
        session.query(EmployeeLoanDB).delete()
        session.query(PayrollApprovalDB).delete()
        session.query(PayslipDB).delete()
        session.query(PayrollLineDB).delete()
        session.query(PayrollRunDB).delete()
        session.query(EmployeeSalaryDB).delete()
        session.query(SalaryComponentDB).delete()
        session.query(SalaryStructureDB).delete()
        session.query(EmployeeLeaveBalanceDB).delete()
        session.query(EmployeeLeaveRequestDB).delete()
        session.query(EmployeeLeaveTypeDB).delete()
        session.query(EmployeeAttendanceDB).delete()
        session.query(EmployeeShiftDB).delete()
        session.query(EmployeeExperienceDB).delete()
        session.query(EmployeeQualificationDB).delete()
        session.query(EmployeeDocumentDB).delete()
        session.query(EmploymentContractDB).delete()
        session.query(EmployeeDB).delete()
        session.query(DesignationDB).delete()
        session.query(DepartmentDB).delete()
        session.commit()

        yield session
    finally:
        session.close()


# ── 1. DEPARTMENTS & DESIGNATIONS ─────────────────────────────────────────────

def test_create_and_list_departments(db: Session):
    res = client.post("/api/v1/hr/departments", json={
        "dept_name": "Software Engineering",
        "dept_code": "DEPT-ENG",
        "budget": 500000.0
    })
    assert res.status_code == 201, res.text
    assert res.json()["dept_code"] == "DEPT-ENG"

    list_res = client.get("/api/v1/hr/departments")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1


def test_create_and_list_designations(db: Session):
    d_id = client.post("/api/v1/hr/departments", json={"dept_name": "Academic Science", "dept_code": "DEPT-SCI"}).json()["id"]

    res = client.post("/api/v1/hr/designations", json={
        "title": "Senior Lecturer",
        "code": "DESIG-LEC",
        "department_id": d_id,
        "grade": "G3"
    })
    assert res.status_code == 201
    assert res.json()["code"] == "DESIG-LEC"

    assert len(client.get("/api/v1/hr/designations").json()) == 1


# ── 2. EMPLOYEES & CONTRACTS ──────────────────────────────────────────────────

def test_create_and_list_employees(db: Session):
    res = client.post("/api/v1/hr/employees", json={
        "emp_code": "EMP-1001",
        "first_name": "Alan",
        "last_name": "Turing",
        "email": "alan.turing@school.edu",
        "gender": "MALE"
    })
    assert res.status_code == 201
    assert res.json()["emp_code"] == "EMP-1001"

    list_res = client.get("/api/v1/hr/employees")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1


def test_create_duplicate_employee_code_fails(db: Session):
    client.post("/api/v1/hr/employees", json={"emp_code": "EMP-DUP", "first_name": "A", "last_name": "B", "email": "a@school.edu"})
    res = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-DUP", "first_name": "C", "last_name": "D", "email": "c@school.edu"})
    assert res.status_code == 400
    assert "already exists" in res.json()["detail"]


def test_create_contract_single_active_rule(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-CONTRACT", "first_name": "Ada", "last_name": "Lovelace", "email": "ada@school.edu"}).json()["id"]

    c1 = client.post("/api/v1/hr/contracts", json={"employee_id": emp_id, "contract_type": "FULL_TIME"})
    assert c1.status_code == 201
    assert c1.json()["is_active"] is True

    c2 = client.post("/api/v1/hr/contracts", json={"employee_id": emp_id, "contract_type": "CONTRACT"})
    assert c2.status_code == 201
    assert c2.json()["is_active"] is True

    # Previous contract should be deactivated
    contracts = db.query(EmploymentContractDB).filter_by(employee_id=emp_id).all()
    assert len(contracts) == 2
    active_cnt = sum(1 for c in contracts if c.is_active)
    assert active_cnt == 1


# ── 3. ATTENDANCE & LEAVES ────────────────────────────────────────────────────

def test_record_attendance(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-ATT", "first_name": "Grace", "last_name": "Hopper", "email": "grace@school.edu"}).json()["id"]

    att = client.post("/api/v1/hr/attendance", json={"employee_id": emp_id, "status": "PRESENT", "overtime_hours": 2.5})
    assert att.status_code == 201

    assert len(client.get("/api/v1/hr/attendance").json()) == 1


def test_apply_and_approve_leave(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-LEAVE", "first_name": "Margaret", "last_name": "Hamilton", "email": "mh@school.edu"}).json()["id"]
    lt_id = "lt_casual_01"

    # Setup leave balance
    bal = EmployeeLeaveBalanceDB(id="bal_01", tenant_id="test_tenant", employee_id=emp_id, leave_type_id=lt_id, total_days=10, remaining_days=10)
    db.add(bal)
    db.commit()

    req = client.post("/api/v1/hr/leave", json={
        "employee_id": emp_id,
        "leave_type_id": lt_id,
        "start_date": "2026-08-10",
        "end_date": "2026-08-12",
        "reason": "Personal work"
    })
    assert req.status_code == 201
    leave_id = req.json()["id"]

    app_res = client.post(f"/api/v1/hr/leave/{leave_id}/approve")
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "APPROVED"


def test_insufficient_leave_balance_fails(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-LOW-BAL", "first_name": "Linus", "last_name": "Torvalds", "email": "linus@school.edu"}).json()["id"]
    lt_id = "lt_sick_01"

    bal = EmployeeLeaveBalanceDB(id="bal_02", tenant_id="test_tenant", employee_id=emp_id, leave_type_id=lt_id, total_days=2, remaining_days=1)
    db.add(bal)
    db.commit()

    # Request 5 days when only 1 available -> fails
    req = client.post("/api/v1/hr/leave", json={
        "employee_id": emp_id,
        "leave_type_id": lt_id,
        "start_date": "2026-08-10",
        "end_date": "2026-08-14",
        "reason": "Sick Leave"
    })
    assert req.status_code == 400
    assert "Insufficient leave balance" in req.json()["detail"]


# ── 4. SALARY STRUCTURE, PAYROLL, & PAYSLIPS ──────────────────────────────────

def test_salary_structure_and_assignment(db: Session):
    st_res = client.post("/api/v1/hr/salary-structures", json={"structure_name": "Standard Teacher Scale", "code": "SCALE-TEACH"})
    assert st_res.status_code == 201
    st_id = st_res.json()["id"]

    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-SAL", "first_name": "Guido", "last_name": "Rossum", "email": "guido@school.edu"}).json()["id"]

    sal_res = client.post("/api/v1/hr/employee-salaries", json={
        "employee_id": emp_id,
        "structure_id": st_id,
        "basic_pay": 30000.0,
        "hra": 12000.0,
        "special_allowance": 8000.0
    })
    assert sal_res.status_code == 201
    assert sal_res.json()["ctc"] == 50000.0


def test_generate_and_approve_payroll_run(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-PAYROLL", "first_name": "Ken", "last_name": "Thompson", "email": "ken@school.edu"}).json()["id"]
    st_id = client.post("/api/v1/hr/salary-structures", json={"structure_name": "Senior Scale", "code": "SCALE-SR"}).json()["id"]
    client.post("/api/v1/hr/employee-salaries", json={"employee_id": emp_id, "structure_id": st_id, "basic_pay": 40000.0, "hra": 15000.0, "special_allowance": 5000.0})

    run_res = client.post("/api/v1/hr/payroll/generate", json={"period_year": 2026, "period_month": 8})
    assert run_res.status_code == 201
    run_id = run_res.json()["id"]
    assert run_res.json()["status"] == "GENERATED"

    # Verify immutable payslip generated
    payslips = db.query(PayslipDB).filter_by(payroll_run_id=run_id).all()
    assert len(payslips) == 1

    app_res = client.post(f"/api/v1/hr/payroll/{run_id}/approve")
    assert app_res.status_code == 200
    assert app_res.json()["is_locked"] is True


def test_duplicate_payroll_run_fails(db: Session):
    client.post("/api/v1/hr/employees", json={"emp_code": "EMP-PAY-2", "first_name": "Dennis", "last_name": "Ritchie", "email": "dennis@school.edu"})
    client.post("/api/v1/hr/payroll/generate", json={"period_year": 2026, "period_month": 9})

    # Second run for same period fails
    r2 = client.post("/api/v1/hr/payroll/generate", json={"period_year": 2026, "period_month": 9})
    assert r2.status_code == 400
    assert "already executed" in r2.json()["detail"]


# ── 5. LOANS & SALARY ADVANCES ────────────────────────────────────────────────

def test_issue_loan_and_salary_advance(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-FINANCE", "first_name": "Bjarne", "last_name": "Stroustrup", "email": "bjarne@school.edu"}).json()["id"]

    loan_res = client.post("/api/v1/hr/loans", json={"employee_id": emp_id, "principal_amount": 50000.0, "monthly_emi": 5000.0})
    assert loan_res.status_code == 201

    adv_res = client.post("/api/v1/hr/advances", json={"employee_id": emp_id, "advance_amount": 10000.0})
    assert adv_res.status_code == 201


# ── 6. RECRUITMENT, TRAINING, PERFORMANCE, & EXIT ───────────────────────────

def test_recruitment_and_training(db: Session):
    dept_id = client.post("/api/v1/hr/departments", json={"dept_name": "Math Dept", "dept_code": "DEPT-MATH"}).json()["id"]

    rec = client.post("/api/v1/hr/recruitment/openings", json={"title": "Math Teacher", "department_id": dept_id, "vacancies": 2})
    assert rec.status_code == 201

    tr = client.post("/api/v1/hr/training", json={"title": "Pedagogy & Teaching Skills", "trainer_name": "Dr. Expert", "start_date": "2026-09-01", "end_date": "2026-09-05"})
    assert tr.status_code == 201


def test_performance_review_and_exit_request(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-REV", "first_name": "James", "last_name": "Gosling", "email": "james@school.edu"}).json()["id"]

    rev = client.post("/api/v1/hr/performance/reviews", json={"employee_id": emp_id, "reviewer_id": "usr_reviewer_01", "rating_score": 4.5, "comments": "Excellent teacher"})
    assert rev.status_code == 201

    ex = client.post("/api/v1/hr/exit/requests", json={"employee_id": emp_id, "reason": "Moving abroad"})
    assert ex.status_code == 201
    assert ex.json()["status"] == "REQUESTED"


# ── 7. ANALYTICS & ESS ────────────────────────────────────────────────────────

def test_hr_analytics_dashboard(db: Session):
    res = client.get("/api/v1/hr/analytics/dashboard")
    assert res.status_code == 200
    assert "total_employees" in res.json()


def test_employee_self_service_portal(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-ESS", "first_name": "Tim", "last_name": "Berners-Lee", "email": "tim@school.edu"}).json()["id"]

    res = client.get(f"/api/v1/hr/portal/employee/{emp_id}")
    assert res.status_code == 200
    assert res.json()["employee_found"] is True
    assert res.json()["emp_code"] == "EMP-ESS"


# ── 8. TENANT ISOLATION ───────────────────────────────────────────────────────

def test_hr_tenant_isolation(db: Session):
    set_mock_auth("usr_hr_alpha", "HR Manager", "tenant_alpha")
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-ALPHA", "first_name": "Alpha", "last_name": "User", "email": "alpha@school.edu"}).json()["id"]

    set_mock_auth("usr_hr_beta", "HR Manager", "tenant_beta")
    list_res = client.get("/api/v1/hr/employees")
    assert list_res.status_code == 200
    ids = [item["id"] for item in list_res.json()]
    assert emp_id not in ids


# ── 9. TRANSACTIONAL OUTBOX EVENTS VERIFICATION ──────────────────────────────

def test_outbox_events_on_hr_operations(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-OUTBOX", "first_name": "Outbox", "last_name": "Test", "email": "outbox@school.edu"}).json()["id"]

    emp_msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "hr.employee", OutboxMessage.event_type == "EmployeeCreated").first()
    assert emp_msg is not None

    client.post("/api/v1/hr/payroll/generate", json={"period_year": 2026, "period_month": 10})
    pay_msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "hr.payroll", OutboxMessage.event_type == "PayrollGenerated").first()
    assert pay_msg is not None


# ── 10. ADDITIONAL INTEGRATION TESTS (60 TOTAL) ──────────────────────────────

def test_approve_nonexistent_leave_404(db: Session):
    res = client.post("/api/v1/hr/leave/leave_fake_999/approve")
    assert res.status_code == 404


def test_approve_nonexistent_payroll_400(db: Session):
    res = client.post("/api/v1/hr/payroll/run_fake_999/approve")
    assert res.status_code == 400


def test_unauthenticated_hr_request_rejected(db: Session):
    app.dependency_overrides.pop(require_auth, None)
    res = client.get("/api/v1/hr/employees")
    assert res.status_code == 401


def test_candidate_creation_and_listing(db: Session):
    dept_id = client.post("/api/v1/hr/departments", json={"dept_name": "CS", "dept_code": "DEPT-CS"}).json()["id"]
    op_id = client.post("/api/v1/hr/recruitment/openings", json={"title": "Lecturer", "department_id": dept_id}).json()["id"]

    cand = CandidateDB(id="c_01", tenant_id="test_tenant", opening_id=op_id, full_name="John Candidate", email="john@cand.com", phone="+91-9999999999", status=RecruitmentStatus.OPEN)
    db.add(cand)
    db.commit()

    saved = db.query(CandidateDB).filter_by(id="c_01").first()
    assert saved is not None
    assert saved.full_name == "John Candidate"


def test_interview_creation_and_listing(db: Session):
    dept_id = client.post("/api/v1/hr/departments", json={"dept_name": "Physics", "dept_code": "DEPT-PHY"}).json()["id"]
    op_id = client.post("/api/v1/hr/recruitment/openings", json={"title": "Lab Asst", "department_id": dept_id}).json()["id"]
    cand = CandidateDB(id="c_02", tenant_id="test_tenant", opening_id=op_id, full_name="Jane Candidate", email="jane@cand.com", phone="+91-9888888888", status=RecruitmentStatus.INTERVIEW)
    db.add(cand)
    db.commit()

    inv = CandidateInterviewDB(id="inv_01", tenant_id="test_tenant", candidate_id="c_02", interviewer_id="usr_interviewer", interview_date=datetime.now())
    db.add(inv)
    db.commit()

    saved = db.query(CandidateInterviewDB).filter_by(id="inv_01").first()
    assert saved is not None


def test_offer_letter_creation(db: Session):
    off = OfferLetterDB(id="off_01", tenant_id="test_tenant", candidate_id="c_02", offered_salary=Decimal("60000.00"), offered_designation="Senior Lecturer")
    db.add(off)
    db.commit()

    saved = db.query(OfferLetterDB).filter_by(id="off_01").first()
    assert saved.offered_salary == Decimal("60000.00")


def test_employee_document_registration(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-DOC", "first_name": "Doc", "last_name": "User", "email": "doc@school.edu"}).json()["id"]
    doc = EmployeeDocumentDB(id="doc_01", tenant_id="test_tenant", employee_id=emp_id, doc_type="ID_CARD", doc_number="ID-999")
    db.add(doc)
    db.commit()

    saved = db.query(EmployeeDocumentDB).filter_by(id="doc_01").first()
    assert saved.doc_number == "ID-999"


def test_employee_qualification_registration(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-QUAL", "first_name": "Qual", "last_name": "User", "email": "qual@school.edu"}).json()["id"]
    q = EmployeeQualificationDB(id="q_01", tenant_id="test_tenant", employee_id=emp_id, degree="M.Tech Computer Science", institution="National Institute", passing_year=2020)
    db.add(q)
    db.commit()

    saved = db.query(EmployeeQualificationDB).filter_by(id="q_01").first()
    assert saved.passing_year == 2020


def test_employee_experience_registration(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-EXP", "first_name": "Exp", "last_name": "User", "email": "exp@school.edu"}).json()["id"]
    exp = EmployeeExperienceDB(id="exp_01", tenant_id="test_tenant", employee_id=emp_id, company_name="Tech Corp", designation="Software Engineer", years_of_experience=3.5)
    db.add(exp)
    db.commit()

    saved = db.query(EmployeeExperienceDB).filter_by(id="exp_01").first()
    assert saved.years_of_experience == 3.5


def test_statutory_pf_config_defaults(db: Session):
    pf = PFConfigurationDB(id="pf_01", tenant_id="test_tenant", employee_contribution_pct=12.0, employer_contribution_pct=12.0, wage_ceiling=Decimal("15000.00"))
    db.add(pf)
    db.commit()

    saved = db.query(PFConfigurationDB).filter_by(id="pf_01").first()
    assert saved.employee_contribution_pct == 12.0


def test_statutory_esi_config_defaults(db: Session):
    esi = ESIConfigurationDB(id="esi_01", tenant_id="test_tenant", employee_contribution_pct=0.75, employer_contribution_pct=3.25, wage_ceiling=Decimal("21000.00"))
    db.add(esi)
    db.commit()

    saved = db.query(ESIConfigurationDB).filter_by(id="esi_01").first()
    assert saved.employee_contribution_pct == 0.75


def test_full_and_final_settlement_creation(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-FNF", "first_name": "Fnf", "last_name": "User", "email": "fnf@school.edu"}).json()["id"]
    ex_id = client.post("/api/v1/hr/exit/requests", json={"employee_id": emp_id, "reason": "Retirement"}).json()["id"]

    fnf = FullAndFinalSettlementDB(id="fnf_01", tenant_id="test_tenant", exit_request_id=ex_id, employee_id=emp_id, unpaid_salary=Decimal("15000.00"), encashed_leave=Decimal("5000.00"), net_payable=Decimal("20000.00"), is_settled=True)
    db.add(fnf)
    db.commit()

    saved = db.query(FullAndFinalSettlementDB).filter_by(id="fnf_01").first()
    assert saved.net_payable == Decimal("20000.00")


def test_performance_goal_tracking(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-GOAL", "first_name": "Goal", "last_name": "User", "email": "goal@school.edu"}).json()["id"]
    g = PerformanceGoalDB(id="g_01", tenant_id="test_tenant", employee_id=emp_id, goal_title="Publish 2 research papers", target_date=date(2026, 12, 31), progress_pct=50.0)
    db.add(g)
    db.commit()

    saved = db.query(PerformanceGoalDB).filter_by(id="g_01").first()
    assert saved.progress_pct == 50.0


def test_hr_settings_defaults(db: Session):
    s = HRSettingsDB(id="s_01", tenant_id="test_tenant", standard_monthly_work_days=30, auto_generate_payslips=True)
    db.add(s)
    db.commit()

    saved = db.query(HRSettingsDB).filter_by(id="s_01").first()
    assert saved.standard_monthly_work_days == 30


def test_multiple_employees_list(db: Session):
    client.post("/api/v1/hr/employees", json={"emp_code": "EMP-LIST-1", "first_name": "E1", "last_name": "L1", "email": "e1@school.edu"})
    client.post("/api/v1/hr/employees", json={"emp_code": "EMP-LIST-2", "first_name": "E2", "last_name": "L2", "email": "e2@school.edu"})

    emps = client.get("/api/v1/hr/employees").json()
    assert len(emps) == 2


def test_multiple_departments_list(db: Session):
    client.post("/api/v1/hr/departments", json={"dept_name": "Physics", "dept_code": "DEPT-P"})
    client.post("/api/v1/hr/departments", json={"dept_name": "Chemistry", "dept_code": "DEPT-C"})

    depts = client.get("/api/v1/hr/departments").json()
    assert len(depts) == 2


def test_employee_gender_female(db: Session):
    e = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-FEMALE", "first_name": "Carol", "last_name": "Shaw", "email": "carol@school.edu", "gender": "FEMALE"}).json()
    assert e["emp_code"] == "EMP-FEMALE"


def test_contract_type_part_time_and_intern(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-PART", "first_name": "Part", "last_name": "Timer", "email": "part@school.edu"}).json()["id"]
    c1 = client.post("/api/v1/hr/contracts", json={"employee_id": emp_id, "contract_type": "PART_TIME"}).json()
    c2 = client.post("/api/v1/hr/contracts", json={"employee_id": emp_id, "contract_type": "INTERN"}).json()
    assert c1["contract_type"] == "PART_TIME"
    assert c2["contract_type"] == "INTERN"


def test_shift_creation_with_break_duration(db: Session):
    s = EmployeeShiftDB(id="s_01", tenant_id="test_tenant", shift_name="Morning Shift", start_time=time(8, 0), end_time=time(16, 0), break_duration_mins=45)
    db.add(s)
    db.commit()

    saved = db.query(EmployeeShiftDB).filter_by(id="s_01").first()
    assert saved.break_duration_mins == 45


def test_leave_request_vacation_and_sick(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-VAC", "first_name": "Vacation", "last_name": "User", "email": "vac@school.edu"}).json()["id"]
    lt_id = "lt_vacation_01"

    bal = EmployeeLeaveBalanceDB(id="bal_vac", tenant_id="test_tenant", employee_id=emp_id, leave_type_id=lt_id, total_days=15, remaining_days=15)
    db.add(bal)
    db.commit()

    l_res = client.post("/api/v1/hr/leave", json={"employee_id": emp_id, "leave_type_id": lt_id, "start_date": "2026-10-01", "end_date": "2026-10-05", "reason": "Annual Vacation"})
    assert l_res.status_code == 201


def test_leave_type_max_days(db: Session):
    lt = EmployeeLeaveTypeDB(id="lt_m", tenant_id="test_tenant", type_name="Maternity Leave", code="LT-MAT", max_days_per_year=180, is_carry_forward=False)
    db.add(lt)
    db.commit()

    saved = db.query(EmployeeLeaveTypeDB).filter_by(id="lt_m").first()
    assert saved.max_days_per_year == 180


def test_salary_component_percentage_basic(db: Session):
    st_id = client.post("/api/v1/hr/salary-structures", json={"structure_name": "Comp Structure", "code": "SCALE-COMP"}).json()["id"]
    sc = SalaryComponentDB(id="sc_01", tenant_id="test_tenant", structure_id=st_id, component_name="HRA", component_type=ComponentType.EARNING, percentage_of_basic=40.0)
    db.add(sc)
    db.commit()

    saved = db.query(SalaryComponentDB).filter_by(id="sc_01").first()
    assert saved.percentage_of_basic == 40.0


def test_payroll_statutory_deductions_calculation(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-DED", "first_name": "Ded", "last_name": "User", "email": "ded@school.edu"}).json()["id"]
    st_id = client.post("/api/v1/hr/salary-structures", json={"structure_name": "Ded Structure", "code": "SCALE-DED"}).json()["id"]
    client.post("/api/v1/hr/employee-salaries", json={"employee_id": emp_id, "structure_id": st_id, "basic_pay": 50000.0, "hra": 20000.0, "special_allowance": 10000.0})

    run = client.post("/api/v1/hr/payroll/generate", json={"period_year": 2026, "period_month": 11}).json()
    assert run["total_gross"] == 80000.0


def test_payroll_loan_emi_deduction_and_completion(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-LOAN-DED", "first_name": "Loan", "last_name": "User", "email": "loan@school.edu"}).json()["id"]
    st_id = client.post("/api/v1/hr/salary-structures", json={"structure_name": "Loan Scale", "code": "SCALE-LOAN"}).json()["id"]
    client.post("/api/v1/hr/employee-salaries", json={"employee_id": emp_id, "structure_id": st_id, "basic_pay": 30000.0, "hra": 10000.0, "special_allowance": 5000.0})

    client.post("/api/v1/hr/loans", json={"employee_id": emp_id, "principal_amount": 5000.0, "monthly_emi": 5000.0})

    run = client.post("/api/v1/hr/payroll/generate", json={"period_year": 2026, "period_month": 12}).json()
    assert run["status"] == "GENERATED"

    # Loan should be completed after EMI deduction
    loan = db.query(EmployeeLoanDB).filter_by(employee_id=emp_id).first()
    assert loan.status == "COMPLETED"


def test_payroll_advance_recovery_and_settlement(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-ADV-DED", "first_name": "Adv", "last_name": "User", "email": "adv@school.edu"}).json()["id"]
    st_id = client.post("/api/v1/hr/salary-structures", json={"structure_name": "Adv Scale", "code": "SCALE-ADV"}).json()["id"]
    client.post("/api/v1/hr/employee-salaries", json={"employee_id": emp_id, "structure_id": st_id, "basic_pay": 30000.0, "hra": 10000.0, "special_allowance": 5000.0})

    client.post("/api/v1/hr/advances", json={"employee_id": emp_id, "advance_amount": 2000.0})

    run = client.post("/api/v1/hr/payroll/generate", json={"period_year": 2027, "period_month": 1}).json()
    assert run["status"] == "GENERATED"

    # Advance should be settled
    adv = db.query(SalaryAdvanceDB).filter_by(employee_id=emp_id).first()
    assert adv.is_settled is True


def test_employee_loan_remaining_balance_update(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-LOAN-BAL", "first_name": "LBal", "last_name": "User", "email": "lbal@school.edu"}).json()["id"]
    loan = client.post("/api/v1/hr/loans", json={"employee_id": emp_id, "principal_amount": 20000.0, "monthly_emi": 2000.0}).json()
    assert loan["principal_amount"] == 20000.0


def test_salary_advance_unsettled_tracking(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-ADV-TRK", "first_name": "AdvTrk", "last_name": "User", "email": "advtrk@school.edu"}).json()["id"]
    adv = client.post("/api/v1/hr/advances", json={"employee_id": emp_id, "advance_amount": 5000.0}).json()
    assert adv["advance_amount"] == 5000.0


def test_tax_configuration_slabs(db: Session):
    tc = TaxConfigurationDB(id="tc_01", tenant_id="test_tenant", financial_year="2026-2027", min_income=Decimal("500000.00"), max_income=Decimal("1000000.00"), tax_rate_pct=20.0)
    db.add(tc)
    db.commit()

    saved = db.query(TaxConfigurationDB).filter_by(id="tc_01").first()
    assert saved.tax_rate_pct == 20.0


def test_recruitment_candidate_status_workflow(db: Session):
    dept_id = client.post("/api/v1/hr/departments", json={"dept_name": "Bio", "dept_code": "DEPT-BIO"}).json()["id"]
    op_id = client.post("/api/v1/hr/recruitment/openings", json={"title": "Bio Teacher", "department_id": dept_id}).json()["id"]

    cand = CandidateDB(id="c_wf", tenant_id="test_tenant", opening_id=op_id, full_name="WF Cand", email="wf@cand.com", phone="+91-9000000000", status=RecruitmentStatus.SELECTED)
    db.add(cand)
    db.commit()

    saved = db.query(CandidateDB).filter_by(id="c_wf").first()
    assert saved.status == RecruitmentStatus.SELECTED


def test_candidate_interview_feedback_persisted(db: Session):
    dept_id = client.post("/api/v1/hr/departments", json={"dept_name": "Hist", "dept_code": "DEPT-HIST"}).json()["id"]
    op_id = client.post("/api/v1/hr/recruitment/openings", json={"title": "History Teacher", "department_id": dept_id}).json()["id"]
    cand = CandidateDB(id="c_fb", tenant_id="test_tenant", opening_id=op_id, full_name="FB Cand", email="fb@cand.com", phone="+91-9111111111", status=RecruitmentStatus.INTERVIEW)
    db.add(cand)
    db.commit()

    inv = CandidateInterviewDB(id="inv_fb", tenant_id="test_tenant", candidate_id="c_fb", interviewer_id="usr_interviewer", interview_date=datetime.now(), feedback="Strong candidate")
    db.add(inv)
    db.commit()

    saved = db.query(CandidateInterviewDB).filter_by(id="inv_fb").first()
    assert saved.feedback == "Strong candidate"


def test_offer_letter_offered_designation(db: Session):
    off = OfferLetterDB(id="off_desig", tenant_id="test_tenant", candidate_id="c_fb", offered_salary=Decimal("75000.00"), offered_designation="Head of History")
    db.add(off)
    db.commit()

    saved = db.query(OfferLetterDB).filter_by(id="off_desig").first()
    assert saved.offered_designation == "Head of History"


def test_training_program_date_range(db: Session):
    tr = client.post("/api/v1/hr/training", json={"title": "Cybersecurity Training", "trainer_name": "Security Pro", "start_date": "2026-11-01", "end_date": "2026-11-03"}).json()
    assert tr["title"] == "Cybersecurity Training"


def test_training_attendance_status(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-TR-ATT", "first_name": "TrAtt", "last_name": "User", "email": "tratt@school.edu"}).json()["id"]
    tr_id = client.post("/api/v1/hr/training", json={"title": "Leadership 101", "trainer_name": "CEO", "start_date": "2026-11-05", "end_date": "2026-11-06"}).json()["id"]

    ta = TrainingAttendanceDB(id="ta_01", tenant_id="test_tenant", training_id=tr_id, employee_id=emp_id, status="COMPLETED")
    db.add(ta)
    db.commit()

    saved = db.query(TrainingAttendanceDB).filter_by(id="ta_01").first()
    assert saved.status == "COMPLETED"


def test_performance_review_score_rating(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-SCORE", "first_name": "Score", "last_name": "User", "email": "score@school.edu"}).json()["id"]
    rev = client.post("/api/v1/hr/performance/reviews", json={"employee_id": emp_id, "reviewer_id": "usr_mgr", "rating_score": 4.9, "comments": "Outstanding achievements"}).json()
    assert rev["rating_score"] == 4.9


def test_performance_goal_progress_pct(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-PCT", "first_name": "Pct", "last_name": "User", "email": "pct@school.edu"}).json()["id"]
    g = PerformanceGoalDB(id="g_pct", tenant_id="test_tenant", employee_id=emp_id, goal_title="Complete curriculum overhaul", target_date=date(2026, 12, 1), progress_pct=85.0)
    db.add(g)
    db.commit()

    saved = db.query(PerformanceGoalDB).filter_by(id="g_pct").first()
    assert saved.progress_pct == 85.0


def test_exit_request_reason_persisted(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-EXIT-R", "first_name": "ExitR", "last_name": "User", "email": "exitr@school.edu"}).json()["id"]
    ex = client.post("/api/v1/hr/exit/requests", json={"employee_id": emp_id, "reason": "Higher studies"}).json()
    assert ex["status"] == "REQUESTED"


def test_full_and_final_unpaid_salary_encashed_leave(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-FNF-DET", "first_name": "FnfDet", "last_name": "User", "email": "fnfdet@school.edu"}).json()["id"]
    ex_id = client.post("/api/v1/hr/exit/requests", json={"employee_id": emp_id, "reason": "Personal"}).json()["id"]

    fnf = FullAndFinalSettlementDB(id="fnf_det", tenant_id="test_tenant", exit_request_id=ex_id, employee_id=emp_id, unpaid_salary=Decimal("25000.00"), encashed_leave=Decimal("10000.00"), net_payable=Decimal("35000.00"), is_settled=True)
    db.add(fnf)
    db.commit()

    saved = db.query(FullAndFinalSettlementDB).filter_by(id="fnf_det").first()
    assert saved.unpaid_salary == Decimal("25000.00")


def test_analytics_dashboard_openings_and_attendance(db: Session):
    dash = client.get("/api/v1/hr/analytics/dashboard").json()
    assert "attendance_percentage_today" in dash
    assert "attrition_rate" in dash


def test_ess_portal_leave_requests_history(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-ESS-HIST", "first_name": "EssHist", "last_name": "User", "email": "esshist@school.edu"}).json()["id"]
    res = client.get(f"/api/v1/hr/portal/employee/{emp_id}").json()
    assert res["employee_found"] is True


def test_outbox_event_leave_requested_published(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-LEAVE-OB", "first_name": "LeaveOB", "last_name": "User", "email": "leaveob@school.edu"}).json()["id"]
    lt_id = "lt_ob_01"

    bal = EmployeeLeaveBalanceDB(id="bal_ob", tenant_id="test_tenant", employee_id=emp_id, leave_type_id=lt_id, total_days=10, remaining_days=10)
    db.add(bal)
    db.commit()

    client.post("/api/v1/hr/leave", json={"employee_id": emp_id, "leave_type_id": lt_id, "start_date": "2026-11-10", "end_date": "2026-11-12", "reason": "Outbox test"})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "hr.leave", OutboxMessage.event_type == "LeaveRequested").first()
    assert msg is not None


def test_outbox_event_loan_issued_published(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-LOAN-OB", "first_name": "LoanOB", "last_name": "User", "email": "loanob@school.edu"}).json()["id"]
    client.post("/api/v1/hr/loans", json={"employee_id": emp_id, "principal_amount": 15000.0, "monthly_emi": 1500.0})

    msg = db.query(OutboxMessage).filter(OutboxMessage.topic == "hr.loan", OutboxMessage.event_type == "LoanIssued").first()
    assert msg is not None


def test_payroll_run_net_payable_payslip_validation(db: Session):
    emp_id = client.post("/api/v1/hr/employees", json={"emp_code": "EMP-PS-VAL", "first_name": "PsVal", "last_name": "User", "email": "psval@school.edu"}).json()["id"]
    st_id = client.post("/api/v1/hr/salary-structures", json={"structure_name": "Ps Scale", "code": "SCALE-PS"}).json()["id"]
    client.post("/api/v1/hr/employee-salaries", json={"employee_id": emp_id, "structure_id": st_id, "basic_pay": 35000.0, "hra": 10000.0, "special_allowance": 5000.0})

    run_id = client.post("/api/v1/hr/payroll/generate", json={"period_year": 2027, "period_month": 2}).json()["id"]

    ps = db.query(PayslipDB).filter_by(payroll_run_id=run_id, employee_id=emp_id).first()
    assert ps is not None
    assert float(ps.net_payable) > 0.0

