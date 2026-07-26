import uuid

from src.domain.hr.domain.models import Employee
from src.domain.hr.infrastructure.repositories import HRRepository


class HRService:
    def __init__(self, repo: HRRepository):
        self.repo = repo

    def hire_employee(
        self,
        first_name: str,
        last_name: str,
        email: str,
        department: str,
        designation: str,
        correlation_id: str,
    ) -> Employee:
        emp = Employee(
            id=str(uuid.uuid4()),
            first_name=first_name,
            last_name=last_name,
            email=email,
            department=department,
            designation=designation,
            status="active",
        )
        event = emp.create_hired_event(correlation_id)
        self.repo.save(emp, event)
        return emp

    def get_employee(self, employee_id: str) -> Employee | None:
        return self.repo.get_by_id(employee_id)

    def list_employees(self) -> list[Employee]:
        return self.repo.list_all()

    def update_employee(
        self,
        employee_id: str,
        first_name: str,
        last_name: str,
        email: str,
        department: str,
        designation: str,
        status: str,
        correlation_id: str,
    ) -> Employee | None:
        emp = self.repo.get_by_id(employee_id)
        if not emp:
            return None
        emp.first_name  = first_name
        emp.last_name   = last_name
        emp.email       = email
        emp.department  = department
        emp.designation = designation
        emp.status      = status
        event = emp.create_updated_event(correlation_id)
        self.repo.save(emp, event)
        return emp

    def terminate_employee(self, employee_id: str, correlation_id: str) -> bool:
        emp = self.repo.get_by_id(employee_id)
        if not emp:
            return False
        event = emp.create_terminated_event(correlation_id)
        return self.repo.delete(employee_id, event)
