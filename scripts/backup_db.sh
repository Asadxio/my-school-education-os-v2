#!/usr/bin/env bash
# ==============================================================================
# Education OS — PostgreSQL Backup Script
#
# Steps:
#   1. pg_dump → compressed .sql.gz with timestamp
#   2. Upload to S3 backup bucket
#   3. Restore verification (pg_restore --list integrity check)
#   4. 30-day retention cleanup (delete old backups from S3)
#
# Required environment variables:
#   PGHOST, PGPORT, PGUSER, PGPASSWORD, PGDATABASE
#   BACKUP_S3_BUCKET
#   AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_DEFAULT_REGION
#   BACKUP_RETENTION_DAYS (default: 30)
#
# Exit codes:
#   0 — success
#   1 — backup failed
#   2 — upload failed
#   3 — restore verification failed
# ==============================================================================
set -euo pipefail

# ── Configuration ──────────────────────────────────────────────────────────────
TIMESTAMP=$(date -u +"%Y%m%dT%H%M%SZ")
DB_NAME="${PGDATABASE:-core_db}"
BACKUP_FILE="/tmp/backup_${DB_NAME}_${TIMESTAMP}.sql.gz"
S3_BUCKET="${BACKUP_S3_BUCKET}"
S3_PREFIX="db-backups/${DB_NAME}"
S3_KEY="${S3_PREFIX}/backup_${DB_NAME}_${TIMESTAMP}.sql.gz"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-30}"

echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] INFO: Starting PostgreSQL backup"
echo "  Database : ${DB_NAME}"
echo "  Host     : ${PGHOST}:${PGPORT:-5432}"
echo "  Target   : s3://${S3_BUCKET}/${S3_KEY}"

# ── Step 1: pg_dump ────────────────────────────────────────────────────────────
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] INFO: Running pg_dump..."
if ! pg_dump \
    --host="${PGHOST}" \
    --port="${PGPORT:-5432}" \
    --username="${PGUSER}" \
    --format=custom \
    --no-password \
    "${DB_NAME}" \
    | gzip > "${BACKUP_FILE}"; then
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] ERROR: pg_dump failed" >&2
    exit 1
fi

BACKUP_SIZE=$(du -sh "${BACKUP_FILE}" | cut -f1)
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] INFO: Backup created: ${BACKUP_FILE} (${BACKUP_SIZE})"

# ── Step 2: Upload to S3 ───────────────────────────────────────────────────────
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] INFO: Uploading to S3..."
if ! aws s3 cp \
    "${BACKUP_FILE}" \
    "s3://${S3_BUCKET}/${S3_KEY}" \
    --storage-class STANDARD_IA \
    --metadata "db=${DB_NAME},timestamp=${TIMESTAMP},host=${PGHOST}"; then
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] ERROR: S3 upload failed" >&2
    exit 2
fi
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] INFO: Upload complete: s3://${S3_BUCKET}/${S3_KEY}"

# ── Step 3: Restore Verification ──────────────────────────────────────────────
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] INFO: Verifying backup integrity..."
VERIFY_FILE="/tmp/verify_${TIMESTAMP}.sql.gz"

# Download and verify archive listing
if ! aws s3 cp "s3://${S3_BUCKET}/${S3_KEY}" "${VERIFY_FILE}" --quiet; then
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] ERROR: Failed to download backup for verification" >&2
    exit 3
fi

if ! gunzip -t "${VERIFY_FILE}"; then
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] ERROR: Backup archive is corrupted (gzip integrity check failed)" >&2
    rm -f "${VERIFY_FILE}"
    exit 3
fi

# pg_restore --list reads the archive table of contents without touching DB
UNZIPPED_FILE="/tmp/verify_unzipped_${TIMESTAMP}.sql"
gunzip -c "${VERIFY_FILE}" > "${UNZIPPED_FILE}"
if ! pg_restore --list "${UNZIPPED_FILE}" > /dev/null 2>&1; then
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] ERROR: pg_restore integrity check failed" >&2
    rm -f "${VERIFY_FILE}" "${UNZIPPED_FILE}"
    exit 3
fi
rm -f "${VERIFY_FILE}" "${UNZIPPED_FILE}"
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] INFO: Restore verification passed"

# ── Step 4: Retention Cleanup ─────────────────────────────────────────────────
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] INFO: Applying ${RETENTION_DAYS}-day retention policy..."
CUTOFF_DATE=$(date -u -d "${RETENTION_DAYS} days ago" +%Y-%m-%dT%H:%M:%SZ 2>/dev/null \
    || date -u -v-${RETENTION_DAYS}d +%Y-%m-%dT%H:%M:%SZ)  # macOS fallback

# List all backups, filter those older than retention window, delete
aws s3 ls "s3://${S3_BUCKET}/${S3_PREFIX}/" \
    | awk '{print $4}' \
    | while read -r key; do
        OBJECT_DATE=$(echo "${key}" | grep -oP '\d{8}T\d{6}Z' | sed 's/T/ /' | sed 's/Z//')
        if [[ "${OBJECT_DATE}" < "${CUTOFF_DATE/T/ }" ]]; then
            echo "  Deleting old backup: ${key}"
            aws s3 rm "s3://${S3_BUCKET}/${S3_PREFIX}/${key}"
        fi
    done

# ── Cleanup local temp files ───────────────────────────────────────────────────
rm -f "${BACKUP_FILE}"

echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] INFO: Backup completed successfully"
exit 0
