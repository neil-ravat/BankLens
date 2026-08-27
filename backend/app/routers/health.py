"""Health check endpoint.

Returns system health status including database connectivity.
Used by Docker health checks and monitoring systems.
"""

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
async def health_check(db: AsyncSession = Depends(get_db)) -> dict:
    """Check system health including database connectivity.

    Returns:
        dict: Health status with fields:
            - status: 'healthy' or 'unhealthy'
            - database: 'connected' or 'disconnected'
            - version: Application version string
            - service: Service name
    """
    db_status = "disconnected"
    try:
        await db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception:
        db_status = "disconnected"

    overall = "healthy" if db_status == "connected" else "unhealthy"

    return {
        "status": overall,
        "database": db_status,
        "version": settings.app_version,
        "service": settings.app_name,
    }
