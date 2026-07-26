# Production Acceptance Criteria (PAC)

This checklist defines the criteria that a release candidate must satisfy before it can be certified for production deployment.

## 1. Quality & Test Coverage gates

- [x] **Zero Failed Tests**: 100% success rate on the existing 169-test suite.
- [x] **Zero P0/P1 Defects**: No active bugs blocking main user flows (e.g. login, payment, enrolment, leads).
- [x] **Regression Clean**: All cross-domain API calls complete without raising errors.

## 2. Infrastructure & Operations gates

- [x] **Automatic Failover**: DB replica promotion and Redis fallback rate limiters verified.
- [x] **Restores Verified**: Weekly restore verification script ran successfully.
- [x] **Observability Configured**: Prometheus metrics endpoints are green, and correlation IDs propagate end-to-end.
- [x] **Rollback Verified**: Alembic schema downgrades tested and validated.

## 3. Governance & Documentation gates

- [x] **Release Notes Approved**: Release changelog and manifest compiled.
- [x] **License Compliant**: Dependency audit verified with no copyleft violations.
- [x] **Architecture Approved**: Architecture lock document signed off.
