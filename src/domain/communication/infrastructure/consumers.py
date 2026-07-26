from src.shared.events.consumer import EventConsumer
from src.shared.events.envelope import EventEnvelope
from src.domain.communication.application.services import CommunicationService
from src.shared.events.registry import register_consumer

@register_consumer("FeeAssessed", version="v1")
@register_consumer("PaymentReceived", version="v1")
@register_consumer("AttendanceMarked", version="v1")
@register_consumer("TenantProvisioned", version="v1")
class CommunicationEventConsumer(EventConsumer):
    def __init__(self, session, communication_service: CommunicationService = None):
        super().__init__(session)
        if communication_service is None:
            communication_service = CommunicationService(session)
        self.communication_service = communication_service

    def handle(self, event: EventEnvelope):
        correlation_id = event.metadata.correlation_id

        if event.event_type == "FeeAssessed":
            student_id = event.payload["student_id"]
            amount = event.payload["amount"]
            
            self.communication_service.handle_fee_assessed(event)

        elif event.event_type == "PaymentReceived":
            invoice_id = event.payload["invoice_id"]
            amount = event.payload["amount"]
            
            # Send notification to the generic finance admin role
            self.communication_service.send_message(
                recipient_id="role:finance_admin",
                channel="EMAIL",
                subject="Payment Received",
                body=f"Payment of ${amount:.2f} received for invoice {invoice_id}.",
                correlation_id=correlation_id
            )
            
        elif event.event_type == "AttendanceMarked":
            status = event.payload["status"]
            if status == "ABSENT":
                student_id = event.payload["student_id"]
                course_id = event.payload["course_id"]
                date_marked = event.payload["date"]
                
                self.communication_service.send_message(
                    recipient_id=student_id,
                    channel="SMS",
                    subject="Attendance Alert",
                    body=f"You were marked ABSENT for course {course_id} on {date_marked}.",
                    correlation_id=correlation_id
                )
        elif event.event_type == "TenantProvisioned":
            tenant_id = event.payload["tenant_id"]
            db = self.session
            
            # Idempotent check
            from src.domain.communication.infrastructure.models import NotificationTemplateModel
            from src.shared.domain.enums import NotificationEventType, NotificationChannel
            existing = db.query(NotificationTemplateModel).execution_options(include_deleted=True).filter_by(tenant_id=tenant_id).first()
            if existing:
                return
                
            import uuid
            default_template = NotificationTemplateModel(
                id=str(uuid.uuid4()),
                tenant_id=tenant_id,
                event_type=NotificationEventType.FEE_REMINDER,
                name="Welcome Message",
                title_template="Welcome to {school_name}",
                body_template="Dear {recipient_name}, welcome to the new portal for {school_name}!",
                channel=NotificationChannel.IN_APP,
                is_active=True
            )
            db.add(default_template)
            db.flush()
