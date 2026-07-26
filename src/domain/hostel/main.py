from fastapi import FastAPI
from src.domain.hostel.presentation.routes import router

app = FastAPI(title="Hostel Service")
app.include_router(router)

@app.get("/health")
def health():
    return {"status": "ok", "service": "hostel"}
