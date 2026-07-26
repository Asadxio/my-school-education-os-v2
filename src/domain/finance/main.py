from fastapi import FastAPI
from src.domain.finance.presentation.api import router
from src.shared.events.outbox import SessionLocal
import uvicorn

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

app = FastAPI(title="Finance Service")
from src.shared.observability.logging import configure_platform_logger
from src.shared.observability.telemetry import setup_telemetry
configure_platform_logger("finance")
setup_telemetry("finance", app=app)

@app.get("/api/v1/finance/health")
def health():
    return {"status": "ok", "service": "finance"}

@app.get("/api/v1/finance/ready")
def ready():
    return {"status": "ready"}

app.include_router(router)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8012)

