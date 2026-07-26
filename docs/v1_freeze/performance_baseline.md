# Performance Baseline & Latency SLA — Version 1.0
## My School Education OS

This document outlines the standard latency goals, throughput limits, and resource utilization profiles.

---

## 1. Latency Service Level Agreements (SLA)

The core application must respect the following latency thresholds under normal load conditions (up to 100 concurrent requests/second per node):

| Endpoint Class | Target Latency (p95) | Target Latency (p99) | Caching Mechanism |
|---|---|---|---|
| Read Academic Timetables | `< 50ms` | `< 120ms` | Redis cached with SingleFlight coalescing |
| Read Student Enrollment Profiles | `< 80ms` | `< 150ms` | Database lookup with index validation |
| Tenant Settings & Flags Resolution | `< 10ms` | `< 30ms` | Redis cached setting lookup |
| Transactional Writes (Enrollment, Fees) | `< 250ms` | `< 500ms` | Atomic DB write + Outbox write |
| Event Dispatching (Outbox to Kafka) | `< 100ms` | `< 300ms` | Outbox polling worker daemon |

---

## 2. Resource Utilization & Scaling Targets

Application nodes run on containerized infrastructure (Docker / K8s) with resource constraints:

### CPU Targets
* **Idle**: `< 2%` CPU core usage per application pod.
* **Under Target Load (100 req/sec)**: `< 60%` CPU core usage.
* **Horizontal Pod Autoscaling (HPA) Trigger**: Starts replica scaling at `70%` average CPU load over 3 consecutive minutes.

### Memory Profiles
* **Application Startup**: `~120MB` RAM allocation.
* **Steady State Operations**: `~250MB - 450MB` RAM allocation.
* **Memory Limits**: Restrained by K8s resource definition to `1Gi` maximum to prevent Out Of Memory (OOM) killer terminations.

---

## 3. Database Indexing & Query Baseline

All database queries must resolve using indexes. 
* Full-table scans are strictly prohibited on core operational tables (`students_enrollment`, `finance_invoices`, `attendance_records`).
* The SQLAlchemy repository enforces database indexes on all foreign key fields by utilizing `index=True` on model columns.
* Read queries that involve complex relationships must explicitly utilize opt-in joined loading (`joinedload`/`selectinload`) to bypass N+1 queries.
