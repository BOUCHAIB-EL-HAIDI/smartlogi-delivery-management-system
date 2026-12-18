from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging

setup_logging(debug=settings.DEBUG)

app = FastAPI(
    title=settings.APP_NAME,
    description="SmartLogi Smart Delivery Management System (SDMS) REST API",
    version="1.0.0",
)

register_exception_handlers(app)
app.include_router(api_router)


@app.get("/", tags=["Health"])
def home() -> dict[str, str]:
    return {"message": "Welcome to SmartLogi API"}


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
