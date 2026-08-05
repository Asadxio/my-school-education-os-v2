import json as _json
from sqlalchemy.orm import Session
from datetime import datetime, UTC

from src.domain.hr.domain.models import Employee
from src.domain.hr.infrastructure.models import EmployeeModel
from src.shared.auth.tenant import TenantContext
from src.shared.events.envelope import EventEnvelope
from src.shared.events.outbox import OutboxMessage


class HRRepository:
    def __init__(self, session: Session):
        self.session = session

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _to_domain(m: EmployeeModel) -> Employee:
        return Employee(
            id=m.id,
            first_name=m.first_name,
            last_name=m.last_name,
            email=m.email,
            department=m.department,
            designation=m.designation,
            status=m.status,
        )

    @staticmethod
    def _outbox(event: EventEnvelope) -> OutboxMessage:
        return OutboxMessage(
            id=event.metadata.event_id,
            topic=event.topic,
            event_type=event.event_type,
            payload=_json.loads(event.json()),
        )

    # ── Employees ─────────────────────────────────────────────────────────────

    def save(self, emp: Employee, event: EventEnvelope | None = None) -> None:
        """Upsert employee row; EnterpriseBase do_orm_execute auto-scopes to tenant."""
        model = self.session.query(EmployeeModel).filter(
            EmployeeModel.id == emp.id
        ).first()

        if not model:
            model = EmployeeModel(id=emp.id)
            self.session.add(model)

        model.first_name  = emp.first_name
        model.last_name   = emp.last_name
        model.email       = emp.email
        model.department  = emp.department
        model.designation = emp.designation
        model.status      = emp.status

        if event:
            self.session.add(self._outbox(event))

        self.session.commit()

    def get_by_id(self, employee_id: str) -> Employee | None:
        model = self.session.query(EmployeeModel).filter(
            EmployeeModel.id == employee_id,
            EmployeeModel.is_deleted == False
        ).first()
        return self._to_domain(model) if model else None

    def list_all(self) -> list[Employee]:
        tenant_id = TenantContext.get_tenant_id()
        return [self._to_domain(m) for m in self.session.query(EmployeeModel).filter(
            EmployeeModel.is_deleted == False, 
            EmployeeModel.tenant_id == tenant_id
        ).all()]

    def delete(self, employee_id: str, event: EventEnvelope) -> bool:
        model = self.session.query(EmployeeModel).filter(
            EmployeeModel.id == employee_id
        ).first()
        if not model:
            return False
        model.is_deleted = True
        model.deleted_at = datetime.now(UTC)
        self.session.add(self._outbox(event))
        self.session.commit()
        return True
