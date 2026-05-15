"""
Master API router — aggregates all v1 routes.
"""
from fastapi import APIRouter

from app.api.v1.routes.auth import router as auth_router
from app.api.v1.routes.projects import router as projects_router
from app.api.v1.routes.clips import router as clips_router
from app.api.v1.routes.upload import router as upload_router
from app.api.v1.routes.timeline import router as timeline_router
from app.api.v1.routes.export import router as export_router
from app.api.v1.routes.ai import router as ai_router

api_router = APIRouter()

api_router.include_router(auth_router,     prefix="/auth",     tags=["auth"])
api_router.include_router(projects_router, prefix="/projects", tags=["projects"])
api_router.include_router(clips_router,    prefix="/clips",    tags=["clips"])
api_router.include_router(upload_router,   prefix="/upload",   tags=["upload"])
api_router.include_router(timeline_router, prefix="/timeline", tags=["timeline"])
api_router.include_router(export_router,   prefix="/export",   tags=["export"])
api_router.include_router(ai_router,       prefix="/ai",       tags=["ai"])
