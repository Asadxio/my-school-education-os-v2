# Production Readiness Pre-Flight Checklist — Version 1.0
## My School Education OS

This checklist must be fully executed and verified before promoting any release to production environment.

---

## 1. Database & State Verification

- [ ] **Migrations applied**: Verify that the production schema matches the migration head using `alembic current`.
- [ ] **Row-count verification**: Safe pre-drop checks have been completed and verified for obsolete domain tables.
- [ ] **Index completeness**: Confirm all foreign key columns in `students_enrollment`, `finance_invoices`, and `attendance_records` have database indexes.
- [ ] **Backup verification**: Check that the daily automated logical pg_dump restore verification process is passing successfully.

---

## 2. Event-Driven Loop Verification

- [ ] **Deduplication tests**: Verify `platform_inbox` indexes are properly enforcing uniqueness constraints on `event_id` and `consumer`.
- [ ] **Worker status**: Ensure the event consumer daemon is running under replication, exposing Prometheus health metrics.
- [ ] **Outbox queue size**: Confirm `outbox_messages` backlog is stable (no accumulation of unsent events).

---

## 3. Caching & Scaling Verification

- [ ] **Redis clustering**: Verify Redis is active with fail-over enabled.
- [ ] **Rate Limiting fallback**: Run chaos tests to ensure rate limiters fallback to in-memory slides when Redis is disconnected.
- [ ] **Autoscaling parameters**: Verify Horizontal Pod Autoscalers (HPA) CPU thresholds are set to `70%`.

---

## 4. Security & Cryptographic Review

- [ ] **Secrets rotation**: Verify that database passwords, API tokens, and Keycloak certificates are loaded dynamically from Vault.
- [ ] **OIDC Signatures**: Confirm token decryption uses RSA JWKS, eliminating shared secrets.
- [ ] **SVG & File Uploads**: Verify image metadata stripping is functional and SVG uploads run XML sanitizers.
- [ ] **HTTP Headers**: Assert that CSP, HSTS, X-Frame-Options, X-Content-Type-Options, and Referrer-Policy are present in all responses.
