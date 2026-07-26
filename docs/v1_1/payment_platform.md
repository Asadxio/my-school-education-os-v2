# Payment Provider Platform

This document describes the unified payment, refund, and reconciliation interfaces.

## 1. Unified Interface Contract

All payment adapters must implement the `IPaymentGateway` interface:

```python
class IPaymentGateway(ABC):
    @abstractmethod
    def create_payment_intent(self, amount: Decimal, currency: str, metadata: dict) -> PaymentIntentDTO:
        pass

    @abstractmethod
    def process_refund(self, charge_id: str, amount: Decimal, reason: str) -> RefundResponseDTO:
        pass

    @abstractmethod
    def verify_webhook_signature(self, body: bytes, headers: dict) -> bool:
        pass
```

## 2. Supported Payment Adapters

*   **Razorpay**: Primary gateway for India (UPI, Netbanking, Cards).
*   **Stripe**: Primary gateway for international markets.
*   **PayPal**: Support for recurrent SaaS school tuition plans.
*   **School Wallet**: Internal balance ledger for micro-transactions (canteen, campus stores).

## 3. Idempotency & Reconciliation

*   **Idempotency Key**: Every transaction includes an `idempotency_key` (hash of tenant, student, invoice, and timestamp) in the header to prevent duplicate charges.
*   **Auto Reconciliation**: Daily cron jobs fetch transaction settlements from provider APIs and reconcile them against the local `finance_invoices` table.
