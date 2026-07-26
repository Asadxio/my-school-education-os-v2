# Local Development Setup

> Complete guide to setting up **My School Education OS** for local development.

---

## Prerequisites

Ensure the following tools are installed before proceeding:

| Tool            | Minimum Version | Installation                                           |
|-----------------|-----------------|--------------------------------------------------------|
| **Node.js**     | 20.0+           | [nodejs.org](https://nodejs.org)                       |
| **Python**      | 3.12+           | [python.org](https://python.org)                       |
| **Docker**      | 24.0+           | [Docker Desktop](https://docker.com/products/docker-desktop) |
| **Git**         | 2.40+           | [git-scm.com](https://git-scm.com)                    |

Verify your installations:

```bash
node --version    # v20.x.x or higher
python --version  # 3.12.x or higher
docker --version  # 24.x.x or higher
git --version     # 2.40.x or higher
```

---

## Quick Start

### One Command (recommended)

**Linux / macOS:**
```bash
git clone <repo-url> myschool-education-os
cd myschool-education-os
bash scripts/bootstrap.sh
```

**Windows (PowerShell):**
```powershell
git clone <repo-url> myschool-education-os
cd myschool-education-os
.\scripts\bootstrap.ps1
```

**Using Make (any platform with Make installed):**
```bash
make bootstrap
```

This will:
1. Verify all prerequisites are installed
2. Copy `.env.example` → `.env` (if `.env` doesn't exist)
3. Install Node.js and Python dependencies
4. Start PostgreSQL, Redis, and MinIO containers
5. Wait for database health checks to pass
6. Validate environment configuration

After bootstrap completes, start the dev servers:
```bash
make dev
```

---

## Manual Setup

If you prefer step-by-step control, follow these instructions:

### 1. Clone the Repository

```bash
git clone <repo-url> myschool-education-os
cd myschool-education-os
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Review `.env` and adjust values as needed. The defaults work for local development.

### 3. Install Dependencies

```bash
# Node.js packages (monorepo workspaces)
npm ci --legacy-peer-deps

# Python packages (backend)
pip install -r backend/requirements.txt
```

### 4. Start Infrastructure

```bash
# Start PostgreSQL, Redis, and MinIO
docker compose -f infra/docker-compose.yml up -d postgres redis minio
```

Wait for services to be healthy:
```bash
# Check PostgreSQL
docker exec myschool_postgres pg_isready -U postgres

# Check Redis
docker exec myschool_redis redis-cli ping
```

### 5. Run Database Migrations

```bash
cd backend
alembic upgrade head
cd ..
```

### 6. Validate Environment

```bash
python scripts/validate-env.py
```

### 7. Start Dev Servers

```bash
# All servers (backend + web)
make dev

# Or individually:
make dev-backend   # FastAPI on http://localhost:8000
make dev-web       # Next.js on http://localhost:3000
make dev-mobile    # Expo dev server
```

---

## Environment Variables

The `.env` file controls all runtime configuration. Key variables:

| Variable             | Description                           | Default                          |
|----------------------|---------------------------------------|----------------------------------|
| `ENVIRONMENT`        | Runtime profile                       | `development`                    |
| `DATABASE_URL`       | PostgreSQL connection string          | `postgresql+asyncpg://...`       |
| `REDIS_URL`          | Redis connection string               | `redis://localhost:6379/0`       |
| `JWT_SECRET_KEY`     | JWT signing secret (≥32 chars in prod)| Template value                   |
| `DEFAULT_TENANT_ID`  | Default enterprise tenant UUID        | UUIDv7                           |
| `S3_ENDPOINT_URL`    | MinIO / S3 endpoint                   | `http://localhost:9000`          |
| `S3_ACCESS_KEY`      | MinIO access key                      | `minioadmin`                     |
| `S3_SECRET_KEY`      | MinIO secret key                      | `minioadmin`                     |
| `ALLOWED_ORIGINS`    | CORS allowed origins                  | `http://localhost:3000,...`       |

> **Security Note:** In staging/production, `JWT_SECRET_KEY` must be ≥ 32 characters and must not contain the default template string. The environment validator enforces this.

---

## Running Services

### Backend (FastAPI)

```bash
make dev-backend
# → http://localhost:8000
# → Swagger docs: http://localhost:8000/docs
# → ReDoc: http://localhost:8000/redoc
```

The backend runs with `--reload` for automatic restarts on code changes.

### Web (Next.js)

```bash
make dev-web
# → http://localhost:3000
```

### Mobile (Expo)

```bash
make dev-mobile
# Scan the QR code with Expo Go, or press 'i' for iOS / 'a' for Android simulator
```

### All Services Together

```bash
make dev
# Starts docker infra, then backend + web concurrently
```

---

## Testing

### Run All Tests

```bash
make test
```

### Backend Tests

```bash
make test-backend
# Runs: cd backend && pytest -v
```

### Frontend Tests

```bash
make test-frontend
# Runs jest for @myschool/shared and @myschool/mobile workspaces
```

### Type Checking

```bash
make typecheck
```

### Linting

```bash
make lint
```

---

## Docker Development

### Full Stack in Docker

```bash
# Build and start everything
make docker-build
make docker-up

# View logs
make docker-logs

# Stop
make docker-down
```

### Infrastructure Only

For local development, you typically only run infrastructure in Docker:

```bash
docker compose -f infra/docker-compose.yml up -d postgres redis minio
```

### Monitoring Stack

```bash
make monitoring-up    # Start Prometheus, Grafana, etc.
make monitoring-down  # Stop monitoring
```

---

## Database Management

### Migrations

```bash
make db-migrate                        # Apply all pending migrations
make db-rollback                       # Rollback the last migration
make db-revision MSG="add users table" # Create a new migration
```

### Seed Data

```bash
cd backend
python -m src.core.seed
```

---

## Troubleshooting

### Port Already in Use

**Symptom:** `Error: listen EADDRINUSE :::8000` or similar.

**Fix:** Find and kill the process using the port:
```bash
# Linux / macOS
lsof -ti:8000 | xargs kill -9

# Windows (PowerShell)
Get-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess | Stop-Process -Force
```

### Docker Containers Won't Start

**Symptom:** `docker compose up` fails or containers keep restarting.

**Fix:**
1. Ensure Docker Desktop is running
2. Check available disk space (`docker system df`)
3. Prune unused resources: `docker system prune -a --volumes`
4. Check container logs: `make docker-logs`

### PostgreSQL Connection Refused

**Symptom:** Backend can't connect to the database.

**Fix:**
1. Verify the container is running: `docker ps | grep myschool_postgres`
2. Check it's healthy: `docker exec myschool_postgres pg_isready -U postgres`
3. Verify `DATABASE_URL` in `.env` points to `localhost:5432`
4. Restart the container: `docker restart myschool_postgres`

### npm ci Fails with Peer Dependency Errors

**Symptom:** `npm ci` fails with `ERESOLVE` errors.

**Fix:** The project uses `--legacy-peer-deps`. Always install with:
```bash
npm ci --legacy-peer-deps
```

### Python Import Errors

**Symptom:** `ModuleNotFoundError` when running the backend.

**Fix:**
1. Ensure you've installed dependencies: `pip install -r backend/requirements.txt`
2. Verify you're using Python 3.12+: `python --version`
3. If using a virtual environment, ensure it's activated

### Alembic Migration Conflicts

**Symptom:** `alembic upgrade head` fails with "Can't locate revision" errors.

**Fix:**
1. Check current revision: `cd backend && alembic current`
2. View migration history: `cd backend && alembic history`
3. If heads diverged, merge them: `cd backend && alembic merge heads -m "merge migrations"`

### MinIO Bucket Not Found

**Symptom:** File upload fails with bucket not found error.

**Fix:** Create the default bucket manually:
```bash
docker exec myschool_s3 mc alias set local http://localhost:9000 minioadmin minioadmin
docker exec myschool_s3 mc mb local/myschool-enterprise-artifacts
```

Or access the MinIO Console at `http://localhost:9001` (login: `minioadmin` / `minioadmin`).

### Environment Validation Fails

**Symptom:** `python scripts/validate-env.py` exits with errors.

**Fix:**
1. Ensure `.env` exists: `cp .env.example .env`
2. Check for empty required values in `.env`
3. In staging/production, ensure `JWT_SECRET_KEY` is ≥ 32 characters and not the default template

### Clean Slate Reset

If everything is broken, start fresh:
```bash
make clean
make docker-down
docker volume rm $(docker volume ls -q | grep myschool) 2>/dev/null || true
make bootstrap
```
