# Backup, Disaster Recovery & Rollback Plan

**System:** My School Education OS — AI-First Enterprise SaaS Platform  
**Scope:** Data Protection, Backup Automation, Restore Operations, Rollback Procedures  
**Date:** July 26, 2026  

---

## 1. Service Level Objectives (RTO / RPO)

- **Recovery Time Objective (RTO):** `< 15 Minutes`
- **Recovery Point Objective (RPO):** `< 5 Minutes` (WAL Archiving)

---

## 2. Automated Backup Strategy

### 2.1 PostgreSQL Database Backup Routine
- **Frequency:** Full daily backup at `02:00 UTC` + continuous Write-Ahead Log (WAL) archiving every 5 minutes via `pgBackRest` / `WAL-G`.
- **Retention Policy:** Daily backups retained for 30 days; monthly backups retained for 1 year.
- **Backup Execution Command:**
  ```bash
  pg_dump -h $POSTGRES_HOST -U $POSTGRES_USER -F c -b -v -f "/backups/myschool_db_$(date +%Y%m%d_%H%M%S).dump" $POSTGRES_DB
  ```

### 2.2 MinIO / S3 Object Storage Backup Routine
- **Frequency:** Daily sync of document attachments, avatar images, and exported reports to secondary offsite S3 bucket.
- **Sync Command:**
  ```bash
  aws s3 sync s3://myschool-media-production s3://myschool-media-dr-backup --delete
  ```

---

## 3. Step-by-Step Restoration Procedure

In the event of database corruption or data loss:

1. **Isolate Environment:** Set ingress traffic to maintenance mode.
2. **Download Target Backup:** Retrieve latest verified `.dump` file from encrypted backup storage.
3. **Execute Restore Command:**
   ```bash
   pg_restore -h $POSTGRES_HOST -U $POSTGRES_USER -d $POSTGRES_DB --clean --if-exists -v "/backups/myschool_db_target.dump"
   ```
4. **Run Database Validation Script:**
   ```bash
   python rc1_check.py
   ```
5. **Resume Normal Traffic:** Disable maintenance mode and re-enable ingress routes.

---

## 4. Rollback Strategy & Trigger Criteria

### Rollback Criteria (Triggers):
- Greater than 2% HTTP 5xx error rate post-deployment for 5 consecutive minutes.
- Unhandled schema migration failures.
- Failure of core smoke test suite in production environment.

### Rollback Execution Workflow:
1. **Kubernetes Rollback:**
   ```bash
   kubectl rollout undo deployment/myschool-web -n production
   ```
2. **Docker Compose Rollback:**
   ```bash
   docker-compose -f docker-compose.yml up -d --build --no-deps web
   ```
3. **Verify Restored Revision:** Confirm `/api/health` returns `200 OK`.

---

## 5. Disaster Recovery Checklist

- [x] Automated PostgreSQL daily dump cron enabled
- [x] WAL archiving verified
- [x] S3 bucket cross-region replication configured
- [x] Dry-run restoration tested on staging database
- [x] Rollback triggers communicated to release engineering team
