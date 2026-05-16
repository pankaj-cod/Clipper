"""
Clipper Backend — FastAPI Application Entry Point
"""
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import ORJSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.websockets.manager import websocket_router

configure_logging()
logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup / shutdown lifecycle."""
    logger.info("clipper.startup", env=settings.APP_ENV, version="1.0.0")
    from app.db.session import sessionmanager
    await sessionmanager.init()

    # Startup validation: verify DB connectivity
    try:
        async with sessionmanager.session() as session:
            await session.execute(
                __import__("sqlalchemy").text("SELECT 1")
            )
        logger.info("clipper.db.connected")
    except Exception as exc:
        logger.error("clipper.db.connection_failed", error=str(exc))

    yield
    # Shutdown: close DB pool
    await sessionmanager.close()
    logger.info("clipper.shutdown")


def create_app() -> FastAPI:
    app = FastAPI(
        title="Clipper API",
        description="AI-powered video editor backend",
        version="1.0.0",
        docs_url="/api/docs" if settings.DEBUG else None,
        redoc_url="/api/redoc" if settings.DEBUG else None,
        openapi_url="/api/openapi.json" if settings.DEBUG else None,
        default_response_class=ORJSONResponse,
        lifespan=lifespan,
    )

    # ── Middleware ──────────────────────────────────────────────
    origins = settings.ALLOWED_ORIGINS
    if isinstance(origins, str):
        origins = [o.strip() for o in origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(GZipMiddleware, minimum_size=1000)

    # ── Routers ─────────────────────────────────────────────────
    app.include_router(api_router, prefix="/api/v1")
    app.include_router(websocket_router, prefix="/ws")

    @app.get("/health", tags=["health"])
    async def health_check():
        return {"status": "ok", "version": "1.0.0"}

    return app


app = create_app()
