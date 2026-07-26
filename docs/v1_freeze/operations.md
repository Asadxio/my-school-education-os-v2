# Operations Runbook — Version 1.0
## My School Education OS

This runbook details immediate playbooks and operations actions for platform startup, shutdown, database restores, failures, and migrations.

---

## 1. System Startup & Shutdown Procedures

### Startup Sequence
Ensure dependencies are running and healthy before spinning up core application servers:
1. **Infrastructure Tier**: Start Keycloak, PostgreSQL, Redis, and Kafka cluster.
2. **Migration Check**: Run database migration upgrade validation:
   ```bash
   python -m alembic upgrade head
   ```
3. **Event Workers**: Start the outbox polling daemon and consumer workers:
   ```bash
   python -m src.shared.events.consumer_worker
   ```
4. **App Tier**: Spin up FastAPI application pods.

### Shutdown Sequence
To avoid message loss or corrupt database locks during maintenance windows:
1. **App Tier**: Stop FastAPI application pods (graceful shutdown allows 30 seconds for active requests).
2. **Event Workers**: Send `SIGTERM` to consumer and outbox polling workers. Wait for logs showing `Worker loop terminated`.
3. **Infrastructure Tier**: Shut down Redis, Kafka, PostgreSQL, and Keycloak.

---

## 2. Infrastructure Failure Procedures

### PostgreSQL Database Failure
* **Symptom**: `OperationalError: connection refused` or database timeouts.
* **Immediate Actions**:
  1. Check connection pool utilization (`pg_stat_activity` or prometheus metrics `db_pool_usage`).
  2. If DB is corrupted or unrecoverable, follow the **Database Restore Playbook** to restore from the latest S3 backup.

### Redis Cache Failure
* **Symptom**: `RedisError: connection refused` or high response latency on timetable/settings queries.
* **Impact**: Rate limiter falls back to local memory dynamically. Feature resolving bypasses cache and hits PostgreSQL.
* **Immediate Actions**:
  1. Restart the Redis daemon or deploy a new pod.
  2. Flush cache completely on restart to avoid stale values.

### Keycloak OIDC Failure
* **Symptom**: `401 Unauthorized` or token verification errors due to JWKS endpoint timeout.
* **Immediate Actions**:
  1. Check client logs for HTTP connection failures to `/auth/realms/school/protocol/openid-connect/certs`.
  2. Scale up Keycloak replication or verify Keycloak database connectivity.

### Kafka Event Worker Failure
* **Symptom**: Outbox queue size `outbox_messages` continues to grow, and `platform_inbox` count flatlines.
* **Immediate Actions**:
  1. Check worker logs for partition offset commits and loop states.
  2. Restart consumer worker containers to trigger re-balancing.

---

## 3. Administrative Procedures

### Cache Flush Playbook
If settings, permissions, or timetables get out of sync:
```bash
# Connect to Redis container and execute:
redis-cli FLUSHALL
```

### Database Migration Rollback
If a database schema deployment causes production performance drops:
1. Confirm dropped tables contain no live data from our rollback-safe audit checks.
2. Downgrade migration:
   ```bash
   python -m alembic downgrade -1
   ```

### Emergency Credentials Rotation
If a database or Keycloak client secret is leaked:
1. Generate new secrets in HashiCorp Vault.
2. Apply changes via Kubernetes secret rolling restart:
   ```bash
   kubectl rollout restart deployment/education-os-core -n production
   ```
