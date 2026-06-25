from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.database import SessionLocal
from app.services.auth import AuthService
from app.api.router import api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager handling database seeds during startup."""
    async with SessionLocal() as db:
        auth_service = AuthService(db)
        await auth_service.seed_admin(
            settings.ADMIN_USERNAME, settings.ADMIN_PASSWORD
        )
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan
)

# CORS middleware to allow cross-origin requests (e.g. from UI dashboards)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register custom exception filters for structured error format
register_exception_handlers(app)

# Include central routing tree
app.include_router(api_router, prefix=settings.API_V1_STR)

@app.get("/", tags=["Health"])
def health_check() -> dict:
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "project": settings.PROJECT_NAME
    }
