"""Persistence models for bank-statement intelligence outputs."""

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class NarrationSignal(Base):
    """Explainable semantic label extracted from one bank transaction."""

    __tablename__ = "narration_signals"
    __table_args__ = (
        UniqueConstraint("transaction_id", "classifier_version", name="uq_signal_tx_version"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    case_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    transaction_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    subcategory: Mapped[str] = mapped_column(String(80), nullable=False)
    intent: Mapped[str] = mapped_column(String(120), nullable=False)
    counterparty: Mapped[str | None] = mapped_column(String(255), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    explanation: Mapped[str] = mapped_column(String(500), nullable=False)
    matched_terms: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    classifier_version: Mapped[str] = mapped_column(String(30), nullable=False, default="rules-v1")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class StatementAnalysis(Base):
    """Immutable snapshot of customer cash-flow and risk analysis."""

    __tablename__ = "statement_analyses"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    case_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True
    )
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_band: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    metrics: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    category_breakdown: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    monthly_cash_flow: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    risk_flags: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False)
    summary: Mapped[str] = mapped_column(String(4000), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(30), nullable=False, default="statement-v1")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
