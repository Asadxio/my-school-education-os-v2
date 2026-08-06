# Developer Guide — Tenant Provisioning Flow

This document details the event-driven tenant provisioning flow implemented in Sprint 2.2.

## Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor Client as Client App / User
    participant WizardAPI as Wizard Controller
    participant WizardService as OnboardingWizardService
    participant Keycloak as Keycloak Server
    participant Outbox as Outbox Table
    participant OutboxWorker as Outbox Worker
    participant Kafka as Apache Kafka (Event Bus)
    participant Consumers as Bounded Context Consumers
    
    Client->>WizardAPI: POST /wizard/session/{id}/finish
    WizardAPI->>WizardService: finish_onboarding()
    Note over WizardService: Begin Transaction
    WizardService->>Keycloak: Create Administrator & Teacher Accounts
    WizardService->>WizardService: Pre-generate target UUID mappings
    WizardService->>Outbox: Write TenantProvisioned OutboxMessage
    WizardService->>WizardService: Mark OnboardingSession COMPLETED
    WizardService->>WizardService: Commit Transaction
    Note over WizardService: Transaction successfully saved
    WizardService-->>Client: Return tenant_id (Status: 200 OK)
    
    loop Polling Outbox
        OutboxWorker->>Outbox: Query unprocessed outbox messages
        OutboxWorker->>Kafka: Publish TenantProvisioned event
        OutboxWorker->>Outbox: Mark message processed
    end
    
    par Academics Consumer
        Kafka->>Consumers: Deliver TenantProvisioned Event
        Consumers->>Consumers: Inbox check (Deduplicate / Lock)
        Consumers->>Consumers: Seed campuses, classes, sections, subjects
    and Students Consumer
        Kafka->>Consumers: Deliver TenantProvisioned Event
        Consumers->>Consumers: Inbox check
        Consumers->>Consumers: Seed student profiles, guardians, contacts
    and Finance Consumer
        Kafka->>Consumers: Deliver TenantProvisioned Event
        Consumers->>Consumers: Inbox check
        Consumers->>Consumers: Seed fee categories, fee plans, items
    end
```

## Resilience and Recovery Flow

If any of the event consumers fail transiently (e.g. database lock or network glitch):
1. The consumer's local database transaction rolls back, and it records the status as `FAILED` inside its inbox row.
2. The `ConsumerWorker` catches the failure and logs it with retry count metadata.
3. The message is retried up to 5 times with exponential backoff.
4. If retries are exhausted, the event is sent to the `dead_letter_messages` table (DLQ).
5. System operators can inspect DLQ errors and trigger manual re-queue/replay via the admin dashboard to recover the failed context provisioning.
