# Webhook Dispatch & Verification Engine

This document outlines the delivery engine, signature signoffs, and retry queues for outbound client webhooks.

## 1. Webhook Lifecycle Flow

Third-party systems receive real-time notifications on student enrolment, payments, or attendance changes:

```
[ERP Event] ──► [Outbox Queue] ──► [Webhook Dispatch Worker]
                                           │
                                           ▼ (Sign Payload with secret)
[Client Webhook Endpoint] ◄── [Send HTTP POST] (Retries on fail: exponential backoff)
```

## 2. Webhook Signature Verification

All outbound webhooks include a signature in the header to allow consumers to verify authenticity:

*   **Header**: `X-Hub-Signature-256`
*   **Signature Generation**:
    \[
    \text{Signature} = \text{HMAC-SHA256}(\text{payload}, \text{secret\_key})
    \]
*   **Verification**: The consumer recalculates the HMAC signature and matches it against the header.

## 3. Webhook Delivery Logs & DLQ
*   **Logs**: Every delivery attempt (payload, response status code, timestamps) is logged.
*   **DLQ**: If a client endpoint fails after 5 retries, the webhook is sent to the Dead Letter Queue (DLQ), allowing developers to replay the event manually from the portal.
