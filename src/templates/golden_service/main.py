from fastapi import FastAPI
from presentation.api import router as health_router

app = FastAPI(
    title="Golden Service Template",
    description="Canonical starting point for CORE_EDUCATION_PLATFORM bounded contexts",
    version="1.0.0"
)

# Include routers
app.include_router(health_router, prefix="/api/v1")

# OTEL and Prometheus instrumentation would be attached here
