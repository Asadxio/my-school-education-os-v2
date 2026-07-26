#!/usr/bin/env bash
#
# restore-postgres.sh — PostgreSQL restore for My School Education OS
#
# Restores a pg_dump custom-format backup into the target database.
#
# Usage:
#   ./scripts/restore-postgres.sh <backup-file>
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
#   1  failure

set -euo pipefail

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
readonly PG_HOST="${POSTGRES_HOST:-localhost}"
readonly PG_PORT="${POSTGRES_PORT:-5432}"
readonly PG_USER="${POSTGRES_USER:-postgres}"
readonly PG_DB="${POSTGRES_DB:-myschool_enterprise}"
export PGPASSWORD="${POSTGRES_PASSWORD:-postgres}"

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

usage() {
    echo "Usage: $0 <backup-file>"
    echo ""
    echo "Restores a PostgreSQL custom-format dump into the target database."
    echo ""
    echo "Environment variables:"
    echo "  POSTGRES_HOST      (default: localhost)"
    echo "  POSTGRES_PORT      (default: 5432)"
    echo "  POSTGRES_USER      (default: postgres)"
    echo "  POSTGRES_PASSWORD  (default: postgres)"
    echo "  POSTGRES_DB        (default: myschool_enterprise)"
    exit 1
}

# ---------------------------------------------------------------------------
# Argument validation
# ---------------------------------------------------------------------------
if [[ $# -lt 1 ]]; then
    error "Missing required argument: backup file path."
    usage
fi

readonly BACKUP_FILE="$1"

if [[ ! -f "${BACKUP_FILE}" ]]; then
    die "Backup file does not exist: ${BACKUP_FILE}"
fi

if [[ ! -s "${BACKUP_FILE}" ]]; then
    die "Backup file is empty: ${BACKUP_FILE}"
fi

# ---------------------------------------------------------------------------
# Pre-flight checks
# ---------------------------------------------------------------------------
command -v pg_restore >/dev/null 2>&1 || die "pg_restore is not installed or not on PATH."

# ---------------------------------------------------------------------------
# Restore
# ---------------------------------------------------------------------------
BACKUP_SIZE="$(du -h "${BACKUP_FILE}" | cut -f1)"

log "Starting PostgreSQL restore"
log "  Host   : ${PG_HOST}:${PG_PORT}"
log "  DB     : ${PG_DB}"
log "  User   : ${PG_USER}"
log "  Source : ${BACKUP_FILE} (${BACKUP_SIZE})"

if ! pg_restore \
    --host="${PG_HOST}" \
    --port="${PG_PORT}" \
    --username="${PG_USER}" \
    --dbname="${PG_DB}" \
    --clean \
    --if-exists \
    --verbose \
    "${BACKUP_FILE}" 2>&1; then
    die "pg_restore failed. Check connection parameters and backup file integrity."
fi

log "PostgreSQL restore completed successfully."
log "  Database '${PG_DB}' has been restored from: ${BACKUP_FILE}"
