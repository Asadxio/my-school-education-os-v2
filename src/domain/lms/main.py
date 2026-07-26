from fastapi import FastAPI
from src.domain.lms.presentation.routes import router

app = FastAPI(title="LMS Service")
app.include_router(router)

@app.get("/health")
def health():
    return {"status": "ok", "service": "lms"}
