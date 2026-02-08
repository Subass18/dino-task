from fastapi import FastAPI

from app.core.database import init_db
from app.api.v1 import api_router

app = FastAPI(title="Internal Wallet Service", version="1.0.0")
app.include_router(api_router)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/")
def root() -> dict:
    return {
        "service": "Internal Wallet Service",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
        "api_base": "/api/v1",
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
