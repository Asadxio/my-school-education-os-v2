from fastapi import FastAPI

from src.domain.library.presentation.api import router
from src.domain.library.infrastructure.models import BookDB, BookCopyDB, BookIssueDB  # ensure tables registered
from src.shared.observability.logging import configure_platform_logger
from src.shared.observability.telemetry import setup_telemetry

import uvicorn

from src.shared.events.audit import AuditLog
from src.shared.events.outbox import engine, Base, OutboxMessage
Base.metadata.create_all(bind=engine)

# ── App ─────────────────────────────────────────────────────────────────────
app = FastAPI(title="Library Service")

configure_platform_logger("library")
setup_telemetry("library", app=app)


# ── Health / Ready ───────────────────────────────────────────────────────────
@app.get("/api/v1/library/health")
def health():
    return {"status": "ok", "service": "library"}


@app.get("/api/v1/library/ready")
def ready():
    return {"status": "ready"}


# ── Mount router ─────────────────────────────────────────────────────────────
app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8014)
