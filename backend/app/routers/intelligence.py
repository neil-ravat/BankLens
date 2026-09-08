"""API endpoints for explainable bank-statement intelligence."""

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.statement_analysis import AnalystFeedback, AgentReview, StatementAnalysis, NarrationSignal
from app.models.case import Case
from app.models.transaction import Transaction
from app.services.statement_intelligence.engine import analyze_transactions
from app.services.statement_intelligence.review_agent import run_review_agent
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


class AgentReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    analysis_id: str
    agent_version: str
    risk_score: float
    risk_band: str
    review_plan: list[dict[str, Any]]
    findings: list[dict[str, Any]]
    memo: str
    follow_up_questions: list[str]
    guardrails: list[str]
    provider: str
    created_at: datetime


class AnalystFeedbackCreate(BaseModel):
    corrected_subcategory: str
    note: str = ""


class AnalystFeedbackOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    signal_id: str
    analyst_id: str
    original_subcategory: str
    corrected_subcategory: str
    note: str
    created_at: datetime


async def _require_case(case_id: str, db: AsyncSession) -> Case:
    result = await db.execute(select(Case).where(Case.id == case_id))
    case = result.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    return case


def _current_user_id(request: Request) -> str:
    user = getattr(request.state, "user", None)
    if not user or "sub" not in user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication credentials not found")
    return user["sub"]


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


@router.post("/cases/{case_id}/agent-review", response_model=AgentReviewOut)
async def create_agent_review(case_id: str, db: AsyncSession = Depends(get_db)) -> AgentReview:
    """Run an agentic review over the latest frozen statement analysis."""
    analysis = await get_latest_analysis(case_id, db)
    signal_result = await db.execute(
        select(NarrationSignal)
        .where(NarrationSignal.case_id == case_id)
        .order_by(NarrationSignal.created_at, NarrationSignal.transaction_id)
    )
    signals = list(signal_result.scalars().all())
    output = await run_review_agent(analysis, signals)

    review = AgentReview(
        case_id=case_id,
        analysis_id=analysis.id,
        agent_version=output["agent_version"],
        risk_score=analysis.risk_score,
        risk_band=analysis.risk_band,
        review_plan=output["review_plan"],
        findings=output["findings"],
        memo=output["memo"],
        follow_up_questions=output["follow_up_questions"],
        guardrails=output["guardrails"],
        provider=output["provider"],
    )
    db.add(review)
    await db.flush()
    await db.commit()
    await db.refresh(review)
    return review


@router.get("/cases/{case_id}/agent-review", response_model=AgentReviewOut)
async def get_latest_agent_review(case_id: str, db: AsyncSession = Depends(get_db)) -> AgentReview:
    """Return the latest persisted agent review snapshot."""
    await _require_case(case_id, db)
    result = await db.execute(
        select(AgentReview)
        .where(AgentReview.case_id == case_id)
        .order_by(AgentReview.created_at.desc())
        .limit(1)
    )
    review = result.scalar_one_or_none()
    if not review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No agent review found")
    return review


@router.get("/cases/{case_id}/agent-reviews", response_model=list[AgentReviewOut])
async def list_agent_reviews(case_id: str, db: AsyncSession = Depends(get_db)) -> list[AgentReview]:
    """Return the persisted review snapshots in newest-first order."""
    await _require_case(case_id, db)
    result = await db.execute(
        select(AgentReview)
        .where(AgentReview.case_id == case_id)
        .order_by(AgentReview.created_at.desc())
    )
    return list(result.scalars().all())


@router.get("/cases/{case_id}/feedback", response_model=list[AnalystFeedbackOut])
async def list_feedback(case_id: str, db: AsyncSession = Depends(get_db)) -> list[AnalystFeedback]:
    """Return analyst corrections for a case in newest-first order."""
    await _require_case(case_id, db)
    result = await db.execute(
        select(AnalystFeedback)
        .where(AnalystFeedback.case_id == case_id)
        .order_by(AnalystFeedback.created_at.desc())
    )
    return list(result.scalars().all())


@router.post("/cases/{case_id}/signals/{signal_id}/feedback", response_model=AnalystFeedbackOut, status_code=201)
async def create_feedback(
    case_id: str,
    signal_id: str,
    request: AnalystFeedbackCreate,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
) -> AnalystFeedback:
    """Record a correction without changing the classifier output or risk evidence."""
    await _require_case(case_id, db)
    signal = (
        await db.execute(
            select(NarrationSignal).where(
                NarrationSignal.id == signal_id,
                NarrationSignal.case_id == case_id,
            )
        )
    ).scalar_one_or_none()
    if not signal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Narration signal not found")

    feedback = AnalystFeedback(
        case_id=case_id,
        signal_id=signal.id,
        analyst_id=_current_user_id(http_request),
        original_subcategory=signal.subcategory,
        corrected_subcategory=request.corrected_subcategory.strip(),
        note=request.note.strip(),
    )
    if not feedback.corrected_subcategory:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Correction cannot be empty")
    db.add(feedback)
    await db.flush()
    await db.refresh(feedback)
    return feedback
