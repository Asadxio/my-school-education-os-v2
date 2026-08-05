"""
Phase 3.3 — Milestone 11: HRMS & Payroll Engine
SQLAlchemy Domain Models (all inheriting BaseEntity for Multi-Tenant RLS, OCC, Soft Delete, Audit)
"""

import uuid
from datetime import datetime, date, time, UTC
from enum import Enum as PyEnum
from sqlalchemy import (
    Column, String, Integer, Float, Boolean,
    Date, DateTime, Time as SQLTime, Enum as SQLEnum, ForeignKey, JSON, Text, Numeric
)
from sqlalchemy.orm import relationship
from src.shared.events.outbox import Base, BaseEntity


# ── M11 ENUMS ─────────────────────────────────────────────────────────────────

class EmployeeStatus(str, PyEnum):
    ACTIVE = "ACTIVE"
    PROBATION = "PROBATION"
    SUSPENDED = "SUSPENDED"
    NOTICE_PERIOD = "NOTICE_PERIOD"
    TERMINATED = "TERMINATED"
    RESIGNED = "RESIGNED"
    RETIRED = "RETIRED"


class ContractType(str, PyEnum):
    FULL_TIME = "FULL_TIME"
    PART_TIME = "PART_TIME"
    CONTRACT = "CONTRACT"
    INTERN = "INTERN"


class PayrollStatus(str, PyEnum):
    DRAFT = "DRAFT"
    GENERATED = "GENERATED"
    APPROVED = "APPROVED"
    PAID = "PAID"
    CANCELLED = "CANCELLED"


class RecruitmentStatus(str, PyEnum):
    OPEN = "OPEN"
    SHORTLIST = "SHORTLIST"
    INTERVIEW = "INTERVIEW"
    SELECTED = "SELECTED"
    JOINED = "JOINED"
    REJECTED = "REJECTED"


class ExitStatus(str, PyEnum):
    REQUESTED = "REQUESTED"
    APPROVED = "APPROVED"
    SETTLED = "SETTLED"
    COMPLETED = "COMPLETED"


class ComponentType(str, PyEnum):
    EARNING = "EARNING"
    DEDUCTION = "DEDUCTION"
    STATUTORY = "STATUTORY"


# ── 1. ORGANIZATION, DEPARTMENT, & DESIGNATION ────────────────────────────────

class DepartmentDB(BaseEntity):
    """HR Department entity."""
    __tablename__ = "hrms_departments_v2"

    dept_name = Column(String(150), nullable=False, index=True)
    dept_code = Column(String(50), nullable=False, unique=True, index=True)
    head_of_dept_id = Column(String, nullable=True, index=True)
    budget = Column(Numeric(14, 2), default=0.0, nullable=False)
    description = Column(Text, nullable=True)


class DesignationDB(BaseEntity):
    """HR Designation entity."""
    __tablename__ = "hrms_designations_v2"

    title = Column(String(150), nullable=False, index=True)
    code = Column(String(50), nullable=False, unique=True, index=True)
    department_id = Column(String, ForeignKey("hrms_departments_v2.id"), nullable=True, index=True)
    grade = Column(String(50), default="G1", nullable=False)
    description = Column(Text, nullable=True)


# ── 2. EMPLOYEE MASTER & CONTRACTS ───────────────────────────────────────────

class EmployeeDB(BaseEntity):
    """Employee Master Record."""
    __tablename__ = "hrms_employees_v2"

    emp_code = Column(String(50), nullable=False, unique=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(150), nullable=False, index=True)
    phone = Column(String(30), nullable=True)
    gender = Column(String(20), default="MALE", nullable=False)
    dob = Column(Date, nullable=True)
    doj = Column(Date, nullable=False, default=lambda: date.today())
    department_id = Column(String, ForeignKey("hrms_departments_v2.id"), nullable=True, index=True)
    designation_id = Column(String, ForeignKey("hrms_designations_v2.id"), nullable=True, index=True)
    status = Column(SQLEnum(EmployeeStatus), default=EmployeeStatus.ACTIVE, nullable=False)
    user_id = Column(String, nullable=True, index=True)


class EmploymentContractDB(BaseEntity):
    """Employment contract details."""
    __tablename__ = "hrms_contracts_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    contract_type = Column(SQLEnum(ContractType), default=ContractType.FULL_TIME, nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    terms = Column(Text, nullable=True)


class EmployeeDocumentDB(BaseEntity):
    """Employee document register."""
    __tablename__ = "hrms_employee_documents_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    doc_type = Column(String(100), nullable=False)
    doc_number = Column(String(100), nullable=True)
    file_path = Column(String(255), nullable=True)


class EmployeeQualificationDB(BaseEntity):
    """Employee educational qualifications."""
    __tablename__ = "hrms_employee_qualifications_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    degree = Column(String(150), nullable=False)
    institution = Column(String(200), nullable=False)
    passing_year = Column(Integer, nullable=False)


