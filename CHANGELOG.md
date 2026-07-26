# Changelog

All notable changes to the My School Education OS project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.1.0] - 2026-07-27 — Enterprise Integration & Mobile Dashboards Release

### Added
- **Dynamic Role Dashboards**: Implemented custom widgets, charts, and metrics layouts for 12 roles (Super Admin, Parent, Student, Teacher, Principal, etc.) via `/api/v1/crm/dashboard/role`.
- **Widget Personalization**: Added user preferences saving capability to Redis via `POST /api/v1/crm/dashboard/preferences`.
- **Analytics Exporter**: Added streams for CSV, PDF, and Excel workbook downloads.
- **Unified Notification Center**: Filters, search, priority tags, and channel preferences setup.
- **Dynamic Mobile Portal**: Created switchable role dashboard panels, localization (EN, HI, KN, UR, AR), a11y scaling, and offline sync queue.
- **Enterprise Integration platform**: Scaffolded `src/domain/integrations` bounded context with Razorpay, Google OAuth, Firebase FCM, SendGrid, and Google Meet adapters under circuit breaker resilience wrappers.

## [1.0.0] - 2026-07-27 — Production Release

### Added
- **Sprint S-6**: Complete Enterprise CRM & Customer Success bounded context isolation, state machine, response SLA, audience campaigns, search index, and rule-based Health Engine.
- **Sprint S-7**: Complete Production Certification, 20+ operations manuals, security audits, horizontal scaling guides, and chaos verification.
- **Architecture Freeze**: Complete version 1.0 architecture lock, contracts freeze, and ADR documentation.
- **169 Test Coverage**: 100% passing rate on the backend unit/integration/architecture suite.

## [1.0.0-RC1] - 2026-07-26 — Enterprise Release Candidate 1

### Added
- **18 Enterprise Modules**: Full implementation of Dashboard, Admissions, Students, Parents, Teachers, HR, Finance, Inventory, Library, Transport, Hostel, LMS, Attendance, Calendar, Notifications, Reports, Analytics, Settings.
- **Generic CRUD Architecture**: Standardized UI components in `src/components/crud` (`CrudTable`, `CrudActions`, `CrudDeleteDialog`, `CrudDrawer`, `CrudToolbar`).
- **Multi-Tenant Isolation**: Automated `x-tenant-id` header propagation across client API middleware.
- **Offline Sync & PWA Readiness**: Integrated `OfflineContext` with client sync queue and network detection.
- **Hardened Multi-Stage Dockerfile**: Non-root `nextjs:10001` container runner with health checks and standalone Next.js output.

### Verified (Sprint F-8.5 & F-8.6 Quality Sign-off)
- **Unit Test Suite**: 100% pass rate (15/15 unit tests across mobile and web packages).
- **Playwright E2E Suite**: 100% pass rate (11/11 E2E tests covering core module workflows).
- **ESLint Audit**: 0 errors, 7 non-blocking warnings.
- **TypeScript Typecheck**: Clean pass (`npm run typecheck` Exit Code 0) after resolving HR & Inventory prop mismatches.
- **Production Build**: Clean compilation (`npm run build` Exit Code 0) with 28 static pages generated.

---

## [1.0.0] - Sprint 1 Foundation

### Added
- **Sprint 1.1** — Monorepo scaffolding with Turborepo, shared TypeScript configuration, and workspace structure for backend, web, mobile, and shared packages.
- **Sprint 1.2** — CI/CD pipeline with GitHub Actions for lint, test, build, and Docker image publishing across all workspaces.
- **Sprint 1.3** — Infrastructure-as-code with Docker Compose for local development (PostgreSQL, Redis, MinIO) and Kubernetes manifests for staging/production.
- **Sprint 1.4** — Observability foundation with structured logging, health-check endpoints, Prometheus metrics, and Grafana dashboards.
- **Sprint 1.5** — Security baseline with environment validation, secret management, RBAC policy scaffolding, and dependency audit workflows.
