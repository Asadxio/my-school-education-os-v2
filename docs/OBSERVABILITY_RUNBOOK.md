# Enterprise Observability & Operations Runbook

## Overview
This runbook provides complete operational guidance for monitoring system health, reviewing structured audit logs, analyzing API metrics, tracing request correlation IDs, and managing incident alerts in MySchool Education OS.

---

## 1. System Health & Probes Architecture

### Endpoints Overview
| Endpoint | Purpose | Target Consumer | Expected Response |
| :--- | :--- | :--- | :--- |
| `GET /health` | Basic process liveness | Kubernetes / Load Balancer | `{"status": "ok", "service": "education-os-gateway"}` |
| `GET /liveness` | Container process health check | Container Orchestrator | `{"status": "ok", "process_id": 1234}` |
| `GET /readiness` | Dependency readiness check | Ingress Gateway | `{"status": "ok", "components": {...}}` |
| `GET /startup` | Complete system startup check | CI/CD Deploy Validation | `{"status": "healthy", "details": {...}}` |

### Health Check Components Evaluated
1. **PostgreSQL Database**: Connection pool ping & latency check (`db.execute("SELECT 1")`).
2. **Redis Cache**: In-memory cache ping (`redis.ping()`).
3. **Storage Engine**: Filesystem permissions and S3 bucket health.
4. **OTLP Telemetry Collector**: Socket connectivity check (`http://localhost:4317`).
5. **Kafka Message Broker**: Event bus connectivity probe (`localhost:9092`).
6. **Alembic Migrations**: Schema migration status check (`alembic current`).

---

## 2. Structured Logging & Correlation IDs

### Log Format Specification
All backend services output JSON-structured logs containing mandatory correlation fields:
```json
{
  "timestamp": "2026-07-30T02:30:00.123Z",
  "level": "INFO",
  "correlation_id": "req-9b1deb4d-3b7d-414d-9f12-000000000000",
  "tenant_id": "da18cb3c-57ce-49e0-ac73-56d1b6d64987",
  "user_id": "usr_99812",
  "method": "POST",
  "route": "/api/v1/attendance/records/bulk",
  "status_code": 200,
  "duration_ms": 42.5,
  "client_ip": "192.168.1.10"
}
```

### Correlation ID Propagation
- Every incoming HTTP request is assigned a unique `X-Request-ID` or `X-Correlation-ID`.
- Correlation IDs are propagated across asynchronous background tasks, Kafka outbox events, and HTTP response headers.

---

## 3. SuperAdmin Analytics & Audit Log Inspections

### Accessing Audit Logs
1. Navigate to the SuperAdmin Portal at `/admin/dashboard` or `/app/superadmin`.
2. Inspect active tenants, API request volumes, error frequencies, and user impersonation logs.
3. Query audit events via `/api/v1/billing/admin/overview` and tenant usage telemetry.

---

## 4. Incident Response & Alert Thresholds

| Trigger | Condition | Initial Remediation Action |
| :--- | :--- | :--- |
| **High Database Latency** | DB query response time > 500ms for 3 mins | Check active DB pool connections and slow query logs. |
| **Storage Unavailable** | `/readiness` storage check returns `failed` | Verify local directory write permissions or S3 IAM credentials. |
| **High API Error Rate** | HTTP 5xx responses > 2% of total traffic | Inspect structured logs for unhandled exception tracebacks. |
| **Auth Failures** | > 10 failed login attempts/minute per IP | Verify rate limiting rules and Keycloak server availability. |
