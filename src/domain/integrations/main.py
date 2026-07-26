from fastapi import FastAPI
from src.domain.integrations.presentation.api import router
from src.shared.observability.logging import configure_platform_logger
from src.shared.observability.telemetry import setup_telemetry
import uvicorn

app = FastAPI(title="Integrations Service", version="1.0.0")

configure_platform_logger("integrations")
setup_telemetry("integrations", app=app)

@app.get("/api/v1/integrations/health")
def health():
    return {"status": "ok", "service": "integrations"}


@app.get("/api/v1/integrations/ready")
def ready():
    return {"status": "ready"}

app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8011)
