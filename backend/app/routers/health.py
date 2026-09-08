"""Health check endpoint.

Returns system health status including database connectivity.
Used by Docker health checks and monitoring systems.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.services.storage import get_statement_storage

router = APIRouter(tags=["Health"])
STARTED_AT = datetime.now(timezone.utc)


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
        "storage": (await get_statement_storage().health())["status"],
        "version": settings.app_version,
        "service": settings.app_name,
    }


@router.get("/live")
async def liveness_check() -> dict:
    """Return process liveness without checking downstream dependencies."""
    return {
        "status": "alive",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "started_at": STARTED_AT.isoformat(),
    }


@router.get("/ready")
async def readiness_check(response: Response, db: AsyncSession = Depends(get_db)) -> dict:
    """Return readiness for serving traffic by checking required dependencies."""
    checks: dict[str, dict[str, str]] = {}

    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = {"status": "healthy"}
    except Exception as exc:  # noqa: BLE001
        checks["database"] = {"status": "unhealthy", "detail": str(exc)}

    checks["storage"] = await get_statement_storage().health()
    is_ready = all(check["status"] == "healthy" for check in checks.values())
    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {
        "status": "ready" if is_ready else "not_ready",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "checks": checks,
    }
