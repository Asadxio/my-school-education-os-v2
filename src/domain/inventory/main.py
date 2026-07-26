from fastapi import FastAPI
from src.domain.inventory.presentation.api import router

app = FastAPI(title="Inventory Service", version="1.0.0")
app.include_router(router)
