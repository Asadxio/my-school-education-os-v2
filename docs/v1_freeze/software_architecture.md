# Software Architecture Document (SAD) — Version 1.0
## My School Education OS

This document details the architectural boundaries, system design, and execution patterns of My School Education OS. 

---

## 1. System Topology & Architectural Patterns

My School Education OS uses a modular Clean Architecture pattern within a monorepo structure. It is designed around Domain-Driven Design (DDD) principles where bounded contexts encapsulate core business domains.

```mermaid
graph TD
    User["Client/UI"] -->|"HTTP / REST"| Gateway["API Gateway / Ingress"]
    Gateway -->|"Authentication"| OIDC["OIDC Provider (Keycloak)"]
    Gateway -->|"Route Dispatch"| CoreApp["Core Application Service"]
    
    subgraph "Core Bounded Contexts"
        CoreApp -->|"Domain Logic"| Onboarding["Onboarding Context"]
        CoreApp -->|"Domain Logic"| Academics["Academics Context"]
        CoreApp -->|"Domain Logic"| Finance["Finance Context"]
        CoreApp -->|"Domain Logic"| Students["Students Context"]
        CoreApp -->|"Domain Logic"| Billing["Billing Context"]
    end

    Onboarding -->|"Transactional Outbox"| OutboxTable[("Outbox Messages Table")]
    OutboxTable -->|"Polling / Event Pump"| Kafka[["Event Bus (Apache Kafka)"]]
    Kafka -->|"Event Consumer"| Academics
    Kafka -->|"Event Consumer"| Finance
    
    Academics -->|SingleFlight| CacheDB[("Redis Cache")]
    Academics -->|ORM| RelationalDB[("PostgreSQL DB (Tenant Row-Level Schema)")]
```

---

## 2. Bounded Contexts & Monorepo Directory Layout

The codebase follows a Clean Architecture layout nested within domain packages.

### Monorepo Structure

```text
silly-volta/
├── alembic/                 # Database Schema Migration history
├── schemas/                 # Versioned JSON Event schemas
├── src/
│   ├── domain/              # DDD Bounded Contexts
│   │   ├── academics/       # Course Offerings, Classes, Sections, Subjects
│   │   ├── admissions/      # Applicant Submissions & Document Verification
│   │   ├── attendance/      # Daily Attendance & Session Tracking
│   │   ├── billing/         # SaaS Subscription Plans, Invoicing & Usage limits
│   │   ├── communication/   # Messaging, Announcements, Notifications & PTMs
│   │   ├── documents/       # Unified Cloud Storage Engine Abstraction
│   │   ├── hr/              # Staff Profiles, Employment & Payroll
│   │   ├── onboarding/      # Tenant Provisioning Wizard & Domain Verification
│   │   ├── students/        # Enrollment Records, Guardians & Siblings
│   │   ├── super_admin/     # Platform Governance, Impersonations & Flags
│   │   └── timetable/       # Timetable Schedules, Bell Schedules & Substitutions
│   ├── shared/              # Shared Kernel & Infrastructure Utilities
│   │   ├── auth/            # OIDC Context, JWT Verifiers & TenantContext
│   │   ├── caching/         # Redis SingleFlight Coalescer & Decorators
│   │   ├── core/            # Base Enterprise models and DTO base
│   │   ├── events/          # Outbox/Inbox patterns, Registry & Consumers
│   │   ├── ids/             # Secure UUID/ID generators
│   │   ├── observability/   # Prometheus Metrics & Loggers
│   │   ├── repository/      # Generic BaseRepository with opt-in Eager Loads
│   │   └── storage/         # Pluggable Local/S3 Storage Facade
│   └── main.py              # Application Startup & Middleware Pipeline
├── tests/                   # Regression Test Suite
└── pytest.ini               # Test configuration
```

---

## 3. Core Architectural Sub-systems

### Multi-Tenant Architecture (Row-Level Isolation)
Multi-tenancy uses a shared-database approach with row-level tenant partitioning. 
1. **Tenant Identification**: Every database model extends `EnterpriseBase` and contains a `tenant_id` field.
2. **Dynamic Session Scoping**: The SQLAlchemy database session intercepts ORM execution statements using a `do_orm_execute` event listener. This listener appends a filtering criterion `cls.tenant_id == TenantContext.get_tenant_id()` to all queries automatically, preventing cross-tenant data leaks.
3. **Audit Tracing**: In addition to tenant isolation, the listener enforces soft-delete scoping (`deleted_at.is_(None)`) across all read operations.

### White Label & Branding Engine
Branding changes are dynamically resolved per request using the host header.
* Custom domains are verified via TXT/CNAME dns records and stored in the database.
* The application resolves the host header, lookup its active theme settings in `PlatformBrandingDB`, and serves tailormade CSS color variables, logos, and portal titles.
* The preview theme mode allows testing theme versions without affecting live users until published.

### Event-Driven Architecture (Transactional Outbox/Inbox)
To keep contexts decoupled (especially Onboarding), inter-domain workflows communicate asynchronously.
1. **Outbox Pattern**: Instead of calling foreign context APIs synchronously, domain services write event payloads directly into the `outbox_messages` table within the same database transaction.
2. **Outbox Worker**: An background event pump drains unprocessed outbox messages and publishes them to Apache Kafka.
3. **Inbox Pattern**: Consumers check the `platform_inbox` table using the event ID and consumer name to guarantee exactly-once delivery and prevent duplicate processing.

---

## 4. Keycloak Authentication & RBAC Flow

```mermaid
sequenceDiagram
    autonumber
    actor User as Client Application
    participant Ingress as API Gateway
    participant Auth as Keycloak Server
    participant App as Core Application
    
    User->>Auth: Request Authentication (OIDC Authorization Code Flow)
    Auth-->>User: Issue ID & JWT Access Token (Signatures & Roles)
    User->>Ingress: Access Resource with Authorization Bearer <JWT>
    Ingress->>App: Forward Request
    App->>App: Verify JWT signature using JWKS JWK set
    App->>App: Resolve User Context (Tenant ID & RBAC Roles)
    App->>App: Check Access Control Policy (Require Auth / Admin Permission)
    App-->>User: Return Resource Payload / Success DTO
```

---

## 5. Deployment Topology

The production setup uses a containerized Kubernetes deployment on cloud providers with private subnets for stateful layers.

```text
[ Internet / Cloudflare Ingress Proxy ]
              │ (SSL Termination & WAF)
              ▼
[ Ingress Controller (Nginx / ALB Ingress) ]
              │ (HTTP Path Route Rules)
              ▼
    [ FastAPI Application Pods ] (Horizontal Pod Autoscaling)
      ├── Redis (Session & Stampede Cache)
      ├── Apache Kafka (Event Bus Cluster)
      └── Relational Storage Layers
            ├── PostgreSQL (State Database - Row Tenant Scoped)
            └── Keycloak DB (OIDC Identity Store)
```
