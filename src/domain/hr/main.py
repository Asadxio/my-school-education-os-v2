from fastapi import FastAPI, Depends

from src.domain.hr.application.services import HRService
from src.domain.hr.infrastructure.repositories import HRRepository
from src.domain.hr.infrastructure.models import EmployeeModel  # ensure table registered
from src.domain.hr.presentation.api import router, get_service
from src.shared.events.audit import AuditLog
from src.shared.events.outbox import SessionLocal, engine, Base, OutboxMessage
from src.shared.observability.logging import configure_platform_logger
from src.shared.observability.telemetry import setup_telemetry

import uvicorn

Base.metadata.create_all(bind=engine)

# ── Schema creation ──────────────────────────────────────────────────────────


# ── App ──────────────────────────────────────────────────────────────────────
app = FastAPI(title="HR Service")

configure_platform_logger("hr")
setup_telemetry("hr", app=app)


# ── DB session factory ───────────────────────────────────────────────────────
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_hr_service(db=Depends(get_db)) -> HRService:
    return HRService(HRRepository(db))


app.dependency_overrides[get_service] = get_hr_service

# ── Health / Ready ───────────────────────────────────────────────────────────
@app.get("/api/v1/hr/health")
def health():
    return {"status": "ok", "service": "hr"}


@app.get("/api/v1/hr/ready")
def ready():
    return {"status": "ready"}


app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8015)
