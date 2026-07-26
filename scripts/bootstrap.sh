#!/usr/bin/env bash
# ==============================================================================
# My School Education OS — Bootstrap Script (Linux / macOS)
# One-command project setup for new developers.
# ==============================================================================
set -euo pipefail

# -- Color codes ---------------------------------------------------------------
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
RESET='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

# -- Helpers -------------------------------------------------------------------

log_info()    { echo -e "${CYAN}ℹ  $1${RESET}"; }
log_success() { echo -e "${GREEN}✅ $1${RESET}"; }
log_warn()    { echo -e "${YELLOW}⚠  $1${RESET}"; }
log_error()   { echo -e "${RED}❌ $1${RESET}"; }

check_command() {
    if ! command -v "$1" &> /dev/null; then
        log_error "$1 is not installed. $2"
        exit 1
    fi
}

check_version() {
    local cmd="$1"
    local required_major="$2"
    local required_minor="${3:-0}"
    local version_output
    local major
    local minor

    version_output=$("$cmd" --version 2>&1 | grep -oP '\d+\.\d+' | head -1)
    major=$(echo "$version_output" | cut -d. -f1)
    minor=$(echo "$version_output" | cut -d. -f2)

    if [[ "$major" -lt "$required_major" ]] || \
       { [[ "$major" -eq "$required_major" ]] && [[ "$minor" -lt "$required_minor" ]]; }; then
        log_error "$cmd version $required_major.$required_minor+ is required (found $version_output)."
        exit 1
    fi
    log_success "$cmd version $version_output detected."
}

# ==============================================================================
# 1. Prerequisite Checks
# ==============================================================================

echo ""
echo -e "${CYAN}╔══════════════════════════════════════════════════════════════╗${RESET}"
echo -e "${CYAN}║   My School Education OS — Project Bootstrap                ║${RESET}"
echo -e "${CYAN}╚══════════════════════════════════════════════════════════════╝${RESET}"
echo ""

log_info "Checking prerequisites..."

check_command "node"    "Install Node.js >= 20: https://nodejs.org"
check_command "python"  "Install Python >= 3.12: https://python.org"
check_command "docker"  "Install Docker Desktop: https://docker.com/products/docker-desktop"
check_command "npm"     "npm should be bundled with Node.js."
check_command "pip"     "pip should be bundled with Python."

check_version "node"   20
check_version "python" 3 12

# Verify Docker daemon is running
if ! docker info &> /dev/null; then
    log_error "Docker daemon is not running. Please start Docker Desktop and try again."
    exit 1
fi
log_success "Docker daemon is running."

echo ""

# ==============================================================================
# 2. Environment File
# ==============================================================================

log_info "Setting up environment configuration..."

cd "$PROJECT_ROOT"

if [ ! -f .env ]; then
    cp .env.example .env
    log_success "Created .env from .env.example"
else
    log_warn ".env already exists — skipping copy."
fi

echo ""

# ==============================================================================
# 3. Install Dependencies
# ==============================================================================

log_info "Installing Node.js dependencies..."
npm ci --legacy-peer-deps
log_success "Node.js dependencies installed."

echo ""

log_info "Installing Python dependencies..."
pip install -r backend/requirements.txt
log_success "Python dependencies installed."

echo ""

# ==============================================================================
# 4. Start Infrastructure Services
# ==============================================================================

log_info "Starting infrastructure services (PostgreSQL, Redis, MinIO)..."
docker compose -f infra/docker-compose.yml up -d postgres redis minio
log_success "Infrastructure containers started."

echo ""

# ==============================================================================
# 5. Wait for PostgreSQL Health
# ==============================================================================

log_info "Waiting for PostgreSQL to be healthy..."

MAX_RETRIES=30
RETRY_INTERVAL=2
retry_count=0

while [ $retry_count -lt $MAX_RETRIES ]; do
    if docker exec myschool_postgres pg_isready -U postgres -d myschool_enterprise &> /dev/null; then
        log_success "PostgreSQL is healthy and accepting connections."
        break
    fi
    retry_count=$((retry_count + 1))
    if [ $retry_count -eq $MAX_RETRIES ]; then
        log_error "PostgreSQL failed to become healthy after $((MAX_RETRIES * RETRY_INTERVAL)) seconds."
        exit 1
    fi
    sleep $RETRY_INTERVAL
done

echo ""

# ==============================================================================
# 6. Validate Environment
# ==============================================================================

log_info "Validating environment configuration..."
python scripts/validate-env.py
log_success "Environment validation passed."

echo ""

# ==============================================================================
# 7. Success Summary
# ==============================================================================

echo -e "${GREEN}╔══════════════════════════════════════════════════════════════╗${RESET}"
echo -e "${GREEN}║   ✅ Bootstrap Complete!                                    ║${RESET}"
echo -e "${GREEN}╠══════════════════════════════════════════════════════════════╣${RESET}"
echo -e "${GREEN}║                                                              ║${RESET}"
echo -e "${GREEN}║   Services running:                                          ║${RESET}"
echo -e "${GREEN}║     • PostgreSQL  → localhost:5432                           ║${RESET}"
echo -e "${GREEN}║     • Redis       → localhost:6379                           ║${RESET}"
echo -e "${GREEN}║     • MinIO       → localhost:9000 (console: 9001)           ║${RESET}"
echo -e "${GREEN}║                                                              ║${RESET}"
echo -e "${GREEN}║   Next steps:                                                ║${RESET}"
echo -e "${GREEN}║     1. make dev          — Start backend + web servers       ║${RESET}"
echo -e "${GREEN}║     2. make dev-mobile   — Start mobile dev server           ║${RESET}"
echo -e "${GREEN}║     3. make test         — Run the full test suite           ║${RESET}"
echo -e "${GREEN}║     4. make db-migrate   — Run database migrations           ║${RESET}"
echo -e "${GREEN}║                                                              ║${RESET}"
echo -e "${GREEN}║   Useful URLs:                                               ║${RESET}"
echo -e "${GREEN}║     • Backend API  → http://localhost:8000                   ║${RESET}"
echo -e "${GREEN}║     • Web App      → http://localhost:3000                   ║${RESET}"
echo -e "${GREEN}║     • API Docs     → http://localhost:8000/docs              ║${RESET}"
echo -e "${GREEN}║     • MinIO Console→ http://localhost:9001                   ║${RESET}"
echo -e "${GREEN}║                                                              ║${RESET}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════════╝${RESET}"
echo ""
