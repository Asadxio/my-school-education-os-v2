from dataclasses import dataclass, field
import uuid
from datetime import datetime, UTC
from src.shared.events.envelope import EventEnvelope

@dataclass
class StudentAccount:
    student_id: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    balance: float = 0.0
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def assess_fee(self, amount: float, description: str):
        self.balance += amount
        return Invoice(
            id=str(uuid.uuid4()),
            student_id=self.student_id,
            amount=amount,
            reason=description
        )

@dataclass
class Invoice:
    id: str
    student_id: str
    amount: float
    reason: str
    generated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def create_invoice_generated_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="InvoiceGenerated",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "invoice_id": self.id,
                "student_id": self.student_id,
                "amount": self.amount,
                "reason": self.reason
            }
        )

    def create_invoice_updated_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="InvoiceUpdated",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "invoice_id": self.id,
                "student_id": self.student_id,
                "amount": self.amount,
                "reason": self.reason
            }
        )

    def create_invoice_deleted_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="InvoiceDeleted",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "invoice_id": self.id
            }
        )

@dataclass
class Payment:
    id: str
    invoice_id: str
    amount: float
    received_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def create_payment_received_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="PaymentReceived",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "payment_id": self.id,
                "invoice_id": self.invoice_id,
                "amount": self.amount
            }
        )

    def create_payment_updated_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="PaymentUpdated",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "payment_id": self.id,
                "invoice_id": self.invoice_id,
                "amount": self.amount
            }
        )

    def create_payment_deleted_event(self, correlation_id: str) -> EventEnvelope:
        return EventEnvelope.create(
            event_type="PaymentDeleted",
            aggregate_id=self.id,
            correlation_id=correlation_id,
            payload={
                "payment_id": self.id
            }
        )
