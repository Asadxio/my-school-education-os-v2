# Disaster Recovery & Failover Policy

This document defines the failover, disaster recovery (DR), and restore procedures for the **My School Education OS** platform.

## 1. Failover Procedures

### A. Database Outage (PostgreSQL)
*   **Trigger**: Primary database becomes unresponsive for `>30 seconds`.
*   **Failover**:
    1.  Kubernetes/Nginx routes are paused.
    2.  Standby replica database is promoted to primary.
    3.  Service connection strings are updated and containers are restarted.
*   **Target recovery (RTO)**: `<5 minutes`.
*   **Target data loss (RPO)**: `<10 seconds` (asynchronous replication lag).

### B. Redis Outage
*   **Graceful Degradation**:
    *   **Caching**: Bypassed; requests are routed directly to the database.
    *   **Rate Limiting**: Falls back to in-memory dictionary tracking within each worker container.
    *   **Session State**: Checked against Keycloak directly.
*   **RTO**: `<1 minute` (Kubernetes automatically restarts failed Redis pods).

### C. Keycloak Outage
*   **Graceful Degradation**: Users cannot authenticate. Existing sessions remain valid until token expiry.
*   **Recovery**: Restart Keycloak pod and restore database connection pool.
*   **RTO**: `<3 minutes`.

## 2. Backup & Restore Routine

*   **Backup Cadence**: Hourly automated pg_dump back to local storage and remote S3 bucket.
*   **Retention**:
    *   Hourly backups: Retained for 24 hours.
    *   Daily backups: Retained for 30 days.
    *   Monthly backups: Retained for 1 year.
*   **Restore Verification**:
    *   An automated verification script restores the backup to a sandbox database weekly.
    *   Runs basic smoke tests to ensure schema and data integrity.
    *   Alerts are dispatched to Slack/PagerDuty on restore failures.