class EmployeeExperienceDB(BaseEntity):
    """Employee past work experiences."""
    __tablename__ = "hrms_employee_experiences_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    company_name = Column(String(200), nullable=False)
    designation = Column(String(150), nullable=False)
    years_of_experience = Column(Float, default=1.0, nullable=False)


# ── 3. ATTENDANCE & SHIFTS ───────────────────────────────────────────────────

class EmployeeShiftDB(BaseEntity):
    """Employee work shift configuration."""
    __tablename__ = "hrms_shifts_v2"

    shift_name = Column(String(100), nullable=False)
    start_time = Column(SQLTime, nullable=False)
    end_time = Column(SQLTime, nullable=False)
    break_duration_mins = Column(Integer, default=60, nullable=False)


class EmployeeAttendanceDB(BaseEntity):
    """Daily employee attendance record."""
    __tablename__ = "hrms_employee_attendances_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    attendance_date = Column(Date, default=lambda: date.today(), nullable=False, index=True)
    status = Column(String(50), default="PRESENT", nullable=False)
    check_in = Column(DateTime, nullable=True)
    check_out = Column(DateTime, nullable=True)
    overtime_hours = Column(Float, default=0.0, nullable=False)


# ── 4. LEAVE MANAGEMENT ───────────────────────────────────────────────────────

class EmployeeLeaveTypeDB(BaseEntity):
    """Leave policy type."""
    __tablename__ = "hrms_leave_types_v2"

    type_name = Column(String(100), nullable=False, index=True)
    code = Column(String(50), nullable=False, unique=True, index=True)
    max_days_per_year = Column(Integer, default=12, nullable=False)
    is_carry_forward = Column(Boolean, default=False, nullable=False)


class EmployeeLeaveRequestDB(BaseEntity):
    """Employee leave application."""
    __tablename__ = "hrms_leave_requests_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    leave_type_id = Column(String, ForeignKey("hrms_leave_types_v2.id"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(String(50), default="PENDING", nullable=False)
    approved_by = Column(String, nullable=True)


class EmployeeLeaveBalanceDB(BaseEntity):
    """Employee leave balance tracking."""
    __tablename__ = "hrms_leave_balances_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    leave_type_id = Column(String, ForeignKey("hrms_leave_types_v2.id"), nullable=False)
    year = Column(Integer, default=2026, nullable=False)
    total_days = Column(Integer, default=12, nullable=False)
    used_days = Column(Integer, default=0, nullable=False)
    remaining_days = Column(Integer, default=12, nullable=False)


# ── 5. SALARY STRUCTURE, PAYROLL & PAYSLIPS ──────────────────────────────────

class SalaryStructureDB(BaseEntity):
    """Salary structure template."""
    __tablename__ = "hrms_salary_structures_v2"

    structure_name = Column(String(150), nullable=False, index=True)
    code = Column(String(50), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)


class SalaryComponentDB(BaseEntity):
    """Salary earning or deduction component."""
    __tablename__ = "hrms_salary_components_v2"

    structure_id = Column(String, ForeignKey("hrms_salary_structures_v2.id"), nullable=False, index=True)
    component_name = Column(String(150), nullable=False)
    component_type = Column(SQLEnum(ComponentType), default=ComponentType.EARNING, nullable=False)
    percentage_of_basic = Column(Float, default=0.0, nullable=False)
    flat_amount = Column(Numeric(12, 2), default=0.0, nullable=False)


class EmployeeSalaryDB(BaseEntity):
    """Assigned employee salary mapping."""
    __tablename__ = "hrms_employee_salaries_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    structure_id = Column(String, ForeignKey("hrms_salary_structures_v2.id"), nullable=False)
    ctc = Column(Numeric(14, 2), default=0.0, nullable=False)
    basic_pay = Column(Numeric(12, 2), default=0.0, nullable=False)
    hra = Column(Numeric(12, 2), default=0.0, nullable=False)
    special_allowance = Column(Numeric(12, 2), default=0.0, nullable=False)


class PayrollRunDB(BaseEntity):
    """Monthly payroll execution batch."""
    __tablename__ = "hrms_payroll_runs_v2"

    period_month = Column(Integer, nullable=False)
    period_year = Column(Integer, nullable=False)
    status = Column(SQLEnum(PayrollStatus), default=PayrollStatus.DRAFT, nullable=False)
    total_gross = Column(Numeric(14, 2), default=0.0, nullable=False)
    total_deductions = Column(Numeric(14, 2), default=0.0, nullable=False)
    total_net = Column(Numeric(14, 2), default=0.0, nullable=False)
    is_locked = Column(Boolean, default=False, nullable=False)


