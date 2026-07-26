from sqlalchemy.orm import Session
from src.domain.finance.domain.models import Invoice, Payment
from src.domain.finance.infrastructure.models import InvoiceModel, PaymentModel
from src.shared.events.outbox import OutboxMessage
from src.shared.events.envelope import EventEnvelope

class FinanceRepository:
    def __init__(self, session: Session):
        self.session = session

    def is_event_processed(self, event_id: str, consumer: str) -> bool:
        from src.shared.events.inbox import InboxMessage
        return self.session.query(InboxMessage).filter_by(
            id=event_id, consumer=consumer
        ).first() is not None

    def get_account_by_student(self, student_id: str):
        from src.domain.finance.infrastructure.models import StudentAccountModel
        from src.domain.finance.domain.models import StudentAccount
        model = self.session.query(StudentAccountModel).filter_by(student_id=student_id).first()
        if not model:
            return None
        return StudentAccount(
            id=model.id,
            student_id=model.student_id,
            balance=model.balance,
            created_at=model.created_at
        )

    def save_billing_and_ack(self, account, invoice, inbox_msg, outbox_events):
        from src.domain.finance.infrastructure.models import StudentAccountModel, InvoiceModel
        
        acc_model = self.session.query(StudentAccountModel).filter_by(id=account.id).first()
        if not acc_model:
            acc_model = StudentAccountModel(id=account.id, student_id=account.student_id, balance=account.balance, created_at=account.created_at)
            self.session.add(acc_model)
        else:
            acc_model.balance = account.balance
            
        inv_model = InvoiceModel(
            id=invoice.id,
            student_id=invoice.student_id,
            amount=invoice.amount,
            reason=invoice.reason,
            generated_at=invoice.generated_at
        )
        self.session.add(inv_model)
        self.session.add(inbox_msg)
        
        for event in outbox_events:
            outbox_msg = OutboxMessage(
                id=event.metadata.event_id,
                topic=event.topic,
                event_type=event.event_type,
                payload=event.payload
            )
            self.session.add(outbox_msg)
            
        self.session.commit()

    def create_account_and_assess_fee(self, account, invoice, inbox_msg_model, outbox_event):
        from src.domain.finance.infrastructure.models import StudentAccountModel, InvoiceModel
        from src.shared.events.outbox import OutboxMessage
        
        acc_model = StudentAccountModel(
            id=account.id,
            student_id=account.student_id,
            balance=account.balance,
            created_at=account.created_at
        )
        inv_model = InvoiceModel(
            id=invoice.id,
            student_id=invoice.student_id,
            amount=invoice.amount,
            reason=invoice.reason,
            generated_at=invoice.generated_at
        )
        outbox_msg = OutboxMessage(
            id=outbox_event.metadata.event_id,
            topic=outbox_event.topic,
            event_type=outbox_event.event_type,
            payload=__import__("json").loads(outbox_event.json())
        )
        self.session.add(acc_model)
        self.session.add(inv_model)
        self.session.add(inbox_msg_model)
        self.session.add(outbox_msg)
        self.session.commit()

    def generate_invoice(self, invoice: Invoice, event: EventEnvelope):
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        model = InvoiceModel(
            id=invoice.id,
            tenant_id=tenant_id,
            student_id=invoice.student_id,
            amount=invoice.amount,
            reason=invoice.reason,
            generated_at=invoice.generated_at
        )
        outbox_msg = OutboxMessage(
            id=event.metadata.event_id,
            topic=event.topic,
            event_type=event.event_type,
            payload=__import__("json").loads(event.json())
        )
        self.session.add(model)
        self.session.add(outbox_msg)
        self.session.commit()

    def get_invoice(self, invoice_id: str) -> Invoice:
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(InvoiceModel).filter(
            InvoiceModel.id == invoice_id,
            InvoiceModel.tenant_id == tenant_id
        ).first()
        if not model:
            return None
        return Invoice(
            id=model.id, 
            student_id=model.student_id, 
            amount=model.amount, 
            reason=model.reason, 
            generated_at=model.generated_at
        )

    def list_invoices(self) -> list[Invoice]:
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        models = self.session.query(InvoiceModel).filter(
            InvoiceModel.tenant_id == tenant_id
        ).all()
        return [
            Invoice(
                id=m.id,
                student_id=m.student_id,
                amount=m.amount,
                reason=m.reason,
                generated_at=m.generated_at
            ) for m in models
        ]

    def update_invoice(self, invoice: Invoice, event: EventEnvelope):
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(InvoiceModel).filter(
            InvoiceModel.id == invoice.id,
            InvoiceModel.tenant_id == tenant_id
        ).first()
        if not model:
            return False
        model.amount = invoice.amount
        model.reason = invoice.reason
        outbox_msg = OutboxMessage(
            id=event.metadata.event_id,
            topic=event.topic,
            event_type=event.event_type,
            payload=__import__("json").loads(event.json())
        )
        self.session.add(outbox_msg)
        self.session.commit()
        return True

    def delete_invoice(self, invoice_id: str, event: EventEnvelope) -> bool:
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(InvoiceModel).filter(
            InvoiceModel.id == invoice_id,
            InvoiceModel.tenant_id == tenant_id
        ).first()
        if not model:
            return False
        self.session.delete(model)
        outbox_msg = OutboxMessage(
            id=event.metadata.event_id,
            topic=event.topic,
            event_type=event.event_type,
            payload=__import__("json").loads(event.json())
        )
        self.session.add(outbox_msg)
        self.session.commit()
        return True

    def receive_payment(self, payment: Payment, event: EventEnvelope):
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        model = PaymentModel(
            id=payment.id,
            tenant_id=tenant_id,
            invoice_id=payment.invoice_id,
            amount=payment.amount,
            received_at=payment.received_at
        )
        outbox_msg = OutboxMessage(
            id=event.metadata.event_id,
            topic=event.topic,
            event_type=event.event_type,
            payload=__import__("json").loads(event.json())
        )
        self.session.add(model)
        self.session.add(outbox_msg)
        self.session.commit()

    def get_payment(self, payment_id: str) -> Payment | None:
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(PaymentModel).filter(
            PaymentModel.id == payment_id,
            PaymentModel.tenant_id == tenant_id
        ).first()
        if not model:
            return None
        return Payment(
            id=model.id,
            invoice_id=model.invoice_id,
            amount=model.amount,
            received_at=model.received_at
        )

    def list_payments(self) -> list[Payment]:
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        models = self.session.query(PaymentModel).filter(
            PaymentModel.tenant_id == tenant_id
        ).all()
        return [
            Payment(
                id=m.id,
                invoice_id=m.invoice_id,
                amount=m.amount,
                received_at=m.received_at
            ) for m in models
        ]

    def update_payment(self, payment: Payment, event: EventEnvelope) -> bool:
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(PaymentModel).filter(
            PaymentModel.id == payment.id,
            PaymentModel.tenant_id == tenant_id
        ).first()
        if not model:
            return False
        model.amount = payment.amount
        outbox_msg = OutboxMessage(
            id=event.metadata.event_id,
            topic=event.topic,
            event_type=event.event_type,
            payload=__import__("json").loads(event.json())
        )
        self.session.add(outbox_msg)
        self.session.commit()
        return True

    def delete_payment(self, payment_id: str, event: EventEnvelope) -> bool:
        from src.shared.auth.tenant import TenantContext
        tenant_id = TenantContext.get_tenant_id()
        model = self.session.query(PaymentModel).filter(
            PaymentModel.id == payment_id,
            PaymentModel.tenant_id == tenant_id
        ).first()
        if not model:
            return False
        self.session.delete(model)
        outbox_msg = OutboxMessage(
            id=event.metadata.event_id,
            topic=event.topic,
            event_type=event.event_type,
            payload=__import__("json").loads(event.json())
        )
        self.session.add(outbox_msg)
        self.session.commit()
        return True
