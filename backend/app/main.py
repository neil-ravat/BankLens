"""BankLens FastAPI application entry point."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import Base, engine
from app.middleware.auth import AuthMiddleware
from app.routers import auth, case, financial, health, intelligence, system

# Import models so SQLAlchemy registers them before create_all()
import app.models.transaction  # noqa: F401
import app.models.statement_analysis  # noqa: F401


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle application startup and shutdown events.

    On startup:
        - Creates all database tables (if they don't exist).
        - Creates the uploads local folder if it doesn't exist.
        - Logs a confirmation message.

    On shutdown:
        - Disposes the database engine connection pool.
    """
    # Startup: create tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    # Create uploads dir
    uploads_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "uploads"
    )
    os.makedirs(uploads_path, exist_ok=True)
    
    print(f"{settings.app_name} v{settings.app_version} started")
    print(
        "Database: "
        f"{settings.database_url.split('@')[-1] if '@' in settings.database_url else 'configured'}"
    )

    yield

    # Shutdown: close connections
    await engine.dispose()
    print(f"{settings.app_name} shut down")


app = FastAPI(
    title=settings.app_name,
    description="Explainable Bank Statement Narration Analytics and Agentic Credit-Risk Intelligence",
    version=settings.app_version,
    lifespan=lifespan,
)

# ─── Auth Middleware ───
# Starlette wraps middleware in reverse registration order. Register auth
# first so CORS remains outermost and also decorates auth-generated 401s.
app.add_middleware(AuthMiddleware)

# ─── CORS ───
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ───
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(case.router)
app.include_router(financial.router)
app.include_router(intelligence.router)
app.include_router(system.router)


@app.get("/")
async def root() -> dict:
    """Root endpoint returning basic API information.

    Returns:
        dict: Service name, version, and docs URL.
    """
    return {
        "service": settings.app_name,
        "version": settings.app_version,
        "docs": "/docs",
    }
