#!/usr/bin/env bash
#
# backup-postgres.sh — Automated PostgreSQL backup for My School Education OS
#
# Creates a timestamped pg_dump backup in custom format and enforces a
# rolling retention window of 30 backups.
#
# Environment variables (all optional, sensible defaults provided):
#   POSTGRES_HOST      default: localhost
#   POSTGRES_PORT      default: 5432
#   POSTGRES_USER      default: postgres
#   POSTGRES_PASSWORD  default: postgres
#   POSTGRES_DB        default: myschool_enterprise
#
# Exit codes:
#   0  success
#   1  failure (missing tooling, dump error, etc.)

set -euo pipefail

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
readonly PG_HOST="${POSTGRES_HOST:-localhost}"
readonly PG_PORT="${POSTGRES_PORT:-5432}"
readonly PG_USER="${POSTGRES_USER:-postgres}"
readonly PG_DB="${POSTGRES_DB:-myschool_enterprise}"
export PGPASSWORD="${POSTGRES_PASSWORD:-postgres}"

readonly SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
readonly BACKUP_DIR="${PROJECT_ROOT}/backups/postgres"
readonly RETENTION_COUNT=30

readonly TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
readonly BACKUP_FILE="${BACKUP_DIR}/${PG_DB}_${TIMESTAMP}.dump"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
log()   { printf '[%s] %s\n' "$(date +%Y-%m-%dT%H:%M:%S%z)" "$*"; }
error() { log "ERROR: $*" >&2; }
die()   { error "$*"; exit 1; }

cleanup() {
    unset PGPASSWORD
}
trap cleanup EXIT

# ---------------------------------------------------------------------------
# Pre-flight checks
# ---------------------------------------------------------------------------
command -v pg_dump >/dev/null 2>&1 || die "pg_dump is not installed or not on PATH."

# ---------------------------------------------------------------------------
# Ensure backup directory exists
# ---------------------------------------------------------------------------
mkdir -p "${BACKUP_DIR}"

# ---------------------------------------------------------------------------
# Run backup
# ---------------------------------------------------------------------------
log "Starting PostgreSQL backup"
log "  Host : ${PG_HOST}:${PG_PORT}"
log "  DB   : ${PG_DB}"
log "  User : ${PG_USER}"
log "  Dest : ${BACKUP_FILE}"

if ! pg_dump \
    --host="${PG_HOST}" \
    --port="${PG_PORT}" \
    --username="${PG_USER}" \
    --dbname="${PG_DB}" \
    --format=custom \
    --verbose \
    --file="${BACKUP_FILE}" 2>&1; then
    die "pg_dump failed. Check connection parameters and database availability."
fi

# ---------------------------------------------------------------------------
# Verify output
# ---------------------------------------------------------------------------
if [[ ! -s "${BACKUP_FILE}" ]]; then
    die "Backup file is empty or missing: ${BACKUP_FILE}"
fi

BACKUP_SIZE="$(du -h "${BACKUP_FILE}" | cut -f1)"

log "Backup completed successfully"
log "  File : ${BACKUP_FILE}"
log "  Size : ${BACKUP_SIZE}"

# ---------------------------------------------------------------------------
# Retention — keep the newest RETENTION_COUNT backups, remove the rest
# ---------------------------------------------------------------------------
BACKUP_COUNT="$(find "${BACKUP_DIR}" -maxdepth 1 -name "${PG_DB}_*.dump" -type f | wc -l)"

if (( BACKUP_COUNT > RETENTION_COUNT )); then
    REMOVE_COUNT=$(( BACKUP_COUNT - RETENTION_COUNT ))
    log "Enforcing retention policy: keeping ${RETENTION_COUNT}, removing ${REMOVE_COUNT} old backup(s)"

    find "${BACKUP_DIR}" -maxdepth 1 -name "${PG_DB}_*.dump" -type f -printf '%T@ %p\n' \
        | sort -n \
        | head -n "${REMOVE_COUNT}" \
        | awk '{print $2}' \
        | while IFS= read -r old_file; do
            log "  Removing: ${old_file}"
            rm -f "${old_file}"
          done
fi

log "PostgreSQL backup complete."
