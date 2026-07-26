from fastapi import FastAPI
from src.domain.transport.presentation.routes import router

app = FastAPI(title="Transport Service")
app.include_router(router)

@app.get("/health")
def health():
    return {"status": "ok", "service": "transport"}
