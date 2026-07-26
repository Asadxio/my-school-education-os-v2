# Release Notes — Version 1.0 Feature Complete
## My School Education OS

This document summarizes the milestones achieved from Sprint S-1 to Sprint S-5.1, along with system constraints and S-6 milestones.

---

## 1. Completed Sprints Summary

### Sprint S-1: Multi-Tenant Architecture & RBAC
- Built row-level tenant schema isolation via ORM compilation listeners.
- Integrated Keycloak server configuration and JWKS token verification middleware.

### Sprint S-2: Core Academic Modules
- Created courses, classrooms, sessions, and academic year settings.
- Enforced soft-delete rules across student, academic, and document registries.

### Sprint S-3: Financial Ledgers & Billing
- Built tuition fee structures, payment verification states, invoice generators, and SaaS billing plan limit checks.

### Sprint S-4: Resiliency Infrastructure
- Implemented Transactional Outbox pattern and polling workers.
- Built rate limiting middleware, circuit breakers, Dead Letter Queue storage, and Prometheus metrics.

### Sprint S-5: White Label & Caching
- Created the host-resolved portal branding preview pipeline.
- Integrated Redis caching with the SingleFlight request coalescing engine for timetable schedules and permission matrices.

### Sprint S-5.1: Technical Debt Cleanups (Frozen)
- Cleaned legacy duplicate schemas in students domain.
- Decoupled onboarding provisioning via the event-driven `TenantProvisioned` loop.
- Hardened migration rollbacks and resolved datetime caching serialization issues.

---

## 2. Implemented Features Matrix

* **Multi-Tenancy**: Shared database, row-partitioned query filters.
* **Identity Management**: OpenID Connect auth, Keycloak RBAC, security headers.
* **Academic Timetable**: Dynamic time slot scheduling, automatic substitution resolver.
* **Financial Management**: Billing plans, usage limits validation (student count, staff count, storage capacity).
* **Communication**: In-app notifications, SMS alerts, announcement histories, Parent-Teacher Meeting slot bookings.
* **Asynchronous Integration**: Kafka broker, outbox polling daemon, idempotent inbox processors.

---

## 3. Known Limitations

1. **Local Storage Limits**: The Local storage provider writes files to local volumes. Highly available container instances must use the `AWS_S3` provider to prevent file resolution errors across pods.
2. **Keycloak Sync**: Updates to Keycloak user roles require JWT token refresh to take effect in the active user context.
3. **Kafka Dependency**: Asynchronous event dispatching relies on the Kafka cluster being online. In case of downtime, events remain queued in the `outbox_messages` table without processing delay data loss.

---

## 4. Future Roadmap (Sprint S-6)

* **CRM Platform Integration**: Client onboarding workflows and support ticket tracking.
* **Sales Pipeline**: Automatic school billing lead capture and sales conversion funnels.
* **Customer Success Portal**: Automated satisfaction index surveys and portal engagement trackers.
