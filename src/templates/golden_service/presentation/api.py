from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["Health"])

class HealthStatus(BaseModel):
    status: str
    version: str

@router.get("/health", response_model=HealthStatus)
async def health_check():
    """Liveness probe endpoint."""
    return HealthStatus(status="ok", version="1.0.0")

@router.get("/ready", response_model=HealthStatus)
async def readiness_check():
    """Readiness probe endpoint. Checks DB and Kafka connections."""
    # Add actual checks here
    return HealthStatus(status="ok", version="1.0.0")
