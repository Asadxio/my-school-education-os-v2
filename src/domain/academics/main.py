from fastapi import FastAPI, Depends, Request
from src.domain.academics.presentation.api import router
from src.shared.events.outbox import SessionLocal

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

app = FastAPI(title="Academics Service")
from src.shared.observability.logging import configure_platform_logger
from src.shared.observability.telemetry import setup_telemetry
configure_platform_logger("academics")
setup_telemetry("academics", app=app)


# ── Health / Ready ──────────────────────────────────────────────────────────
@app.get("/health")
@app.get("/api/v1/academics/health")
def health():
    return {"status": "ok", "service": "academics"}

@app.get("/liveness")
def liveness():
    return {"status": "alive"}

@app.get("/readiness")
@app.get("/api/v1/academics/ready")
def ready():
    return {"status": "ready"}

app.include_router(router)
