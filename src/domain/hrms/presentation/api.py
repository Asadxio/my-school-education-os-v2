"""
Phase 3.3 — Milestone 11: HRMS & Payroll Engine
REST API Router (/api/v1/hr)

RBAC Protected:
  - Super Admin, Admin, HR Manager, Payroll Manager, Principal, Department Head, Employee
Tenant Resolution:
  - Exclusively resolved via TenantContext / JWT claims (never accepted from request payload)
"""

from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Query, status

from src.shared.auth.dependencies import require_auth, require_role
from src.shared.auth.tenant import TenantContext, UserContext
from src.shared.unit_of_work import UnitOfWork

from src.domain.hrms.application.hr_service import (
    DepartmentService, DesignationService, EmployeeService, ContractService,
    ShiftService, AttendanceService, LeaveService, SalaryStructureService,
    PayrollService, LoanService, AdvanceService, RecruitmentService,
    TrainingService, PerformanceService, ExitService, AnalyticsService, ESSService
)

router = APIRouter(prefix="/api/v1/hr", tags=["HRMS & Payroll Engine V1"])


def get_uow() -> UnitOfWork:
    return UnitOfWork()


def get_current_claims(claims: dict = Depends(require_auth)) -> dict:
    tenant_id = claims.get("tenant_id") or TenantContext.get_tenant_id()
    if tenant_id:
        TenantContext.set_tenant_id(tenant_id)
    user_id = claims.get("sub") or claims.get("user_id") or UserContext.get_user_id()
    if user_id:
        UserContext.set_user_id(user_id)
    return claims


# ── SCHEMAS ───────────────────────────────────────────────────────────────────

class CreateDepartmentRequest(BaseModel):
    dept_name: str
    dept_code: str
    budget: float = 0.0
    description: Optional[str] = None


class CreateDesignationRequest(BaseModel):
    title: str
    code: str
    department_id: Optional[str] = None
    grade: str = "G1"


class CreateEmployeeRequest(BaseModel):
    emp_code: str
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    department_id: Optional[str] = None
    designation_id: Optional[str] = None
    gender: str = "MALE"
    doj: Optional[date] = None


class CreateContractRequest(BaseModel):
    employee_id: str
    contract_type: str = "FULL_TIME"
    start_date: Optional[date] = None
    terms: Optional[str] = None


class RecordAttendanceRequest(BaseModel):
    employee_id: str
    status: str = "PRESENT"
    overtime_hours: float = 0.0


class ApplyLeaveRequest(BaseModel):
    employee_id: str
    leave_type_id: str
    start_date: date
    end_date: date
    reason: str


class CreateSalaryStructureRequest(BaseModel):
    structure_name: str
    code: str


class AssignSalaryRequest(BaseModel):
    employee_id: str
    structure_id: str
    basic_pay: float
    hra: float
    special_allowance: float


class GeneratePayrollRequest(BaseModel):
    period_year: int
    period_month: int


class IssueLoanRequest(BaseModel):
    employee_id: str
    principal_amount: float
    monthly_emi: float


class IssueAdvanceRequest(BaseModel):
    employee_id: str
    advance_amount: float


class CreateOpeningRequest(BaseModel):
    title: str
    department_id: str
    vacancies: int = 1


class CreateTrainingRequest(BaseModel):
    title: str
    trainer_name: str
    start_date: date
    end_date: date


class CreatePerformanceReviewRequest(BaseModel):
    employee_id: str
    reviewer_id: str
    rating_score: float = 4.0
    comments: Optional[str] = None


class CreateExitRequest(BaseModel):
    employee_id: str
    reason: str


# ── ENDPOINTS ─────────────────────────────────────────────────────────────────

# 1. DEPARTMENTS & DESIGNATIONS

@router.post("/departments", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: CreateDepartmentRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager", "Principal"]))
):
    svc = DepartmentService(uow)
    return svc.create_department(payload.dept_name, payload.dept_code, payload.budget, payload.description)


