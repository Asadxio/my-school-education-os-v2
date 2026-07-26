# CRM State Machine Engine Documentation

This document defines the lifecycle, state transitions, validation rules, and event triggers for the CRM lead progression engine in My School Education OS.

## 1. State Machine Overview

The CRM root aggregate is the **Lead**, which acts as the anchor for the customer journey. A Lead transitions through a sequence of business-defined statuses:

```mermaid
state_diagram
    [*] --> NEW : Lead Created
    NEW --> QUALIFIED : Qualify / Verify Intent
    NEW --> LOST : Archive / Reject
    QUALIFIED --> OPPORTUNITY : Opportunity Created
    QUALIFIED --> LOST : Archive / Reject
    OPPORTUNITY --> QUOTATION : Quotation Sent
    OPPORTUNITY --> LOST : Opportunity Lost
    QUOTATION --> PROPOSAL : Proposal Submitted
    QUOTATION --> LOST : Quotation Rejected
    PROPOSAL --> NEGOTIATION : Negotiation Started
    PROPOSAL --> LOST : Proposal Rejected
    NEGOTIATION --> WON : Won (Contract Signed)
    NEGOTIATION --> LOST : Negotiation Failed
    WON --> [*]
    LOST --> [*]
```

## 2. States Definition

| State | Code | Description |
|---|---|---|
| **New** | `new` | The lead has been captured (e.g., via web form or direct entry) but not yet qualified. |
| **Qualified** | `qualified` | The lead's details and interest have been verified by a CRM agent. |
| **Opportunity** | `opportunity` | A concrete business opportunity is identified; the school is actively considering. |
| **Quotation** | `quotation` | Initial pricing quotation has been issued and sent. |
| **Proposal** | `proposal` | Formal education service proposal has been submitted. |
| **Negotiation** | `negotiation` | Active terms and price negotiation is underway. |
| **Won** | `won` | The contract has been signed and onboarding starts. |
| **Lost** | `lost` | The lead or opportunity has been lost or archived. |

## 3. Transition Rules & Validations

To prevent invalid transitions and ensure database integrity, transitions are governed by the following state transition matrix:

```python
VALID_TRANSITIONS = {
    "new": ["qualified", "lost"],
    "qualified": ["opportunity", "lost"],
    "opportunity": ["quotation", "lost"],
    "quotation": ["proposal", "lost"],
    "proposal": ["negotiation", "lost"],
    "negotiation": ["won", "lost"],
    "won": [],
    "lost": []
}
```

### Constraints:
* **Tenant Isolation**: Only authorized CRM agents belonging to the specific tenant can trigger transitions.
* **Audit Logging**: Every state transition writes an entry to `audit_logs` capturing the old status, new status, agent ID, and timestamp.
* **Idempotency**: Repeatedly requesting a transition to the *current* state is safe and returns the current state without raising errors.

## 4. Event-Driven Outbox Integration

Upon successful state transitions, the state machine registers events on the transactional outbox:

1. **LeadCreated** (Topic: `crm.leads`): Dispatched when a new lead enters the system. Consumed by the Admissions context to create a draft applicant.
2. **LeadUpdated** (Topic: `crm.leads`): Dispatched when the status transitions.
3. **LeadDeleted** (Topic: `crm.leads`): Dispatched when a lead is archived.

These events guarantee eventual consistency across other domain contexts.
