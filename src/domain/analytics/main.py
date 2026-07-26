from fastapi import FastAPI
from src.domain.analytics.presentation.api import router
from src.shared.events.outbox import engine, Base
from src.domain.analytics.infrastructure.models import ReportModel
from src.shared.observability.logging import configure_platform_logger
from src.shared.observability.telemetry import setup_telemetry
import uvicorn
from prometheus_client import make_asgi_app

configure_platform_logger("analytics")
setup_telemetry("analytics")

# Migrations are managed by Alembic

app = FastAPI(title="Analytics Service")

# Mount Prometheus metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

@app.get("/api/v1/health")
def health():
    return {"status": "ok", "service": "analytics"}

@app.get("/api/v1/ready")
def ready():
    return {"status": "ready"}

app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8014)
