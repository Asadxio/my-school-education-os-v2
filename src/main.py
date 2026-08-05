"""
Education OS — Core Gateway Application.

Assembles all domain routers and production middleware stack:
  - RequestContextMiddleware   (X-Request-ID / X-Correlation-ID propagation)
  - SecurityHeadersMiddleware  (OWASP security headers)
  - RateLimitMiddleware        (Redis-backed, in-memory fallback)
  - CORSMiddleware             (configurable origins)
  - OTLP distributed tracing  (Jaeger / any OTLP collector)
  - Prometheus metrics         (HTTP + custom platform metrics)

Health endpoints:
  GET /health    — simple alive check
  GET /liveness  — process alive check
  GET /readiness — dependency readiness check
  GET /startup   — full startup validation (config, DB, Redis, storage, etc.)
  GET /version   — build information
"""
from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# ── Domain Routers ──────────────────────────────────────────────────────────
from src.domain.lms.presentation.api import router as lms_router
from src.domain.transport.presentation.api import router as transport_router
from src.domain.hostel.presentation.api import router as hostel_router
from src.domain.hrms.presentation.api import router as hrms_router
from src.domain.admissions.presentation.api import router as admissions_router
from src.domain.students.presentation.api import router as students_router
from src.domain.academics.presentation.api import router as academics_router
from src.domain.finance.presentation.api import router as finance_router
from src.domain.documents.presentation.api import router as documents_router
from src.domain.attendance.presentation.api import router as attendance_router
from src.domain.timetable.presentation.api import router as timetable_router
from src.domain.examination.presentation.api import router as examination_router
from src.domain.communication.presentation.api import router as communication_router
from src.domain.communication.presentation.portal_api import router as portal_router
from src.domain.library.presentation.api import router as library_router
from src.domain.inventory.presentation.api import router as inventory_router
from src.domain.finance.presentation.finance_api import router as finance_engine_router
from src.domain.finance.presentation.hardening_api import router as finance_hardening_router
from src.domain.analytics.presentation.intelligence_api import router as intelligence_router
from src.domain.onboarding.presentation.api import router as onboarding_router
from src.domain.billing.presentation.api import router as billing_router
from src.domain.billing.presentation.super_admin_api import router as billing_admin_router
from src.domain.super_admin.presentation.api import router as super_admin_api_router
from src.domain.super_admin.presentation.branding_api import router as branding_api_router
from src.domain.hr.presentation.api import router as hr_router
from src.domain.crm.presentation.api import router as crm_router
from src.domain.integrations.presentation.api import router as integrations_router, webhook_router
from src.domain.ai.presentation.routes import router as ai_router
from src.domain.auth.presentation.api import router as auth_router
from src.domain.automation.presentation.api import router as automation_router
from src.domain.bi.presentation.api import router as bi_router
from src.domain.platform.presentation.api import router as platform_router


# ── Application ─────────────────────────────────────────────────────────────
app = FastAPI(
    title="Education OS Core Gateway",
    version=os.getenv("APP_VERSION", "0.0.0"),
    description="My School Education OS — Production API Gateway",
    docs_url="/docs" if os.getenv("ENVIRONMENT", "development") != "production" else None,
    redoc_url="/redoc" if os.getenv("ENVIRONMENT", "development") != "production" else None,
)


# ── Telemetry (must come before middleware) ─────────────────────────────────
from src.shared.observability.telemetry import setup_telemetry
setup_telemetry("core_gateway", app=app)

# ── Request Context Middleware (inject X-Request-ID / X-Correlation-ID) ────
from src.shared.observability.middleware import RequestContextMiddleware
app.add_middleware(RequestContextMiddleware)

# ── Security Headers Middleware ─────────────────────────────────────────────
from src.shared.security.middleware import SecurityHeadersMiddleware
from src.shared.config.security import SecuritySettings as _SecSettings
_sec = _SecSettings()
app.add_middleware(
    SecurityHeadersMiddleware,
    hsts_max_age=_sec.hsts_max_age,
    csp_policy=_sec.csp_policy,
)

# ── Rate Limit Middleware ───────────────────────────────────────────────────
from src.shared.resilience.rate_limiter import RateLimitMiddleware
from src.shared.caching.redis import redis_client as _redis_client
app.add_middleware(
    RateLimitMiddleware,
    requests=_sec.rate_limit_requests,
    window_seconds=_sec.rate_limit_window_seconds,
    redis_client=_redis_client,
)

