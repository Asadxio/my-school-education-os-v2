import uuid

from fastapi import APIRouter, Depends, HTTPException, Header
from opentelemetry import trace

from src.domain.hr.application.services import HRService
from src.domain.hr.presentation.schemas import (
    EmployeeResponse,
    HireEmployeeRequest,
    UpdateEmployeeRequest,
)
from src.shared.auth.dependencies import require_role

router = APIRouter(prefix="/api/v1/hr", tags=["HR"])
tracer = trace.get_tracer("hr_service")


from sqlalchemy.orm import Session
from src.shared.events.outbox import SessionLocal
from src.domain.hr.infrastructure.repositories import HRRepository

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def get_service(db: Session = Depends(get_db)) -> HRService:
    repo = HRRepository(db)
    return HRService(repo)



# ── Employees ─────────────────────────────────────────────────────────────────

@router.post(
    "/employees",
    response_model=EmployeeResponse,
    dependencies=[Depends(require_role("hr_manager"))],
    status_code=201,
)
def hire_employee(
    req: HireEmployeeRequest,
    service: HRService = Depends(get_service),
    x_correlation_id: str = Header(default_factory=lambda: str(uuid.uuid4())),
):
    with tracer.start_as_current_span("hire_employee") as span:
        span.set_attribute("correlation_id", x_correlation_id)
        emp = service.hire_employee(
            first_name=req.first_name,
            last_name=req.last_name,
            email=req.email,
            department=req.department,
            designation=req.designation,
            correlation_id=x_correlation_id,
        )
        return EmployeeResponse(
            id=emp.id,
            first_name=emp.first_name,
            last_name=emp.last_name,
            email=emp.email,
            department=emp.department,
            designation=emp.designation,
            status=emp.status,
        )


@router.get(
    "/employees",
    response_model=list[EmployeeResponse],
    dependencies=[Depends(require_role("hr_manager"))],
)
def list_employees(service: HRService = Depends(get_service)):
    with tracer.start_as_current_span("list_employees"):
        emps = service.list_employees()
        return [
            EmployeeResponse(
                id=e.id,
                first_name=e.first_name,
                last_name=e.last_name,
                email=e.email,
                department=e.department,
                designation=e.designation,
                status=e.status,
            )
            for e in emps
        ]


@router.get(
    "/employees/{employee_id}",
    response_model=EmployeeResponse,
    dependencies=[Depends(require_role("hr_manager"))],
)
def get_employee(employee_id: str, service: HRService = Depends(get_service)):
    with tracer.start_as_current_span("get_employee"):
        emp = service.get_employee(employee_id)
        if not emp:
            raise HTTPException(status_code=404, detail="Employee not found")
        return EmployeeResponse(
            id=emp.id,
            first_name=emp.first_name,
            last_name=emp.last_name,
            email=emp.email,
            department=emp.department,
            designation=emp.designation,
            status=emp.status,
        )


@router.put(
    "/employees/{employee_id}",
    response_model=EmployeeResponse,
    dependencies=[Depends(require_role("hr_manager"))],
)
def update_employee(
    employee_id: str,
    req: UpdateEmployeeRequest,
    service: HRService = Depends(get_service),
    x_correlation_id: str = Header(default_factory=lambda: str(uuid.uuid4())),
):
    with tracer.start_as_current_span("update_employee"):
        emp = service.update_employee(
            employee_id=employee_id,
            first_name=req.first_name,
            last_name=req.last_name,
            email=req.email,
            department=req.department,
            designation=req.designation,
            status=req.status,
            correlation_id=x_correlation_id,
        )
        if not emp:
            raise HTTPException(status_code=404, detail="Employee not found")
        return EmployeeResponse(
            id=emp.id,
            first_name=emp.first_name,
            last_name=emp.last_name,
            email=emp.email,
            department=emp.department,
            designation=emp.designation,
            status=emp.status,
        )


@router.delete(
    "/employees/{employee_id}",
    dependencies=[Depends(require_role("hr_manager"))],
)
def terminate_employee(
    employee_id: str,
    service: HRService = Depends(get_service),
    x_correlation_id: str = Header(default_factory=lambda: str(uuid.uuid4())),
):
    with tracer.start_as_current_span("terminate_employee"):
        ok = service.terminate_employee(employee_id, x_correlation_id)
        if not ok:
            raise HTTPException(status_code=404, detail="Employee not found")
        return {"status": "terminated"}
