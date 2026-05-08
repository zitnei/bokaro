"""V1 API routers."""

from fastapi import APIRouter

from app.api.v1 import admin, analysis, auth, billing, projects, render, search, upload

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(projects.router, prefix="/projects", tags=["projects"])
api_router.include_router(upload.router, prefix="/projects", tags=["upload"])
api_router.include_router(render.router, prefix="/render", tags=["render"])
api_router.include_router(search.router, prefix="/search", tags=["search"])
api_router.include_router(analysis.router, prefix="/analysis", tags=["analysis"])
api_router.include_router(billing.router, prefix="/billing", tags=["billing"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
