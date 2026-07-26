import abc
import hashlib
import hmac
import uuid
import logging
from decimal import Decimal
from typing import Dict, Any, Optional
from sqlalchemy.orm import Session
from src.domain.billing.infrastructure.models import SaaSRefundDB, SaaSInvoiceDB

logger = logging.getLogger(__name__)

class IPaymentProvider(abc.ABC):
    @abc.abstractmethod
    async def create_subscription(self, tenant_id: str, plan_code: str, amount: Decimal, currency: str) -> Dict[str, Any]:
        """Create subscription record in provider's system."""
        pass

    @abc.abstractmethod
    async def cancel_subscription(self, provider_sub_id: str) -> bool:
        """Cancel subscription in provider's system."""
        pass

    @abc.abstractmethod
    def verify_webhook_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """Verify webhook signature for authenticity."""
        pass

    @abc.abstractmethod
    async def process_refund(self, provider_payment_id: str, amount: Decimal) -> Dict[str, Any]:
        """Process refund through provider's gateway."""
        pass

class StripePaymentProvider(IPaymentProvider):
    async def create_subscription(self, tenant_id: str, plan_code: str, amount: Decimal, currency: str) -> Dict[str, Any]:
        sub_id = f"sub_stripe_{uuid.uuid4().hex[:12]}"
        cust_id = f"cus_stripe_{uuid.uuid4().hex[:12]}"
        logger.info(f"[Stripe Mock] Created subscription {sub_id} for customer {cust_id}")
        return {"provider_subscription_id": sub_id, "provider_customer_id": cust_id}

    async def cancel_subscription(self, provider_sub_id: str) -> bool:
        logger.info(f"[Stripe Mock] Cancelled subscription {provider_sub_id}")
        return True

    def verify_webhook_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        """Stripe webhook signature checking mock: expect signature match or verify using hmac."""
        if not signature or not secret:
            return False
        # Calculate mock signature: hmac of payload with secret
        expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)

    async def process_refund(self, provider_payment_id: str, amount: Decimal) -> Dict[str, Any]:
        ref_id = f"re_stripe_{uuid.uuid4().hex[:12]}"
        logger.info(f"[Stripe Mock] Processed refund {ref_id} for payment {provider_payment_id} of amount {amount}")
        return {"status": "SUCCESS", "provider_refund_id": ref_id}

class RazorpayPaymentProvider(IPaymentProvider):
    async def create_subscription(self, tenant_id: str, plan_code: str, amount: Decimal, currency: str) -> Dict[str, Any]:
        sub_id = f"sub_rzp_{uuid.uuid4().hex[:12]}"
        cust_id = f"cus_rzp_{uuid.uuid4().hex[:12]}"
        logger.info(f"[Razorpay Mock] Created subscription {sub_id} for customer {cust_id}")
        return {"provider_subscription_id": sub_id, "provider_customer_id": cust_id}

    async def cancel_subscription(self, provider_sub_id: str) -> bool:
        logger.info(f"[Razorpay Mock] Cancelled subscription {provider_sub_id}")
        return True

    def verify_webhook_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        if not signature or not secret:
            return False
        expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)

    async def process_refund(self, provider_payment_id: str, amount: Decimal) -> Dict[str, Any]:
        ref_id = f"re_rzp_{uuid.uuid4().hex[:12]}"
        logger.info(f"[Razorpay Mock] Processed refund {ref_id} for payment {provider_payment_id} of amount {amount}")
        return {"status": "SUCCESS", "provider_refund_id": ref_id}

class ManualPaymentProvider(IPaymentProvider):
    async def create_subscription(self, tenant_id: str, plan_code: str, amount: Decimal, currency: str) -> Dict[str, Any]:
        sub_id = f"sub_manual_{uuid.uuid4().hex[:12]}"
        logger.info(f"[Manual Mock] Created bank transfer subscription {sub_id}")
        return {"provider_subscription_id": sub_id, "provider_customer_id": "cus_manual_none"}

    async def cancel_subscription(self, provider_sub_id: str) -> bool:
        logger.info(f"[Manual Mock] Cancelled bank transfer subscription {provider_sub_id}")
        return True

    def verify_webhook_signature(self, payload: bytes, signature: str, secret: str) -> bool:
        # Manual provider has no dynamic webhooks
        return True

    async def process_refund(self, provider_payment_id: str, amount: Decimal) -> Dict[str, Any]:
        logger.info(f"[Manual Mock] Manual refund requested for payment {provider_payment_id} of amount {amount}")
        return {"status": "SUCCESS", "provider_refund_id": f"re_manual_{uuid.uuid4().hex[:12]}"}

# Provider Registry Factory
class PaymentProviderFactory:
    _providers = {
        "stripe": StripePaymentProvider(),
        "razorpay": RazorpayPaymentProvider(),
        "manual": ManualPaymentProvider()
    }

    @classmethod
    def get_provider(cls, name: str) -> IPaymentProvider:
        name = name.lower()
        if name not in cls._providers:
            raise ValueError(f"Unsupported payment provider: {name}")
        return cls._providers[name]

class RefundEngine:
    @staticmethod
    async def initiate_refund(db: Session, invoice_id: str, amount: Decimal, provider_name: str, provider_payment_id: str) -> SaaSRefundDB:
        """
        Refund transaction with status tracking and automatic retry failure recovery.
        """
        refund_num = f"REF-{datetime.now().year}-{str(uuid.uuid4().int)[:6]}"
        
        refund_record = SaaSRefundDB(
            refund_number=refund_num,
            invoice_id=invoice_id,
            amount=amount,
            status="PENDING",
            provider_refund_id=None,
            retry_count=0
        )
        db.add(refund_record)
        db.commit()
        db.refresh(refund_record)

        provider = PaymentProviderFactory.get_provider(provider_name)
        try:
            res = await provider.process_refund(provider_payment_id, amount)
            if res.get("status") == "SUCCESS":
                refund_record.status = "SUCCESS"
                refund_record.provider_refund_id = res.get("provider_refund_id")
            else:
                refund_record.status = "FAILED"
                refund_record.error_message = "Provider failed to issue refund"
        except Exception as e:
            logger.error(f"[REFUND ENGINE] Error processing refund {refund_num}: {e}")
            refund_record.status = "FAILED"
            refund_record.error_message = str(e)
            
        db.commit()
        return refund_record

    @staticmethod
    async def retry_failed_refund(db: Session, refund_id: str, provider_name: str, provider_payment_id: str) -> bool:
        """Retry failed refund with increment counters."""
        ref = db.query(SaaSRefundDB).filter_by(id=refund_id).first()
        if not ref or ref.status == "SUCCESS":
            return True

        ref.retry_count += 1
        provider = PaymentProviderFactory.get_provider(provider_name)
        try:
            res = await provider.process_refund(provider_payment_id, ref.amount)
            if res.get("status") == "SUCCESS":
                ref.status = "SUCCESS"
                ref.provider_refund_id = res.get("provider_refund_id")
                ref.error_message = None
                db.commit()
                return True
        except Exception as e:
            ref.error_message = f"Retry {ref.retry_count} failed: {str(e)}"
            
        db.commit()
        return False
