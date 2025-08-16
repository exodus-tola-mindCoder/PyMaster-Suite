"""Main API router."""
from fastapi import APIRouter
from app.api.endpoints import users, auth, files, ml_models, analytics

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(files.router, prefix="/files", tags=["files"])
api_router.include_router(ml_models.router, prefix="/ml", tags=["machine-learning"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
