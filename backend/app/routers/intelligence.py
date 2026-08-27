"""API endpoints for explainable bank-statement intelligence."""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.statement_analysis import StatementAnalysis, NarrationSignal
from app.models.case import Case
from app.models.transaction import Transaction
from app.services.statement_intelligence.engine import analyze_transactions
from app.services.statement_intelligence.summary import generate_statement_summary

router = APIRouter(prefix="/intelligence", tags=["Statement Intelligence"])


class NarrationSignalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    transaction_id: str
    category: str
    subcategory: str
    intent: str
    counterparty: str | None
    confidence: float
    explanation: str
    matched_terms: list[str]
    classifier_version: str


class StatementAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    risk_score: float
    risk_band: str
    metrics: dict[str, Any]
    category_breakdown: dict[str, Any]
    monthly_cash_flow: list[dict[str, Any]]
    risk_flags: list[dict[str, Any]]
    summary: str
    engine_version: str
    created_at: datetime


class AnalysisSummaryOut(BaseModel):
    analysis_id: str
    provider: str
    summary: str


async def _require_case(case_id: str, db: AsyncSession) -> Case:
    result = await db.execute(select(Case).where(Case.id == case_id))
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    return case


@router.post("/cases/{case_id}/analyze", response_model=StatementAnalysisOut)
async def analyze_case(case_id: str, db: AsyncSession = Depends(get_db)) -> StatementAnalysis:
    """Classify narrations and persist a versioned customer-risk snapshot."""
    case = await _require_case(case_id, db)
    result = await db.execute(
        select(Transaction)
        .where(Transaction.case_id == case_id)
        .order_by(Transaction.transaction_date, Transaction.created_at)
    )
    transactions = list(result.scalars().all())
    if not transactions:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No normalized bank transactions found. Upload and normalize a bank statement first.",
        )

    output = analyze_transactions(transactions)
    await db.execute(delete(NarrationSignal).where(NarrationSignal.case_id == case_id))
    for signal in output["signals"]:
        db.add(
            NarrationSignal(
                case_id=case_id,
                transaction_id=signal["transaction_id"],
                category=signal["category"],
                subcategory=signal["subcategory"],
                intent=signal["intent"],
                counterparty=signal["counterparty"],
                confidence=signal["confidence"],
                explanation=signal["explanation"],
                matched_terms=signal["matched_terms"],
                classifier_version=signal["classifier_version"],
            )
        )

    analysis = StatementAnalysis(
        case_id=case_id,
        risk_score=output["risk_score"],
        risk_band=output["risk_band"],
        metrics=output["metrics"],
        category_breakdown=output["category_breakdown"],
        monthly_cash_flow=output["monthly_cash_flow"],
        risk_flags=output["risk_flags"],
        summary=output["summary"],
        engine_version=output["engine_version"],
    )
    db.add(analysis)
    case.classification = output["risk_band"]
    case.confidence_score = output["metrics"]["classification_coverage"] * 100
    case.status = "analyzed"

    await db.flush()
    await db.commit()
    await db.refresh(analysis)
    return analysis


@router.get("/cases/{case_id}/analysis", response_model=StatementAnalysisOut)
async def get_latest_analysis(case_id: str, db: AsyncSession = Depends(get_db)) -> StatementAnalysis:
    """Return the latest persisted statement-analysis snapshot."""
    await _require_case(case_id, db)
    result = await db.execute(
        select(StatementAnalysis)
        .where(StatementAnalysis.case_id == case_id)
        .order_by(StatementAnalysis.created_at.desc())
        .limit(1)
    )
    analysis = result.scalar_one_or_none()
    if not analysis:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No statement analysis found")
    return analysis


@router.get("/cases/{case_id}/signals", response_model=list[NarrationSignalOut])
async def list_signals(case_id: str, db: AsyncSession = Depends(get_db)) -> list[NarrationSignal]:
    """Return transaction-level labels with confidence and matched evidence."""
    await _require_case(case_id, db)
    result = await db.execute(
        select(NarrationSignal)
        .where(NarrationSignal.case_id == case_id)
        .order_by(NarrationSignal.created_at, NarrationSignal.transaction_id)
    )
    return list(result.scalars().all())


@router.post("/cases/{case_id}/summary", response_model=AnalysisSummaryOut)
async def generate_summary(case_id: str, db: AsyncSession = Depends(get_db)) -> AnalysisSummaryOut:
    """Generate a strictly grounded narrative from the latest snapshot."""
    analysis = await get_latest_analysis(case_id, db)
    payload = {
        "risk_score": analysis.risk_score,
        "risk_band": analysis.risk_band,
        "metrics": analysis.metrics,
        "risk_flags": analysis.risk_flags,
        "monthly_cash_flow": analysis.monthly_cash_flow,
    }
    summary, provider = await generate_statement_summary(payload, analysis.summary)
    analysis.summary = summary
    await db.flush()
    return AnalysisSummaryOut(analysis_id=analysis.id, provider=provider, summary=summary)
