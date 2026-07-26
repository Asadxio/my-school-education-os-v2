import json
import logging
import asyncio
from datetime import datetime, timedelta, UTC
from decimal import Decimal
from typing import Dict, Any, Optional

from sqlalchemy.orm import Session
from src.shared.events.outbox import SessionLocal
from src.shared.events.audit import AuditLog
from src.domain.billing.infrastructure.models import SaaSWebhookEventDB, TenantSubscriptionDB, SaaSInvoiceDB, SaaSCreditNoteDB, SaaSDebitNoteDB, SaaSRefundDB
from src.domain.billing.presentation.event_queue import get_event_queue
from src.domain.billing.presentation.state_machine import SubscriptionStateMachine
from src.domain.billing.presentation.payment_provider import PaymentProviderFactory

logger = logging.getLogger(__name__)

class PDFGenerator:
    @staticmethod
    def generate_pdf(doc_type: str, doc_number: str, details: Dict[str, Any]) -> str:
        """Simulate generating a production-quality PDF invoice/receipt/credit note."""
        pdf_path = f"/static/billing/docs/{doc_type.lower()}_{doc_number}.pdf"
        logger.info(f"[PDF GENERATOR] Generated production {doc_type} PDF: {pdf_path} with details: {details}")
        return pdf_path

