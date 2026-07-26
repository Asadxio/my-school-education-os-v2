from src.shared.events.consumer import EventConsumer
from src.shared.events.envelope import EventEnvelope
from src.domain.finance.domain.services import FinanceService
from src.shared.events.registry import register_consumer

@register_consumer("StudentCreated", version="v1")
@register_consumer("StudentAdmitted", version="v1")
@register_consumer("CourseEnrolled", version="v1")
@register_consumer("TenantProvisioned", version="v1")
class FinanceEventConsumer(EventConsumer):
    def __init__(self, session, finance_service: FinanceService = None):
        super().__init__(session)
        if finance_service is None:
            from src.domain.finance.infrastructure.repositories import FinanceRepository
            finance_service = FinanceService(FinanceRepository(session))
        self.finance_service = finance_service

    def handle(self, event: EventEnvelope):
        correlation_id = event.metadata.correlation_id

        if event.event_type == "StudentCreated":
            self.finance_service.handle_student_created(event)
        elif event.event_type == "StudentAdmitted":
            student_id = event.payload["student_id"]
            self.finance_service.generate_invoice(
                student_id=student_id,
                amount=500.00,
                reason="Admission Fee",
                correlation_id=correlation_id
            )

        elif event.event_type == "CourseEnrolled":
            student_id = event.payload["student_id"]
            course_id = event.payload["course_id"]
            # Generate a course tuition invoice
            self.finance_service.generate_invoice(
                student_id=student_id,
                amount=1200.00,
                reason=f"Tuition Fee for Course {course_id}",
                correlation_id=correlation_id
            )
        elif event.event_type == "TenantProvisioned":
            tenant_id = event.payload["tenant_id"]
            db = self.session
            
            # Idempotent check
            from src.domain.finance.infrastructure.models import FeeCategoryDB
            existing = db.query(FeeCategoryDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).first()
            if existing:
                return
                
            from datetime import datetime
            import uuid
            now = datetime.utcnow()
            tuition_fee = FeeCategoryDB(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                name="Tuition Fee",
                description="Standard term tuition fees",
                created_at=now,
                updated_at=now
            )
            db.add(tuition_fee)
            db.flush()
        else:
            # Not interested in this event
            pass