# ── CORS Middleware ─────────────────────────────────────────────────────────
_allowed_origins = _sec.get_allowed_origins_list()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True if "*" not in _allowed_origins else False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Domain Routers ──────────────────────────────────────────────────────────
app.include_router(lms_router)
app.include_router(transport_router)
app.include_router(hostel_router)
app.include_router(hrms_router)
app.include_router(admissions_router)
app.include_router(students_router)
app.include_router(academics_router)
app.include_router(finance_router)
app.include_router(documents_router)
app.include_router(attendance_router)
app.include_router(timetable_router)
app.include_router(examination_router)
app.include_router(communication_router)
app.include_router(portal_router)
app.include_router(library_router)
app.include_router(inventory_router)
app.include_router(finance_engine_router)
app.include_router(finance_hardening_router)
app.include_router(intelligence_router)
app.include_router(onboarding_router)
app.include_router(billing_router)
app.include_router(billing_admin_router)
app.include_router(super_admin_api_router)
app.include_router(branding_api_router)
app.include_router(hr_router)
app.include_router(crm_router)
app.include_router(integrations_router)
app.include_router(webhook_router)
app.include_router(ai_router)
app.include_router(auth_router)
app.include_router(automation_router)
app.include_router(bi_router)
app.include_router(platform_router)




# ── Health Endpoints ────────────────────────────────────────────────────────

@app.get("/health", tags=["Infrastructure"])
def health_check():
    """Basic health check — always returns 200 if the process is alive."""
    return {"status": "ok"}


@app.get("/liveness", tags=["Infrastructure"])
def liveness_check():
    """Kubernetes liveness probe — returns 200 if the process is alive."""
    return {"status": "alive"}


@app.get("/readiness", tags=["Infrastructure"])
def readiness_check():
    """
    Kubernetes readiness probe.
    Checks database, Redis, Keycloak, and storage connectivity.
    Returns 503 if any dependency is unavailable.
    """
    from src.shared.events.outbox import SessionLocal
    from sqlalchemy import text
    from src.shared.caching.redis import redis_client
    import urllib.request
    import socket

    status = {
        "status": "ready",
        "database": "up",
        "redis": "up",
        "keycloak": "up",
        "storage": "up",
    }

    # Database
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        status["database"] = f"down ({exc})"
        status["status"] = "partially_ready"
    finally:
        db.close()

    # Redis
    try:
        if not (redis_client and redis_client.ping()):
            status["redis"] = "down"
            status["status"] = "partially_ready"
    except Exception as exc:
        status["redis"] = f"down ({exc})"
        status["status"] = "partially_ready"

    # Keycloak JWKS
    try:
        jwks_url = os.getenv(
            "KEYCLOAK_JWKS_URL",
            "http://localhost:8081/realms/my-school-os/protocol/openid-connect/certs",
        )
        urllib.request.urlopen(jwks_url, timeout=5.0)
    except Exception as exc:
        status["keycloak"] = f"down ({exc})"
        status["status"] = "partially_ready"

    # Storage (MinIO / S3)
    try:
        host = "localhost"
        try:
            socket.gethostbyname("minio")
            host = "minio"
        except socket.gaierror:
            pass
        with socket.create_connection((host, 9000), timeout=2.0):
            pass
    except Exception as exc:
        status["storage"] = f"down ({exc})"
        status["status"] = "partially_ready"

    if status["status"] != "ready":
        from fastapi import HTTPException
        raise HTTPException(status_code=503, detail=status)

    return status