@router.get("/departments", response_model=List[dict])
def list_departments(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = DepartmentService(uow)
    return svc.list_departments()


@router.post("/designations", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_designation(
    payload: CreateDesignationRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager"]))
):
    svc = DesignationService(uow)
    return svc.create_designation(payload.title, payload.code, payload.department_id, payload.grade)


@router.get("/designations", response_model=List[dict])
def list_designations(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = DesignationService(uow)
    return svc.list_designations()


# 2. EMPLOYEES & CONTRACTS

@router.post("/employees", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: CreateEmployeeRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager"]))
):
    svc = EmployeeService(uow)
    try:
        return svc.create_employee(
            emp_code=payload.emp_code,
            first_name=payload.first_name,
            last_name=payload.last_name,
            email=payload.email,
            phone=payload.phone,
            department_id=payload.department_id,
            designation_id=payload.designation_id,
            gender=payload.gender,
            doj=payload.doj
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/employees", response_model=List[dict])
def list_employees(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = EmployeeService(uow)
    return svc.list_employees()


@router.post("/contracts", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_contract(
    payload: CreateContractRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager"]))
):
    svc = ContractService(uow)
    return svc.create_contract(payload.employee_id, payload.contract_type, payload.start_date, payload.terms)


# 3. ATTENDANCE & LEAVES

@router.post("/attendance", response_model=dict, status_code=status.HTTP_201_CREATED)
def record_attendance(
    payload: RecordAttendanceRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager"]))
):
    svc = AttendanceService(uow)
    return svc.record_attendance(payload.employee_id, payload.status, payload.overtime_hours)


@router.get("/attendance", response_model=List[dict])
def list_attendance(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = AttendanceService(uow)
    return svc.list_attendance()


@router.post("/leave", response_model=dict, status_code=status.HTTP_201_CREATED)
def apply_leave(
    payload: ApplyLeaveRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = LeaveService(uow)
    try:
        return svc.apply_leave(payload.employee_id, payload.leave_type_id, payload.start_date, payload.end_date, payload.reason)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/leave/{id}/approve", response_model=dict)
def approve_leave(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager", "Department Head"]))
):
    svc = LeaveService(uow)
    approved_by = claims.get("sub") or claims.get("user_id") or "hr_manager"
    try:
        return svc.approve_leave(id, approved_by)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# 4. SALARY STRUCTURES & PAYROLL

@router.post("/salary-structures", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_salary_structure(
    payload: CreateSalaryStructureRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager", "Payroll Manager"]))
):
    svc = SalaryStructureService(uow)
    return svc.create_salary_structure(payload.structure_name, payload.code)


@router.post("/employee-salaries", response_model=dict, status_code=status.HTTP_201_CREATED)
def assign_salary(
    payload: AssignSalaryRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager", "Payroll Manager"]))
):
    svc = SalaryStructureService(uow)
    return svc.assign_salary(payload.employee_id, payload.structure_id, payload.basic_pay, payload.hra, payload.special_allowance)


@router.post("/payroll/generate", response_model=dict, status_code=status.HTTP_201_CREATED)
def generate_payroll_run(
    payload: GeneratePayrollRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager", "Payroll Manager"]))
):
    svc = PayrollService(uow)
    try:
        return svc.generate_payroll_run(payload.period_year, payload.period_month)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/payroll/{id}/approve", response_model=dict)
def approve_payroll_run(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager", "Payroll Manager", "Principal"]))
):
    svc = PayrollService(uow)
    approved_by = claims.get("sub") or claims.get("user_id") or "payroll_manager"
    try:
        return svc.approve_payroll_run(id, approved_by)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# 5. LOANS & ADVANCES

@router.post("/loans", response_model=dict, status_code=status.HTTP_201_CREATED)
def issue_loan(
    payload: IssueLoanRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager", "Payroll Manager"]))
):
    svc = LoanService(uow)
    return svc.issue_loan(payload.employee_id, payload.principal_amount, payload.monthly_emi)


@router.post("/advances", response_model=dict, status_code=status.HTTP_201_CREATED)
def issue_advance(
    payload: IssueAdvanceRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager", "Payroll Manager"]))
):
    svc = AdvanceService(uow)
    return svc.issue_advance(payload.employee_id, payload.advance_amount)


# 6. RECRUITMENT, TRAINING, PERFORMANCE, EXIT, ANALYTICS, & ESS

@router.post("/recruitment/openings", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_opening(
    payload: CreateOpeningRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager"]))
):
    svc = RecruitmentService(uow)
    return svc.create_opening(payload.title, payload.department_id, payload.vacancies)


@router.post("/training", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_training_program(
    payload: CreateTrainingRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager"]))
):
    svc = TrainingService(uow)
    return svc.create_program(payload.title, payload.trainer_name, payload.start_date, payload.end_date)


@router.post("/performance/reviews", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_performance_review(
    payload: CreatePerformanceReviewRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager", "Department Head"]))
):
    svc = PerformanceService(uow)
    return svc.create_review(payload.employee_id, payload.reviewer_id, payload.rating_score, payload.comments)


@router.post("/exit/requests", response_model=dict, status_code=status.HTTP_201_CREATED)
def request_exit(
    payload: CreateExitRequest,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ExitService(uow)
    return svc.request_exit(payload.employee_id, payload.reason)


@router.get("/analytics/dashboard", response_model=dict)
def get_analytics_dashboard(
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(require_role(["Super Admin", "admin", "HR Manager", "Principal"]))
):
    svc = AnalyticsService(uow)
    return svc.get_dashboard_analytics()


@router.get("/portal/employee/{id}", response_model=dict)
def get_employee_portal_data(
    id: str,
    uow: UnitOfWork = Depends(get_uow),
    claims: dict = Depends(get_current_claims)
):
    svc = ESSService(uow)
    return svc.get_employee_portal_data(id)
