# Backup & Restore Foundation

## PostgreSQL Backup Strategy

| Parameter | Value |
| --- | --- |
| **Tool** | `pg_dump` with custom format (`-Fc`) |
| **Schedule** | Daily full backups via cron / scheduled task |
| **Retention** | 30 days rolling window |
| **Storage** | Local `backups/postgres/` + optional S3/MinIO mirror |
| **Script** | `scripts/backup-postgres.sh` |

### Running a Backup

```bash
# Using make
make backup-db

# Direct execution
bash scripts/backup-postgres.sh
```

### Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `POSTGRES_HOST` | `localhost` | Database host |
| `POSTGRES_PORT` | `5432` | Database port |
| `POSTGRES_USER` | `postgres` | Database user |
| `POSTGRES_PASSWORD` | `postgres` | Database password |
| `POSTGRES_DB` | `myschool_enterprise` | Database name |

---

## PostgreSQL Restore Procedure

```bash
# Using make (not yet implemented, use script directly)
bash scripts/restore-postgres.sh <backup_file_path>
```

### Steps

1. **Stop application servers** — `make docker-down` or stop backend containers
2. **Run restore** — `bash scripts/restore-postgres.sh backups/postgres/<file>.dump`
3. **Verify schema** — `make db-migrate` (runs `alembic upgrade head`)
4. **Verify health** — `curl http://localhost:8000/api/v1/health`
5. **Restart services** — `make docker-up && make dev`

---

## MinIO / S3 Backup Strategy

| Parameter | Value |
| --- | --- |
| **Tool** | `mc` (MinIO Client) mirror command |
| **Schedule** | Daily mirror to local `backups/minio/` |
| **Retention** | 30 days rolling window |
| **Script** | `scripts/backup-minio.sh` |

### Running a Backup

```bash
make backup-s3
```

---

## Disaster Recovery Runbook

1. `make docker-down` — Stop all containers
2. `bash scripts/restore-postgres.sh <backup_file>` — Restore database
3. `mc mirror backups/minio/<timestamp>/ myschool/<bucket>` — Restore object storage
4. `make docker-up` — Start infrastructure
5. `make db-migrate` — Verify schema integrity
6. `curl http://localhost:8000/api/v1/health` — Verify health
7. `make dev` — Start application
