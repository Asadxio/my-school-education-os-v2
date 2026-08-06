# Enterprise Database & Disaster Recovery Runbook

## Overview
This runbook provides step-by-step procedures for managing PostgreSQL backups, point-in-time recovery (PITR), storage snapshots, and emergency disaster recovery for MySchool Education OS.

---

## 1. Automated PostgreSQL Database Backups

### Daily Logical Dump Script (`pg_dump`)
```bash
#!/bin/bash
# Backup script: /opt/myschool/scripts/backup_db.sh
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_DIR="/var/backups/myschool/pg"
mkdir -p $BACKUP_DIR

export PGPASSWORD="${POSTGRES_PASSWORD}"
pg_dump -h "${POSTGRES_HOST:-localhost}" \
        -U "${POSTGRES_USER:-postgres}" \
        -d "${POSTGRES_DB:-myschool_db}" \
        -F c \
        -b \
        -v \
        -f "${BACKUP_DIR}/myschool_backup_${TIMESTAMP}.dump"

# Retain last 30 days of backups
find $BACKUP_DIR -name "*.dump" -mtime +30 -exec rm {} \;
```

---

## 2. Database Restore & Recovery Procedure

### Restoring from a Custom Dump (`pg_restore`)
```bash
# Step 1: Drop existing active connections
psql -U postgres -d myschool_db -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'myschool_db' AND pid <> pg_backend_pid();"

# Step 2: Restore snapshot into target database
pg_restore -h localhost \
           -U postgres \
           -d myschool_db \
           --clean \
           --if-exists \
           --verbose \
           /var/backups/myschool/pg/myschool_backup_YYYYMMDD_HHMMSS.dump

# Step 3: Run Alembic migration check to confirm schema integrity
alembic upgrade head
```

---

## 3. Storage & Media Backup Guidance
- **Local Media Storage**: Synchronize `/var/app/uploads/` directory daily using `rsync -avz /var/app/uploads/ /mnt/backup_volume/uploads/`.
- **S3 / MinIO Storage**: Enable bucket versioning and object lifecycle policies for zero-data-loss document retention.

---

## 4. Emergency Disaster Recovery Checklist
1. **Verify Outage Scope**: Confirm backend database or storage failure via `/ready` and `/health` endpoints.
2. **Provision Fresh Environment**: Launch container stack via `docker-compose -f docker-compose.yml up -d`.
3. **Execute DB Restore**: Run restoration script from latest validated snapshot.
4. **Execute Alembic Verification**: Verify DB migrations via `alembic current`.
5. **Verify API Gateway**: Run backend smoke tests to confirm HTTP 200 response across all domain routes.
