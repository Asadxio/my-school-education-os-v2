# ==============================================================================
# My School Education OS — Bootstrap Script (Windows PowerShell)
# One-command project setup for new developers.
# ==============================================================================

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $ProjectRoot

# -- Helpers -------------------------------------------------------------------

function Write-Info    { param([string]$Msg) Write-Host "ℹ  $Msg" -ForegroundColor Cyan }
function Write-Success { param([string]$Msg) Write-Host "✅ $Msg" -ForegroundColor Green }
function Write-Warn    { param([string]$Msg) Write-Host "⚠  $Msg" -ForegroundColor Yellow }
function Write-Err     { param([string]$Msg) Write-Host "❌ $Msg" -ForegroundColor Red }

function Assert-Command {
    param([string]$Name, [string]$HelpUrl)
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        Write-Err "$Name is not installed. See: $HelpUrl"
        exit 1
    }
}

function Assert-MinVersion {
    param([string]$Command, [int]$RequiredMajor, [int]$RequiredMinor = 0)

    $raw = & $Command --version 2>&1 | Out-String
    if ($raw -match '(\d+)\.(\d+)') {
        $major = [int]$Matches[1]
        $minor = [int]$Matches[2]
    } else {
        Write-Err "Could not parse version from '$Command --version'."
        exit 1
    }

    if ($major -lt $RequiredMajor -or ($major -eq $RequiredMajor -and $minor -lt $RequiredMinor)) {
        Write-Err "$Command version $RequiredMajor.$RequiredMinor+ is required (found $major.$minor)."
        exit 1
    }
    Write-Success "$Command version $major.$minor detected."
}

# ==============================================================================
# 1. Prerequisite Checks
# ==============================================================================

Write-Host ""
Write-Host "╔══════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║   My School Education OS — Project Bootstrap (Windows)      ║" -ForegroundColor Cyan
Write-Host "╚══════════════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

Write-Info "Checking prerequisites..."

Assert-Command "node"   "https://nodejs.org"
Assert-Command "python" "https://python.org"
Assert-Command "docker" "https://docker.com/products/docker-desktop"
Assert-Command "npm"    "npm should be bundled with Node.js"
Assert-Command "pip"    "pip should be bundled with Python"

Assert-MinVersion "node"   20
Assert-MinVersion "python" 3 12

# Verify Docker daemon is running
try {
    docker info 2>&1 | Out-Null
    Write-Success "Docker daemon is running."
} catch {
    Write-Err "Docker daemon is not running. Please start Docker Desktop and try again."
    exit 1
}

Write-Host ""

# ==============================================================================
# 2. Environment File
# ==============================================================================

Write-Info "Setting up environment configuration..."

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Success "Created .env from .env.example"
} else {
    Write-Warn ".env already exists — skipping copy."
}

Write-Host ""

# ==============================================================================
# 3. Install Dependencies
# ==============================================================================

Write-Info "Installing Node.js dependencies..."
npm ci --legacy-peer-deps
if ($LASTEXITCODE -ne 0) { Write-Err "npm ci failed."; exit 1 }
Write-Success "Node.js dependencies installed."

Write-Host ""

Write-Info "Installing Python dependencies..."
pip install -r backend/requirements.txt
if ($LASTEXITCODE -ne 0) { Write-Err "pip install failed."; exit 1 }
Write-Success "Python dependencies installed."

Write-Host ""

# ==============================================================================
# 4. Start Infrastructure Services
# ==============================================================================

Write-Info "Starting infrastructure services (PostgreSQL, Redis, MinIO)..."
docker compose -f infra/docker-compose.yml up -d postgres redis minio
if ($LASTEXITCODE -ne 0) { Write-Err "docker compose up failed."; exit 1 }
Write-Success "Infrastructure containers started."

Write-Host ""

# ==============================================================================
# 5. Wait for PostgreSQL Health
# ==============================================================================

Write-Info "Waiting for PostgreSQL to be healthy..."

$maxRetries = 30
$retryInterval = 2
$retryCount = 0

while ($retryCount -lt $maxRetries) {
    try {
        $result = docker exec myschool_postgres pg_isready -U postgres -d myschool_enterprise 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-Success "PostgreSQL is healthy and accepting connections."
            break
        }
    } catch {
        # pg_isready not ready yet
    }

    $retryCount++
    if ($retryCount -eq $maxRetries) {
        Write-Err "PostgreSQL failed to become healthy after $($maxRetries * $retryInterval) seconds."
        exit 1
    }
    Start-Sleep -Seconds $retryInterval
}

Write-Host ""

# ==============================================================================
# 6. Validate Environment
# ==============================================================================

Write-Info "Validating environment configuration..."
python scripts/validate-env.py
if ($LASTEXITCODE -ne 0) { Write-Err "Environment validation failed."; exit 1 }
Write-Success "Environment validation passed."

Write-Host ""

# ==============================================================================
# 7. Success Summary
# ==============================================================================

Write-Host "╔══════════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║   ✅ Bootstrap Complete!                                    ║" -ForegroundColor Green
Write-Host "╠══════════════════════════════════════════════════════════════╣" -ForegroundColor Green
Write-Host "║                                                              ║" -ForegroundColor Green
Write-Host "║   Services running:                                          ║" -ForegroundColor Green
Write-Host "║     • PostgreSQL  → localhost:5432                           ║" -ForegroundColor Green
Write-Host "║     • Redis       → localhost:6379                           ║" -ForegroundColor Green
Write-Host "║     • MinIO       → localhost:9000 (console: 9001)           ║" -ForegroundColor Green
Write-Host "║                                                              ║" -ForegroundColor Green
Write-Host "║   Next steps:                                                ║" -ForegroundColor Green
Write-Host "║     1. make dev          — Start backend + web servers       ║" -ForegroundColor Green
Write-Host "║     2. make dev-mobile   — Start mobile dev server           ║" -ForegroundColor Green
Write-Host "║     3. make test         — Run the full test suite           ║" -ForegroundColor Green
Write-Host "║     4. make db-migrate   — Run database migrations           ║" -ForegroundColor Green
Write-Host "║                                                              ║" -ForegroundColor Green
Write-Host "║   Useful URLs:                                               ║" -ForegroundColor Green
Write-Host "║     • Backend API  → http://localhost:8000                   ║" -ForegroundColor Green
Write-Host "║     • Web App      → http://localhost:3000                   ║" -ForegroundColor Green
Write-Host "║     • API Docs     → http://localhost:8000/docs              ║" -ForegroundColor Green
Write-Host "║     • MinIO Console→ http://localhost:9001                   ║" -ForegroundColor Green
Write-Host "║                                                              ║" -ForegroundColor Green
Write-Host "╚══════════════════════════════════════════════════════════════╝" -ForegroundColor Green
Write-Host ""