class WebhookPipeline:
    def __init__(self, queue_provider: str = "asyncio"):
        self.queue = get_event_queue(queue_provider)
        self._running = False
        self._shutdown_event = asyncio.Event()

    async def ingest_webhook(self, db: Session, provider: str, event_id: str, event_type: str, raw_payload: bytes, signature: str, secret: str) -> bool:
        """
        Verify signature, persist event to database, queue event, and return 200 OK instantly.
        """
        # 1. Verify webhook signature
        payment_provider = PaymentProviderFactory.get_provider(provider)
        if not payment_provider.verify_webhook_signature(raw_payload, signature, secret):
            logger.warning(f"[WEBHOOK PIPELINE] Webhook signature verification failed for provider {provider}")
            return False

        # 2. Check for event idempotency
        existing = db.query(SaaSWebhookEventDB).filter_by(event_id=event_id).first()
        if existing:
            logger.info(f"[WEBHOOK PIPELINE] Duplicate webhook event {event_id} from provider {provider}. Ignoring.")
            return True

        # 3. Persist Event
        parsed_payload = json.loads(raw_payload.decode("utf-8"))
        event_record = SaaSWebhookEventDB(
            provider=provider,
            event_id=event_id,
            event_type=event_type,
            payload=parsed_payload,
            status="PENDING"
        )
        db.add(event_record)
        db.commit()
        db.refresh(event_record)

        # 4. Push to Queue
        await self.queue.publish("billing_webhook_events", {"webhook_event_id": event_record.id})
        return True

    async def start(self):
        """Start the background consumer worker loop."""
        self._running = True
        await self.queue.subscribe("billing_webhook_events", self._process_queued_event)
        await self.queue.start()
        logger.info("[WEBHOOK PIPELINE] Queue worker started.")

    async def stop(self):
        """Gracefully shut down queue worker."""
        self._running = False
        await self.queue.stop()
        logger.info("[WEBHOOK PIPELINE] Queue worker gracefully shut down.")

    async def _process_queued_event(self, payload: Dict[str, Any]):
        """Background worker thread processing events."""
        event_record_id = payload.get("webhook_event_id")
        
        # Open separate session context to isolate transaction
        db = SessionLocal()
        try:
            event = db.query(SaaSWebhookEventDB).filter_by(id=event_record_id).first()
            if not event or event.status == "PROCESSED":
                return

            logger.info(f"[WEBHOOK PIPELINE] Processing webhook event {event.event_id} (type: {event.event_type})")
            
            # Execute processing logic
            success = await self._execute_billing_transitions(db, event)
            
            if success:
                event.status = "PROCESSED"
                event.processed_at = datetime.now(UTC)
                
                # Emit Notifications / Audit Logs
                audit = AuditLog(
                    tenant_id="platform",
                    user_id="webhook_pipeline",
                    entity_name="SaaSWebhookEventDB",
                    entity_id=event.id,
                    action="PROCESS_WEBHOOK",
                    changes=json.dumps({"event_type": event.event_type, "event_id": event.event_id})
                )
                db.add(audit)
            else:
                event.status = "FAILED"
                event.error_message = "Processing logic returned unsuccessful result"
                
            db.commit()
        except Exception as e:
            logger.error(f"[WEBHOOK PIPELINE] Failed to process event {event_record_id}: {e}")
            db.rollback()
            # Mark status as FAILED and update error logs (Simulated DLQ redirection)
            try:
                event = db.query(SaaSWebhookEventDB).filter_by(id=event_record_id).first()
                if event:
                    event.status = "FAILED"
                    event.error_message = f"Process error: {str(e)}"
                    db.commit()
            except Exception as ddl_err:
                logger.error(f"[WEBHOOK PIPELINE] Dead letter queue logging failed: {ddl_err}")
        finally:
            db.close()

    async def _execute_billing_transitions(self, db: Session, event: SaaSWebhookEventDB) -> bool:
        """
        Billing state transition router based on event type.
        """
        evt_type = event.event_type
        data = event.payload.get("data", {})
        tenant_id = event.payload.get("tenant_id")
        
        # Find tenant's subscription
        sub = db.query(TenantSubscriptionDB).filter(
            TenantSubscriptionDB.tenant_id == tenant_id
        ).execution_options(include_deleted=True).first()

        if not sub:
            logger.error(f"[WEBHOOK PIPELINE] Subscription not found for tenant: {tenant_id}")
            return False

        if evt_type == "subscription.renewed":
            # 1. Update billing period
            sub.current_period_start = datetime.now(UTC)
            # Default to 30 days renewal
            sub.current_period_end = datetime.now(UTC) + timedelta(days=30)
            SubscriptionStateMachine.transition_to(sub, SubscriptionStateMachine.ACTIVE)
            
            # Generate immutable receipt invoice
            invoice_num = f"INV-{datetime.now().year}-{str(uuid.uuid4().int)[:6]}"
            new_invoice = SaaSInvoiceDB(
                invoice_number=invoice_num,
                tenant_id=tenant_id,
                status="PAID",
                subtotal=Decimal("49.00"),
                total_amount=Decimal("49.00"),
                currency="USD",
                billing_period_start=sub.current_period_start,
                billing_period_end=sub.current_period_end,
                due_date=sub.current_period_end,
                paid_at=datetime.now(UTC)
            )
            db.add(new_invoice)
            db.commit()
            new_invoice.pdf_url = PDFGenerator.generate_pdf("INVOICE", invoice_num, {"amount": 49.00, "status": "PAID"})
            return True
            
        elif evt_type == "subscription.payment_failed":
            # Transition to GRACE_PERIOD giving 7 days
            sub.grace_period_ends_at = datetime.now(UTC) + timedelta(days=7)
            SubscriptionStateMachine.transition_to(sub, SubscriptionStateMachine.GRACE_PERIOD)
            return True
            
        elif evt_type == "subscription.cancelled":
            # Transition to EXPIRED immediately on cancellation period end
            SubscriptionStateMachine.transition_to(sub, SubscriptionStateMachine.EXPIRED)
            sub.cancelled_at = datetime.now(UTC)
            return True

        elif evt_type == "subscription.suspended":
            SubscriptionStateMachine.transition_to(sub, SubscriptionStateMachine.SUSPENDED)
            sub.suspended_at = datetime.now(UTC)
            return True

        elif evt_type == "subscription.refunded":
            ref_amount = Decimal(str(data.get("amount", "0.00")))
            invoice_id = data.get("invoice_id")
            
            # Create Credit Note to balance immutable invoice
            cn_num = f"CN-{datetime.now().year}-{str(uuid.uuid4().int)[:6]}"
            credit_note = SaaSCreditNoteDB(
                credit_note_number=cn_num,
                invoice_id=invoice_id,
                amount=ref_amount,
                reason="Customer subscription refund request"
            )
            db.add(credit_note)
            db.commit()
            PDFGenerator.generate_pdf("CREDIT_NOTE", cn_num, {"amount": ref_amount})
            return True

        return False
