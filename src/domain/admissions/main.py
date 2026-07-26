from fastapi import FastAPI
from src.domain.admissions.presentation.api import router
import uvicorn

# Migrations are managed by Alembic


app = FastAPI(title="Admissions Service")
from src.shared.observability.logging import configure_platform_logger
from src.shared.observability.telemetry import setup_telemetry
configure_platform_logger("admissions")
setup_telemetry("admissions", app=app)


# Mount Prometheus metrics endpoint

@app.get("/api/v1/admissions/health")
def health():
    return {"status": "ok", "service": "admissions"}

@app.get("/api/v1/admissions/ready")
def ready():
    return {"status": "ready"}

app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8011)
