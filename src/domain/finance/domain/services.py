from src.domain.finance.domain.models import Invoice, Payment
from src.domain.finance.infrastructure.repositories import FinanceRepository
import uuid

class FinanceService:
    def __init__(self, repo: FinanceRepository):
        self.repo = repo
        self.repository = repo  # Alias for handle_student_created

    def handle_student_created(self, event) -> None:
        from src.domain.finance.domain.models import StudentAccount
        from src.domain.finance.domain.events import create_fee_assessed_event
        from src.shared.events.inbox import InboxMessage
        from datetime import datetime, UTC
        import logging
        logger = logging.getLogger(__name__)
        
        payload = event.payload
        student_id = payload.get("student_id")

        # Guard: skip silently if student_id is absent or None (malformed event)
        if not student_id:
            logger.warning(
                "handle_student_created: received event with missing student_id — skipping. "
                "event_id=%s", getattr(event.metadata, "event_id", "?")
            )
            return
        
        # 1. Create Student Account
        account = StudentAccount(student_id=student_id)
        
        # 2. Initial Fee Assessment
        fee_amount = 500.00 # Base fee for example purposes
        fee_desc = "Initial Enrollment Fee"
        assessment = account.assess_fee(amount=fee_amount, description=fee_desc)

        # 3. Idempotency Inbox Record
        inbox_msg = InboxMessage(
            id=event.metadata.event_id,
            consumer="finance",
            topic=event.topic,
            event_type=event.event_type,
            payload=payload,
            processed_at=datetime.now(UTC)
        )

        # 4. Emit FeeAssessed Event
        outbox_event = create_fee_assessed_event(
            account_id=account.id,
            student_id=student_id,
            amount=fee_amount,
            description=fee_desc,
            correlation_id=event.metadata.correlation_id
        )

        # 5. Save all atomically
        self.repository.create_account_and_assess_fee(account, assessment, inbox_msg, outbox_event)

    def generate_invoice(self, student_id: str, amount: float, reason: str, correlation_id: str) -> Invoice:
        if amount <= 0:
            raise ValueError("Invoice amount must be positive")
            
        invoice = Invoice(
            id=str(uuid.uuid4()), 
            student_id=student_id, 
            amount=amount, 
            reason=reason
        )
        event = invoice.create_invoice_generated_event(correlation_id=correlation_id)
        self.repo.generate_invoice(invoice, event)
        return invoice

    def receive_payment(self, invoice_id: str, amount: float, correlation_id: str) -> Payment:
        invoice = self.repo.get_invoice(invoice_id)
        if not invoice:
            raise ValueError(f"Invoice {invoice_id} not found")
            
        if amount <= 0:
            raise ValueError("Payment amount must be positive")
            
        payment = Payment(id=str(uuid.uuid4()), invoice_id=invoice_id, amount=amount)
        event = payment.create_payment_received_event(correlation_id=correlation_id)
        self.repo.receive_payment(payment, event)
        return payment
