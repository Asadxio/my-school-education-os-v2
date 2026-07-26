#!/usr/bin/env bash
#
# backup-minio.sh — Automated MinIO object-storage backup for My School Education OS
#
# Mirrors the configured bucket to a timestamped local directory using the
# MinIO Client (mc).
#
# Environment variables (all optional, sensible defaults provided):
#   MINIO_ALIAS       default: myschool
#   MINIO_ENDPOINT    default: http://localhost:9000
#   MINIO_ACCESS_KEY  default: minioadmin
#   MINIO_SECRET_KEY  default: minioadmin
#   MINIO_BUCKET      default: myschool-enterprise-artifacts
#
# Exit codes:
#   0  success
#   1  failure

set -euo pipefail

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
readonly MC_ALIAS="${MINIO_ALIAS:-myschool}"
readonly MC_ENDPOINT="${MINIO_ENDPOINT:-http://localhost:9000}"
readonly MC_ACCESS_KEY="${MINIO_ACCESS_KEY:-minioadmin}"
readonly MC_SECRET_KEY="${MINIO_SECRET_KEY:-minioadmin}"
readonly MC_BUCKET="${MINIO_BUCKET:-myschool-enterprise-artifacts}"

readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
readonly BACKUP_ROOT="${PROJECT_ROOT}/backups/minio"

readonly TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
readonly BACKUP_DIR="${BACKUP_ROOT}/${MC_BUCKET}_${TIMESTAMP}"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
log()   { printf '[%s] %s\n' "$(date +%Y-%m-%dT%H:%M:%S%z)" "$*"; }
error() { log "ERROR: $*" >&2; }
die()   { error "$*"; exit 1; }

# ---------------------------------------------------------------------------
# Pre-flight checks
# ---------------------------------------------------------------------------
command -v mc >/dev/null 2>&1 || die "mc (MinIO Client) is not installed or not on PATH."

# ---------------------------------------------------------------------------
# Ensure backup directory exists
# ---------------------------------------------------------------------------
mkdir -p "${BACKUP_DIR}"

# ---------------------------------------------------------------------------
# Configure MinIO alias (idempotent — overwrites if already exists)
# ---------------------------------------------------------------------------
log "Configuring MinIO alias '${MC_ALIAS}'"
if ! mc alias set "${MC_ALIAS}" "${MC_ENDPOINT}" "${MC_ACCESS_KEY}" "${MC_SECRET_KEY}" --api S3v4 >/dev/null 2>&1; then
    die "Failed to configure MinIO alias. Check endpoint and credentials."
fi

# ---------------------------------------------------------------------------
# Verify bucket exists
# ---------------------------------------------------------------------------
log "Verifying bucket '${MC_BUCKET}' exists on '${MC_ALIAS}'"
if ! mc ls "${MC_ALIAS}/${MC_BUCKET}" >/dev/null 2>&1; then
    die "Bucket '${MC_BUCKET}' does not exist or is not accessible on '${MC_ALIAS}'."
fi

# ---------------------------------------------------------------------------
# Mirror bucket to local directory
# ---------------------------------------------------------------------------
log "Starting MinIO backup"
log "  Source : ${MC_ALIAS}/${MC_BUCKET}"
log "  Dest   : ${BACKUP_DIR}"

if ! mc mirror --overwrite "${MC_ALIAS}/${MC_BUCKET}" "${BACKUP_DIR}" 2>&1; then
    die "mc mirror failed. Check connectivity and bucket permissions."
fi

# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------
FILE_COUNT="$(find "${BACKUP_DIR}" -type f | wc -l)"
TOTAL_SIZE="$(du -sh "${BACKUP_DIR}" | cut -f1)"

log "MinIO backup completed successfully"
log "  Directory : ${BACKUP_DIR}"
log "  Files     : ${FILE_COUNT}"
log "  Size      : ${TOTAL_SIZE}"
