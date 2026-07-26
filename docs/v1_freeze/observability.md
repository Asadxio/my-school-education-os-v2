# Observability & Monitoring Framework

This document outlines the structured logging, metrics collection, and request tracing patterns implemented on the **My School Education OS** platform.

## 1. Request Flow & Trace ID Propagation

Every transaction is traced end-to-end through the gateways and backend microservices:

```
[Request] ──► [API Gateway] (Injects X-Request-ID, X-Correlation-ID)
                    │
                    ├──► [Microservice A] (Log Context: correlation_id)
                    │         │
                    │      [Outbox] ──► [Kafka Message] (Header: correlation_id)
                    │                         │
                    │                         ▼
                    └──────────────────► [Microservice B] (Log Context: correlation_id)
```

### Trace Parameters
*   **Request ID (`x-request-id`)**: Uniquely identifies a single HTTP transaction.
*   **Correlation ID (`x-correlation-id`)**: Traces transactions across asynchronous boundaries (Kafka messages, outbox processing, email delivery).

## 2. Health & Readiness Probes

Every microservice exposes three lifecycle hooks:

1.  **GET `/health`**: Returns HTTP 200 `ok` as long as the process is running. Used for container health-checks.
2.  **GET `/ready`**: Returns HTTP 200 `ready` only if dependent systems (database, Redis, Keycloak) are reachable. Used for load-balancer and Kubernetes ingress routing.
3.  **GET `/metrics`**: Returns Prometheus-compatible operational counters.

## 3. Prometheus Alerts

The alerting rules are defined in Prometheus configuration:

*   `HighCpuAlert`: Triggered if average CPU > 85% for 5 minutes.
*   `DatabaseDownAlert`: Triggered if Postgres ping fails for 15 seconds.
*   `OutboxLagAlert`: Triggered if outbox messages backlog > 1000 items.
