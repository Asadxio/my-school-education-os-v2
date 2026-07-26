# Module Dependency Graph & Circular Reference Audit — Version 1.0
## My School Education OS

This document maps all cross-domain dependency rules and circular import audit reports.

---

## 1. Domain Bounded Context Hierarchy

The dependencies between domain packages must point downward toward core schemas, or across bounded contexts using the approved cross-domain allowlist.

```mermaid
graph TD
    %% Define Context Nodes
    onboarding[Onboarding Context]
    super_admin[Super Admin Context]
    billing[Billing Context]
    admissions[Admissions Context]
    students[Students Context]
    academics[Academics Context]
    attendance[Attendance Context]
    timetable[Timetable Context]
    hr[HR Context]
    finance[Finance Context]
    inventory[Inventory Context]
    
    %% Allowed Direct Domain Dependencies
    admissions -->|Creates| students
    billing -->|Validates Limits| students
    billing -->|Validates Limits| hr
    billing -->|Validates Limits| documents
    timetable -->|Schedules| academics
    timetable -->|Substitutes| attendance
    attendance -->|Validates| academics
    hr -->|References| finance
    inventory -->|Pays| finance
    super_admin -->|Resolves Flags| onboarding
    super_admin -->|Resolves Overrides| students
    super_admin -->|Resolves Overrides| hr
    super_admin -->|Resolves Overrides| documents

    %% Decoupled Event Boundary
    onboarding -.->|"TenantProvisioned Event"| academics
    onboarding -.->|"TenantProvisioned Event"| finance
    onboarding -.->|"TenantProvisioned Event"| communication
```

---

## 2. Circular Import Audit Report

A complete repository audit was executed using Python AST compilation traversal.

* **Audit Run Date**: 2026-07-27
* **Tool Used**: Pytest architecture verification suite (`tests/architecture/test_cross_domain_imports.py`)
* **Circular Dependencies Found**: **0 (None)**
* **Audit Verdict**: **PASS**

### Analysis of Resolved Coupling
1. **Student Domain Duplicate Models**: Duplicate models (e.g. `StudentDomainAcademicYearDB`) were removed. `StudentDB` now references `academics_sections.id` directly via string-based SQLAlchemy ForeignKey targets. This resolved the circular dependency between Academics and Students.
2. **Onboarding Decoupling**: The onboarding `/provision` router no longer imports academic or financial services. It dispatches a `TenantProvisioned` event to the transactional outbox instead, decoupling it completely from downstream contexts.
3. **Communication Service Dependency**: `CommunicationEventConsumer` was refactored to initialize `CommunicationService` directly using the db session parameter, eliminating the circular import of the non-existent `CommunicationRepository`.
