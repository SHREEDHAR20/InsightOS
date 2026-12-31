"""InsightOS FastAPI application."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    ai,
    analytics,
    auth,
    cleaning,
    datasets,
    history,
    profiling,
    reports,
    visualization,
)
from app.core.config import settings
from app.core.errors import InsightOSError
from app.core.logging_conf import configure_logging, get_logger
from app.database.session import init_db
from app.services import storage

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging("DEBUG" if settings.debug else "INFO")
    storage.ensure_storage()
    init_db()
    logger.info(
        "%s started. LLM %s. Storage=%s",
        settings.app_name,
        "enabled" if settings.llm_enabled else "disabled (rule-based fallback)",
        settings.storage_path,
    )
    yield


app = FastAPI(
    title="InsightOS API",
    description="AI-Powered Business Intelligence Copilot",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(InsightOSError)
async def handle_app_error(request: Request, exc: InsightOSError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.get("/", tags=["meta"])
def root() -> dict:
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "docs": "/docs",
        "llm_enabled": settings.llm_enabled,
    }


@app.get("/api/health", tags=["meta"])
def health() -> dict:
    return {"status": "ok"}


prefix = settings.api_prefix
for router in (
    auth.router,
    datasets.router,
    profiling.router,
    cleaning.router,
    analytics.router,
    visualization.router,
    ai.router,
    reports.router,
    history.router,
):
    app.include_router(router, prefix=prefix)
