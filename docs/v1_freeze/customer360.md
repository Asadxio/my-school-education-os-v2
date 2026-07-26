# Customer 360 Aggregator Documentation

This document describes the design and implementation of the Customer 360 Aggregator, which provides a unified, cross-domain view of a school's status and health in the CRM platform.

## 1. Context Aggregation Architecture

The Customer 360 endpoint aggregates metrics across the entire SaaS environment. To avoid circular dependencies and database joins that cross bounded contexts, the engine pulls data via events and public interfaces from the following sub-domains:

```
                  ┌─────────────────────────────────┐
                  │      Customer 360 Engine        │
                  └────────────────┬────────────────┘
                                   │
       ┌───────────────┬───────────┼───────────┬───────────────┐
       ▼               ▼           ▼           ▼               ▼
  [Admissions]    [Academics]   [Finance]  [Attendance]    [Library]
  Applicants      Enrollment    Invoice     Present/Absent  Circulation &
  & Documents     Progress      Ledgers     Records         Dues/Fines
```

### Metrics Collected:
* **Admissions**: Total applicants, pending document reviews.
* **Academics**: Current student count, course count.
* **Finance**: Total invoice revenue, total outstanding dues.
* **Attendance**: Average daily attendance percentage.
* **Library**: Active loan count, overdue book count, outstanding library fines.

## 2. Materialized Metrics Table

Executing runtime joins across multiple context tables is highly expensive and degrades database performance. To address this:

* A materialized metrics table (`crm_customer360_metrics`) is maintained in the CRM database.
* Data is updated periodically via a cron task and refreshed incrementally upon receiving domain events.
* Runtime queries read directly from `crm_customer360_metrics` for instant response times under 10ms.

## 3. Redis Caching & Invalidation Policy

To scale the Customer 360 Aggregator, the response payload is cached in Redis.

* **Cache Key Structure**: `crm:customer360:{tenant_id}:{school_id}`
* **TTL Policy**: Default TTL is 2 hours (`7200` seconds).
* **Event-Driven Invalidation**: The cache is actively invalidated when any of the following events are received:
  - `InvoicePaid` (Finance)
  - `LeadCreated` / `LeadUpdated` (CRM)
  - `AttendanceMarked` (Attendance)
  - `BookIssued` / `BookReturned` (Library)
  - `ApplicantApproved` (Admissions)

This proactive invalidation ensures that the dashboard remains both performant and accurate.