class PayrollLineDB(BaseEntity):
    """Individual employee line item in payroll run."""
    __tablename__ = "hrms_payroll_lines_v2"

    payroll_run_id = Column(String, ForeignKey("hrms_payroll_runs_v2.id"), nullable=False, index=True)
    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    basic_pay = Column(Numeric(12, 2), default=0.0, nullable=False)
    allowances = Column(Numeric(12, 2), default=0.0, nullable=False)
    gross_salary = Column(Numeric(12, 2), default=0.0, nullable=False)
    pf_deduction = Column(Numeric(12, 2), default=0.0, nullable=False)
    esi_deduction = Column(Numeric(12, 2), default=0.0, nullable=False)
    prof_tax = Column(Numeric(12, 2), default=0.0, nullable=False)
    income_tax = Column(Numeric(12, 2), default=0.0, nullable=False)
    loan_emi = Column(Numeric(12, 2), default=0.0, nullable=False)
    advance_recovery = Column(Numeric(12, 2), default=0.0, nullable=False)
    net_salary = Column(Numeric(12, 2), default=0.0, nullable=False)


class PayslipDB(BaseEntity):
    """Immutable employee payslip document."""
    __tablename__ = "hrms_payslips_v2"

    payroll_run_id = Column(String, ForeignKey("hrms_payroll_runs_v2.id"), nullable=False, index=True)
    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    payslip_number = Column(String(100), nullable=False, unique=True, index=True)
    issue_date = Column(Date, default=lambda: date.today(), nullable=False)
    net_payable = Column(Numeric(12, 2), default=0.0, nullable=False)


class PayrollApprovalDB(BaseEntity):
    """Payroll approval workflow audit."""
    __tablename__ = "hrms_payroll_approvals_v2"

    payroll_run_id = Column(String, ForeignKey("hrms_payroll_runs_v2.id"), nullable=False, index=True)
    approved_by = Column(String, nullable=False)
    approved_at = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)
    comments = Column(Text, nullable=True)


# ── 6. LOANS, ADVANCES & STATUTORY CONFIG ────────────────────────────────────

class EmployeeLoanDB(BaseEntity):
    """Employee loan register."""
    __tablename__ = "hrms_employee_loans_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    principal_amount = Column(Numeric(12, 2), nullable=False)
    monthly_emi = Column(Numeric(12, 2), nullable=False)
    total_repaid = Column(Numeric(12, 2), default=0.0, nullable=False)
    remaining_balance = Column(Numeric(12, 2), nullable=False)
    status = Column(String(50), default="ACTIVE", nullable=False)


class LoanRepaymentDB(BaseEntity):
    """Loan EMI repayment transaction log."""
    __tablename__ = "hrms_loan_repayments_v2"

    loan_id = Column(String, ForeignKey("hrms_employee_loans_v2.id"), nullable=False, index=True)
    amount_paid = Column(Numeric(12, 2), nullable=False)
    repayment_date = Column(Date, default=lambda: date.today(), nullable=False)


class SalaryAdvanceDB(BaseEntity):
    """Salary advance request & recovery."""
    __tablename__ = "hrms_salary_advances_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    advance_amount = Column(Numeric(12, 2), nullable=False)
    recovered_amount = Column(Numeric(12, 2), default=0.0, nullable=False)
    is_settled = Column(Boolean, default=False, nullable=False)


class TaxConfigurationDB(BaseEntity):
    """Income tax slabs."""
    __tablename__ = "hrms_tax_configurations_v2"

    financial_year = Column(String(50), default="2026-2027", nullable=False)
    min_income = Column(Numeric(12, 2), nullable=False)
    max_income = Column(Numeric(12, 2), nullable=False)
    tax_rate_pct = Column(Float, nullable=False)


class PFConfigurationDB(BaseEntity):
    """Provident Fund statutory rules."""
    __tablename__ = "hrms_pf_configurations_v2"

    employee_contribution_pct = Column(Float, default=12.0, nullable=False)
    employer_contribution_pct = Column(Float, default=12.0, nullable=False)
    wage_ceiling = Column(Numeric(12, 2), default=15000.0, nullable=False)


class ESIConfigurationDB(BaseEntity):
    """ESI statutory rules."""
    __tablename__ = "hrms_esi_configurations_v2"

    employee_contribution_pct = Column(Float, default=0.75, nullable=False)
    employer_contribution_pct = Column(Float, default=3.25, nullable=False)
    wage_ceiling = Column(Numeric(12, 2), default=21000.0, nullable=False)


class ProfessionalTaxConfigurationDB(BaseEntity):
    """Professional Tax slab rules."""
    __tablename__ = "hrms_prof_tax_configurations_v2"

    min_monthly_salary = Column(Numeric(12, 2), nullable=False)
    tax_amount = Column(Numeric(12, 2), nullable=False)


