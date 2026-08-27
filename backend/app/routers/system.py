"""Operational audit summary endpoints for the investigator dashboard."""

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.case import Case
from app.models.document import Document
from app.models.statement_analysis import StatementAnalysis, NarrationSignal

router = APIRouter(prefix="/system", tags=["System Audit"])


class AuditSummary(BaseModel):
    service: str
    version: str
    database: str
    cases: int
    documents: int
    statement_analyses: int
    narration_signals: int
    last_analysis_at: datetime | None


@router.get("/audit", response_model=AuditSummary)
async def audit_summary(db: AsyncSession = Depends(get_db)) -> AuditSummary:
    """Return a compact, read-only summary of persisted analysis activity."""
    await db.execute(text("SELECT 1"))

    async def count(model) -> int:
        return int((await db.execute(select(func.count()).select_from(model))).scalar_one())

    last_analysis = (
        await db.execute(select(func.max(StatementAnalysis.created_at)))
    ).scalar_one_or_none()

    return AuditSummary(
        service=settings.app_name,
        version=settings.app_version,
        database="connected",
        cases=await count(Case),
        documents=await count(Document),
        statement_analyses=await count(StatementAnalysis),
        narration_signals=await count(NarrationSignal),
        last_analysis_at=last_analysis,
    )
