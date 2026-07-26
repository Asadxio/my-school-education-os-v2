from fastapi import FastAPI
from src.domain.attendance.presentation.api import router
from src.shared.events.outbox import engine, Base
from src.domain.attendance.infrastructure.models import AttendanceModel
import uvicorn

# Migrations are managed by Alembic


app = FastAPI(title="Attendance Service")

from src.shared.observability.logging import configure_platform_logger
from src.shared.observability.telemetry import setup_telemetry
configure_platform_logger("attendance")
setup_telemetry("attendance", app=app)

@app.get("/api/v1/attendance/health")
def health_check():
    return {"status": "ok", "service": "attendance"}

@app.get("/api/v1/attendance/ready")
def ready():
    return {"status": "ready"}

app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8004)
