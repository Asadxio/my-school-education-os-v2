# SLA Engine Documentation

This document describes the Service Level Agreement (SLA) response deadline engine implemented within the CRM context.

## 1. SLA Overview

To ensure that schools receive timely support and onboarding assistance, all inbound leads and follow-ups are monitored against strict response deadlines.

```
       [Lead Created]
             │
             ▼
     [SLA Policy Assigned] (e.g., Bronze: 24h, Gold: 4h)
             │
             ├──► [Response Logged] ────► [SLA Satisfied]
             │
             ▼ (Deadline Expired)
     [Escalation Triggered] ────► [Manager Notified]
```

## 2. SLA Table Schema

```sql
CREATE TABLE crm_sla_policies (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    policy_name VARCHAR(64) NOT NULL,
    response_window_minutes INT NOT NULL,
    escalation_email VARCHAR(255)
);

CREATE TABLE crm_sla_records (
    id VARCHAR(36) PRIMARY KEY,
    tenant_id VARCHAR(36) NOT NULL,
    entity_type VARCHAR(64) NOT NULL, -- 'Lead', 'FollowUp'
    entity_id VARCHAR(36) NOT NULL,
    deadline TIMESTAMP NOT NULL,
    status VARCHAR(32) NOT NULL,      -- 'pending', 'met', 'breached'
    resolved_at TIMESTAMP
);
```

## 3. Deadline Evaluation & Escalations

* **Deadline Window**: When a Lead or Follow-up is created, the SLA engine evaluates the policy to determine the response window.
* **Evaluation Worker**: A background cron/worker scans `crm_sla_records` every minute for rows in `pending` status where the `deadline` is in the past.
* **Escalation Policy**: When a breach occurs:
  1. The status transitions to `breached`.
  2. An outbox event `SLABreached` is emitted.
  3. A notification is sent to the configured escalation email to alert the CRM manager.
