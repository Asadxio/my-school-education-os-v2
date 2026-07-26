from fastapi import FastAPI, Depends

from src.domain.crm.application.services import CRMService
from src.domain.crm.infrastructure.repositories import CRMRepository
from src.domain.crm.infrastructure.models import LeadModel, EnquiryModel, FollowUpModel  # register tables
from src.domain.crm.presentation.api import router, get_service
from src.shared.events.outbox import SessionLocal, engine, Base
from src.shared.observability.logging import configure_platform_logger
from src.shared.observability.telemetry import setup_telemetry

import uvicorn

# ── Schema creation ───────────────────────────────────────────────────────────


# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(title="CRM Service", version="1.0.0")

configure_platform_logger("crm")
setup_telemetry("crm", app=app)


# ── DI ────────────────────────────────────────────────────────────────────────
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_crm_service(db=Depends(get_db)) -> CRMService:
    return CRMService(CRMRepository(db))


app.dependency_overrides[get_service] = get_crm_service

# ── Health / Ready ────────────────────────────────────────────────────────────
@app.get("/api/v1/crm/health")
def health():
    return {"status": "ok", "service": "crm"}


@app.get("/api/v1/crm/ready")
def ready():
    return {"status": "ready"}


# ── Router ────────────────────────────────────────────────────────────────────
app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8007)
