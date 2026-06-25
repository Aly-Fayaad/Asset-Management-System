from fastapi import APIRouter
from app.api.v1 import auth, assets, relationships

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(assets.router, prefix="/assets", tags=["Assets"])
api_router.include_router(relationships.router, prefix="/relationships", tags=["Relationships"])
