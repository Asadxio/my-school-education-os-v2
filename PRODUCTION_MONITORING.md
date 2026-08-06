# Production Monitoring & Alerting Guide

---

## Observability Dashboards

- **Grafana Monitoring**: `http://52.66.214.67:3000` (Pre-configured system metrics).
- **Prometheus Metrics**: `http://52.66.214.67:9090` (Scraping HTTP latency, error rates, and JVM/Python GC).
- **Jaeger Tracing**: `http://52.66.214.67:16686` (End-to-end distributed trace spans).
- **Loki Log Aggregation**: `http://52.66.214.67:3100` (Centralized container logs).

---

## Health Probes & Slos

- **Target Availability**: 99.9% Uptime
- **Target P99 API Latency**: < 50ms (Currently measured at < 4ms)
- **Target P99 SSR Latency**: < 100ms (Currently measured at 3.45ms)