@app.get("/startup", tags=["Infrastructure"])
def startup_validation():
    """
    Full startup validation check.
    Validates: Configuration, Database, Redis, Storage, Vault, Telemetry, Kafka, Migrations, Workers.
    Returns structured readiness information for each component.
    """
    from src.shared.events.outbox import SessionLocal
    from sqlalchemy import text
    from src.shared.caching.redis import redis_client

    components = {}

    # 1. Configuration
    try:
        from src.shared.config.base import get_settings
        settings = get_settings()
        components["configuration"] = {
            "status": "ok",
            "environment": settings.environment,
            "service": settings.service_name,
        }
    except Exception as exc:
        components["configuration"] = {"status": "failed", "error": str(exc)}

    # 2. Database
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        components["database"] = {"status": "ok"}
    except Exception as exc:
        components["database"] = {"status": "failed", "error": str(exc)}
    finally:
        db.close()

    # 3. Redis
    try:
        if redis_client and redis_client.ping():
            components["redis"] = {"status": "ok"}
        else:
            components["redis"] = {"status": "degraded", "error": "Redis client is None or not responding"}
    except Exception as exc:
        components["redis"] = {"status": "failed", "error": str(exc)}

    # 4. Storage
    try:
        from src.shared.storage.factory import StorageFactory
        provider = StorageFactory.from_settings()
        health = provider.health()
        components["storage"] = {
            "status": health.get("status", "unknown"),
            "provider": health.get("provider", "unknown"),
            "latency_ms": health.get("latency_ms"),
        }
    except Exception as exc:
        components["storage"] = {"status": "failed", "error": str(exc)}

    # 5. Vault
    try:
        vault_addr = os.getenv("VAULT_ADDR", "")
        vault_token = os.getenv("VAULT_TOKEN", "")
        if vault_addr and vault_token:
            import urllib.request
            urllib.request.urlopen(f"{vault_addr}/v1/sys/health", timeout=3.0)
            components["vault"] = {"status": "ok"}
        else:
            components["vault"] = {
                "status": "skipped",
                "reason": "VAULT_ADDR or VAULT_TOKEN not configured — using env var secrets",
            }
    except Exception as exc:
        components["vault"] = {"status": "degraded", "error": str(exc)}

    # 6. Telemetry (OTLP)
    try:
        otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
        import socket
        host, port_str = otlp_endpoint.replace("http://", "").replace("https://", "").split(":")
        with socket.create_connection((host, int(port_str)), timeout=2.0):
            pass
        components["telemetry"] = {"status": "ok", "endpoint": otlp_endpoint}
    except Exception as exc:
        components["telemetry"] = {
            "status": "degraded",
            "error": f"OTLP collector not reachable: {exc}",
        }

    # 7. Kafka
    try:
        kafka_brokers = os.getenv("KAFKA_BROKERS", os.getenv("KAFKA_BROKER_URL", "localhost:9092"))
        if kafka_brokers and kafka_brokers not in ("mock", ""):
            import socket
            broker_host, broker_port_str = kafka_brokers.split(":")[0], kafka_brokers.split(":")[-1]
            with socket.create_connection((broker_host, int(broker_port_str)), timeout=2.0):
                pass
            components["kafka"] = {"status": "ok", "brokers": kafka_brokers}
        else:
            components["kafka"] = {"status": "skipped", "reason": "Kafka not configured"}
    except Exception as exc:
        components["kafka"] = {"status": "degraded", "error": str(exc)}

    # 8. Migrations
    try:
        from alembic.runtime.migration import MigrationContext
        from alembic.script import ScriptDirectory
        from alembic.config import Config as AlembicConfig
        from src.shared.events.outbox import engine

        alembic_cfg = AlembicConfig("alembic.ini")
        script = ScriptDirectory.from_config(alembic_cfg)
        with engine.connect() as conn:
            context = MigrationContext.configure(conn)
            current = set(context.get_current_heads())
            heads = set(script.get_heads())
        if current == heads:
            components["migrations"] = {"status": "ok", "current_heads": list(current)}
        else:
            pending = heads - current
            components["migrations"] = {
                "status": "pending",
                "pending_migrations": list(pending),
            }
    except Exception as exc:
        components["migrations"] = {"status": "unknown", "error": str(exc)}

    # 9. Workers (basic check: confirm modules importable)
    try:
        from src.shared.events.outbox_worker import OutboxWorker
        from src.shared.events.consumer_worker import ConsumerWorker
        components["workers"] = {"status": "ok", "workers": ["outbox_worker", "consumer_worker"]}
    except Exception as exc:
        components["workers"] = {"status": "failed", "error": str(exc)}

    # Overall status
    all_ok = all(v.get("status") in ("ok", "skipped", "degraded") for v in components.values())
    any_failed = any(v.get("status") == "failed" for v in components.values())

    overall = "ok" if all_ok and not any_failed else "degraded" if not any_failed else "failed"

    return {"overall": overall, "components": components}


@app.get("/version", tags=["Infrastructure"])
def version_info():
    """
    Returns application build information.
    Values are injected as environment variables at container build time.
    """
    return {
        "version": os.getenv("APP_VERSION", "0.0.0"),
        "git_commit": os.getenv("GIT_COMMIT", "unknown"),
        "build_timestamp": os.getenv("BUILD_TIMESTAMP", "unknown"),
        "environment": os.getenv("ENVIRONMENT", "development"),
        "service": "education-os-core-gateway",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
