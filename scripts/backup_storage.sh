#!/usr/bin/env bash
# ==============================================================================
# Education OS — Object Storage Backup Script (MinIO → S3 Remote Bucket)
#
# Uses MinIO Client (mc) to mirror the primary MinIO bucket to a remote
# backup S3-compatible bucket.
#
# Required environment variables:
#   MINIO_ENDPOINT      — MinIO server URL (e.g. http://minio:9000)
#   MINIO_ACCESS_KEY    — MinIO access key
#   MINIO_SECRET_KEY    — MinIO secret key
#   MINIO_BUCKET        — Source bucket name
#   BACKUP_S3_ENDPOINT  — Backup destination endpoint (or AWS S3)
#   BACKUP_S3_ACCESS_KEY
#   BACKUP_S3_SECRET_KEY
#   BACKUP_S3_BUCKET    — Destination bucket name
# ==============================================================================
set -euo pipefail

TIMESTAMP=$(date -u +"%Y%m%dT%H%M%SZ")
echo "[${TIMESTAMP}] INFO: Starting storage backup (MinIO → S3)"

# ── Configure mc aliases ────────────────────────────────────────────────────
mc alias set source \
    "${MINIO_ENDPOINT}" \
    "${MINIO_ACCESS_KEY}" \
    "${MINIO_SECRET_KEY}" \
    --api s3v4 --quiet

mc alias set destination \
    "${BACKUP_S3_ENDPOINT:-https://s3.amazonaws.com}" \
    "${BACKUP_S3_ACCESS_KEY}" \
    "${BACKUP_S3_SECRET_KEY}" \
    --api s3v4 --quiet

# ── Mirror source → destination ─────────────────────────────────────────────
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] INFO: Mirroring ${MINIO_BUCKET} → ${BACKUP_S3_BUCKET}..."
if ! mc mirror \
    --overwrite \
    --remove \
    "source/${MINIO_BUCKET}" \
    "destination/${BACKUP_S3_BUCKET}/storage-mirror"; then
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] ERROR: Storage mirror failed" >&2
    exit 1
fi

# ── Verify objects synced ───────────────────────────────────────────────────
SOURCE_COUNT=$(mc ls --recursive "source/${MINIO_BUCKET}" | wc -l)
DEST_COUNT=$(mc ls --recursive "destination/${BACKUP_S3_BUCKET}/storage-mirror" | wc -l)
echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] INFO: Source objects: ${SOURCE_COUNT}, Destination objects: ${DEST_COUNT}"

if [ "${SOURCE_COUNT}" -ne "${DEST_COUNT}" ]; then
    echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] WARNING: Object count mismatch. Verify sync manually." >&2
fi

echo "[$(date -u +%Y-%m-%dT%H:%M:%SZ)] INFO: Storage backup completed successfully"
exit 0
