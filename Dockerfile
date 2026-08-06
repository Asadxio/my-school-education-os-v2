# ==============================================================================
# Education OS — Production Multi-Stage Dockerfile
#
# Stage 1 (builder): Install all Python dependencies into /install
# Stage 2 (runtime): Minimal image, non-root user, tini init process,
#                    read-only filesystem where practical, pinned base image.
#
# Build args (injected by CI/CD):
#   APP_VERSION        — semantic version string
#   GIT_COMMIT         — full git SHA
#   BUILD_TIMESTAMP    — ISO-8601 build timestamp
# ==============================================================================

# ── Stage 1: Builder ──────────────────────────────────────────────────────────
FROM python:3.11.9-slim AS builder

LABEL stage="builder"

# Install build dependencies for native extensions (psycopg2, cryptography, etc.)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    libffi-dev \
    libssl-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# Copy dependency manifest first (layer-cache friendly)
COPY requirements.txt .

# Install all deps into a target directory for clean copy to runtime stage
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir --target /install -r requirements.txt

# ── Stage 2: Runtime ──────────────────────────────────────────────────────────
FROM python:3.11.9-slim AS runtime

LABEL maintainer="Education OS Platform Team"
LABEL org.opencontainers.image.title="Education OS Core Gateway"
LABEL org.opencontainers.image.description="My School Education OS — Production API Gateway"

# Install tini (init process) and runtime OS deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    tini \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user and group
RUN groupadd -r -g 1001 appgroup \
    && useradd -r -u 1001 -g appgroup -s /sbin/nologin -d /app appuser

# Copy installed packages from builder
COPY --from=builder /install /usr/local/lib/python3.11/site-packages/

WORKDIR /app

# Copy application source — owned by appuser
COPY --chown=appuser:appgroup ./src /app/src
COPY --chown=appuser:appgroup ./schemas /app/schemas
COPY --chown=appuser:appgroup ./alembic /app/alembic
COPY --chown=appuser:appgroup ./alembic.ini /app/alembic.ini

# Create directories needed at runtime (logs, temp)
RUN mkdir -p /app/storage_data /tmp/education-os \
    && chown -R appuser:appgroup /app /tmp/education-os

# Build-time metadata injected by CI/CD pipeline
ARG APP_VERSION=0.0.0
ARG GIT_COMMIT=unknown
ARG BUILD_TIMESTAMP=unknown

ENV APP_VERSION=${APP_VERSION}
ENV GIT_COMMIT=${GIT_COMMIT}
ENV BUILD_TIMESTAMP=${BUILD_TIMESTAMP}
ENV PYTHONPATH=/app
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV ENVIRONMENT=production

# Switch to non-root user
USER appuser

# Expose application port
EXPOSE 8000

# Kubernetes/Docker healthcheck — polls /health endpoint
HEALTHCHECK \
    --interval=30s \
    --timeout=5s \
    --start-period=30s \
    --retries=3 \
    CMD curl -f http://localhost:${PORT:-8000}/health || exit 1

# tini as PID 1 — ensures proper signal forwarding and zombie reaping
ENTRYPOINT ["/usr/bin/tini", "--"]

# Default: run the core gateway
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--workers", "1", "--no-access-log", "--proxy-headers"]
