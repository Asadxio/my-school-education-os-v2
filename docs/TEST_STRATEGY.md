# Test Strategy & Performance Budgets

## 1. Test Pyramid
- **Unit Tests**: Domain entities, Pydantic serializers, standardized API response formatters, error codes.
- **Integration Tests**: Repository layer with SQLite/PostgreSQL, Multi-Tenant context resolver, `/api/v1/health` endpoint.
- **End-to-End Tests**: Full request flow from Next.js / React Native client through API gateway to database.

## 2. Performance Budgets (SLA Targets)

| Operation / Metric | Target SLA | Verification Method |
|---|---|---|
| `/api/v1/health` Diagnostics | `< 15 ms` (p99) | Automated pytest & k6 load harness |
| API Read Query | `< 80 ms` (p95) | OpenTelemetry APM tracing |
| API Write Transaction | `< 150 ms` (p95) | OpenTelemetry APM tracing |
| Authentication Response | `< 120 ms` (p95) | Pytest integration benchmark |
| Database Indexed Query | `< 10 ms` (p99) | SQLAlchemy query profiler |
| Redis Cache Read | `< 2 ms` (p99) | Redis latency monitor |
