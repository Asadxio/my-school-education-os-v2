# Event Messaging Policies & Architecture

## Outbox Processing is Strictly Asynchronous
**Repositories must never publish events directly to the message broker.**
The Transactional Outbox pattern requires that the application only persists the aggregate state and the `OutboxMessage` in a single SQL transaction. 

A dedicated, isolated background worker (the Outbox Dispatcher) constantly polls or tails the database transaction log for unprocessed `OutboxMessage` rows, publishes them to Kafka, and then marks them as processed. This guarantees "at-least-once" delivery without coupling the HTTP request lifecycle to the message broker's availability.

## Inbox Retention Policy
The `InboxMessage` table guarantees idempotency for consumers. However, this table will grow indefinitely.

**Policy:**
- Inbox records must be retained for exactly **30 days**.
- A scheduled cron job (or database TTL partition) will routinely delete `InboxMessage` rows where `created_at < (NOW() - 30 DAYS)`.
- If a duplicate event arrives after 30 days, the application relies on the database's unique constraints (e.g., `lead_id` uniqueness on the `ApplicantModel`) to fail safely and gracefully reject the duplicate.

## Consumer Ordering & Determinism
In a distributed event-driven system, consumers must handle the following scenarios gracefully:

1. **Event arrives twice (Duplicates):**
   The Inbox pattern guarantees idempotency using the event's `event_id` as the primary key or idempotency key. The consumer will return successfully without recreating the side-effect.

2. **Event arrives late (Out of Order):**
   If an update event arrives but the creation event has not yet been processed (e.g., `ApplicantUpdated` before `ApplicantSubmitted`), the consumer must throw a retriable exception (e.g., `DeadLetterRetryException`) to place the message back on the topic or into a Dead Letter Queue (DLQ). The message will be reprocessed until the missing prerequisite arrives.

3. **Event arrives before dependent projections exist:**
   Same behavior as arriving late. If a lookup fails, it is considered a temporal anomaly. The consumer should back-off and retry.
