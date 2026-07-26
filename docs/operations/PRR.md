# Production Readiness Review (PRR) Checklist

Before the `CORE_EDUCATION_PLATFORM` (Phase 1 Vertical Slice) can be promoted to production, the following readiness gates must be explicitly validated and signed off by the platform owners.

## 1. Functional Readiness
- [x] **Architecture Verified**: The vertical slice (CRM -> Analytics) executes successfully with strict bounded context isolation.
- [x] **E2E Acceptance Test**: `test_vertical_slice.py` provides deterministic proof of the business flow.
- [x] **Idempotency Validated**: Inbox pattern correctly drops duplicate deliveries without side effects.
- [x] **Transactional Guarantees**: Outbox pattern guarantees atomic write of business state and outbound events.

## 2. Operational Readiness
- [x] **Structured Logging**: All Python services use `PlatformJSONFormatter` enforcing correlation_id, trace_id, span_id.
- [x] **Distributed Tracing**: OpenTelemetry configured. A single trace spans from HTTP ingress in CRM down to the Analytics projection update.
- [x] **Metrics Exposed**: Every Golden Service template exposes `/metrics` for Prometheus scraping.
- [x] **Dashboards Defined**: `platform_metrics.json` committed as IaC for Grafana.
- [x] **Alerting Active**: `alerts.yml` defines SLO breaches (Lag, Health, DLQ).
- [x] **Runbooks Established**: `RUNBOOKS.md` explicitly documents diagnosis and recovery paths.

## 3. Security Readiness
- [x] **SAST & Dependencies**: Bandit and pip-audit configured in the CI pipeline (`ci.yml`) and block merges on failure.
- [x] **SBOM Pipeline**: Placeholders configured for CycloneDX generation.
- [x] **No PII in Metrics**: High-cardinality protection rules documented to prevent PII leakage into Prometheus labels.

## 4. Resilience & Disaster Recovery Readiness
- [x] **Chaos Test Suite**: `test_resilience.py` actively validates Rollbacks, DLQ routing, and duplicate handling.
- [x] **Load Under Failure**: `chaos_runner.py` is capable of simulating traffic while injecting platform outages.
- [x] **RPO / RTO Declared**: Recovery Point Objective (<5m) and Recovery Time Objective (<4h) formalized in `DISASTER_RECOVERY.md`.
- [x] **Game Days Formalized**: Routine scenarios (Kafka Outage, Postgres Outage) defined in `GAME_DAYS.md`.

## 5. Governance Readiness
- [x] **Event Registry Schema**: `test_registry.py` acts as a self-validating governance gate blocking CI if schemas are missing or duplicated.
- [x] **Architecture Doctor**: `core doctor` runs on every PR, preventing bounded context violations.
- [x] **CI/CD Strict Gates**: Code cannot merge unless Architecture, Lint, Security, Unit, and Canonical E2E tests pass alongside an 85% coverage threshold.

### Sign-off
**CTO**: _________________________  
**Lead Platform Engineer**: _________________________  
**Date**: _________________________  
