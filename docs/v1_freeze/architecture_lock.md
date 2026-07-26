# Architecture Freeze Lock Contract
## Effective Date: July 27, 2026

This document officially locks the core architecture of **My School Education OS** v1.0.0. Future structural changes require formal review.

## 1. Frozen Platform Boundaries

*   **Bounded Contexts**: Core contexts (Academics, Admissions, Attendance, Billing, CRM, Finance, HR, Library, Shared) are frozen. No new bounded context or cross-context dependencies may be introduced without an ADR.
*   **Database Schema**: The database schema (189 tables) is frozen. All table columns, indexes, constraints, and tenant partitions are locked.
*   **Event Contracts**: Event registry formats (`_v1.json`) are frozen. Outbox and Inbox contracts cannot be modified without a minor/major version increment (e.g. `_v2.json`).
*   **Public REST APIs**: Ingress paths, query schemas, and return models are frozen.

## 2. Architecture Change Management Process

Any proposals for architectural changes or backward-incompatible modifications must follow these steps:
1.  **Draft ADR**: Create an Architecture Decision Record (ADR) explaining the problem, context, alternatives, and trade-offs.
2.  **CTO Peer Review**: Present the ADR to the engineering board.
3.  **Approval Lock**: Once approved, update the version number and merge.