# ── 7. RECRUITMENT & TRAINING ─────────────────────────────────────────────────

class RecruitmentOpeningDB(BaseEntity):
    """Job vacancy posting."""
    __tablename__ = "hrms_recruitment_openings_v2"

    title = Column(String(150), nullable=False)
    department_id = Column(String, ForeignKey("hrms_departments_v2.id"), nullable=False)
    vacancies = Column(Integer, default=1, nullable=False)
    status = Column(SQLEnum(RecruitmentStatus), default=RecruitmentStatus.OPEN, nullable=False)


class CandidateDB(BaseEntity):
    """Job applicant record."""
    __tablename__ = "hrms_candidates_v2"

    opening_id = Column(String, ForeignKey("hrms_recruitment_openings_v2.id"), nullable=False)
    full_name = Column(String(150), nullable=False)
    email = Column(String(150), nullable=False)
    phone = Column(String(30), nullable=False)
    status = Column(SQLEnum(RecruitmentStatus), default=RecruitmentStatus.OPEN, nullable=False)


class CandidateInterviewDB(BaseEntity):
    """Candidate interview schedule."""
    __tablename__ = "hrms_interviews_v2"

    candidate_id = Column(String, ForeignKey("hrms_candidates_v2.id"), nullable=False)
    interviewer_id = Column(String, nullable=False)
    interview_date = Column(DateTime, nullable=False)
    feedback = Column(Text, nullable=True)


class OfferLetterDB(BaseEntity):
    """Job offer letter."""
    __tablename__ = "hrms_offer_letters_v2"

    candidate_id = Column(String, ForeignKey("hrms_candidates_v2.id"), nullable=False)
    offered_salary = Column(Numeric(12, 2), nullable=False)
    offered_designation = Column(String(150), nullable=False)


class TrainingProgramDB(BaseEntity):
    """Employee training course."""
    __tablename__ = "hrms_training_programs_v2"

    title = Column(String(200), nullable=False)
    trainer_name = Column(String(150), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=False)


class TrainingAttendanceDB(BaseEntity):
    """Training participant attendance."""
    __tablename__ = "hrms_training_attendances_v2"

    training_id = Column(String, ForeignKey("hrms_training_programs_v2.id"), nullable=False)
    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False)
    status = Column(String(50), default="COMPLETED", nullable=False)


# ── 8. PERFORMANCE & EXIT MANAGEMENT ─────────────────────────────────────────

class PerformanceReviewDB(BaseEntity):
    """Employee appraisal review."""
    __tablename__ = "hrms_performance_reviews_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    reviewer_id = Column(String, nullable=False)
    rating_score = Column(Float, default=4.0, nullable=False)
    comments = Column(Text, nullable=True)
    review_date = Column(Date, default=lambda: date.today(), nullable=False)


class PerformanceGoalDB(BaseEntity):
    """Individual performance KPI goal."""
    __tablename__ = "hrms_performance_goals_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    goal_title = Column(String(200), nullable=False)
    target_date = Column(Date, nullable=False)
    progress_pct = Column(Float, default=0.0, nullable=False)


class ExitRequestDB(BaseEntity):
    """Employee resignation / exit request."""
    __tablename__ = "hrms_exit_requests_v2"

    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    resignation_date = Column(Date, default=lambda: date.today(), nullable=False)
    reason = Column(Text, nullable=False)
    status = Column(SQLEnum(ExitStatus), default=ExitStatus.REQUESTED, nullable=False)


class FullAndFinalSettlementDB(BaseEntity):
    """Full & Final (FnF) exit calculation."""
    __tablename__ = "hrms_full_final_settlements_v2"

    exit_request_id = Column(String, ForeignKey("hrms_exit_requests_v2.id"), nullable=False, index=True)
    employee_id = Column(String, ForeignKey("hrms_employees_v2.id"), nullable=False, index=True)
    unpaid_salary = Column(Numeric(12, 2), default=0.0, nullable=False)
    encashed_leave = Column(Numeric(12, 2), default=0.0, nullable=False)
    net_payable = Column(Numeric(12, 2), default=0.0, nullable=False)
    is_settled = Column(Boolean, default=False, nullable=False)


class HRAuditDB(BaseEntity):
    """Immutable audit trail for all HR & Payroll actions."""
    __tablename__ = "hrms_audits_v2"

    event_type = Column(String(100), nullable=False, index=True)
    user_id = Column(String, nullable=False, index=True)
    entity_name = Column(String(100), nullable=False)
    entity_id = Column(String, nullable=False)
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None), nullable=False)


class HRSettingsDB(BaseEntity):
    """HR domain tenant configuration."""
    __tablename__ = "hrms_settings_v2"

    standard_monthly_work_days = Column(Integer, default=30, nullable=False)
    auto_generate_payslips = Column(Boolean, default=True, nullable=False)
