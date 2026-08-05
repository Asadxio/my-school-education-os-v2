from src.shared.events.consumer import EventConsumer
from src.shared.events.envelope import EventEnvelope
from src.domain.finance.domain.services import FinanceService
from src.shared.events.registry import register_consumer
import logging

logger = logging.getLogger(__name__)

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
            from src.domain.finance.infrastructure.models import FeeCategoryDB, FeePlanDB, FeePlanItemDB
            existing = db.query(FeeCategoryDB).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).first()
            if existing:
                logger.info(f"Finance already provisioned for tenant {tenant_id}. Skipping.")
                return
                
            from datetime import datetime
            import uuid
            now = datetime.utcnow()
            
            finance_data = event.payload.get("finance_data")
            if finance_data:
                logger.info(f"Seeding Finance from wizard config for tenant {tenant_id}")
                
                # Seed Fee Categories
                cat_id_map = {}
                for cc in finance_data.get("categories", []):
                    fc = FeeCategoryDB(
                        id=cc.get("target_id") or str(uuid.uuid4()),
                        tenant_id=tenant_id,
                        name=cc.get("name"),
                        description=cc.get("description"),
                        created_at=now,
                        updated_at=now
                    )
                    db.add(fc)
                    db.flush()
                    cat_id_map[cc.get("id")] = fc.id
                    
                # Seed Fee Plans
                for pc in finance_data.get("plans", []):
                    total_amount = sum(item.get("amount", 0.0) for item in pc.get("items", []))
                    
                    fp = FeePlanDB(
                        id=pc.get("target_id") or str(uuid.uuid4()),
                        tenant_id=tenant_id,
                        name=pc.get("name"),
                        description=pc.get("description"),
                        total_amount=float(total_amount),
                        created_at=now,
                        updated_at=now
                    )
                    db.add(fp)
                    db.flush()
                    
                    for ic in pc.get("items", []):
                        item = FeePlanItemDB(
                            id=ic.get("target_id") or str(uuid.uuid4()),
                            tenant_id=tenant_id,
                            fee_plan_id=fp.id,
                            fee_category_id=ic.get("fee_category_id"),
                            amount=float(ic.get("amount")),
                            due_date=datetime.fromisoformat(ic.get("due_date")),
                            created_at=now,
                            updated_at=now
                        )
                        db.add(item)
            else:
                logger.info(f"Seeding default generic finance for tenant {tenant_id}")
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
