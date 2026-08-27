"""Explainable narration classification and customer cash-flow risk analysis."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date
from statistics import mean, pstdev
from typing import Any, Iterable

from app.services.statement_intelligence.taxonomy import (
    CLASSIFIER_VERSION,
    GENERIC_TRANSFER_PATTERNS,
    SIGNAL_RULES,
)


def _value(value: Any) -> str:
    return value.value if hasattr(value, "value") else str(value)


def _normalise_text(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", " ", (text or "").lower())
    return f" {re.sub(r'\s+', ' ', cleaned).strip()} "


def _extract_counterparty(text: str) -> str | None:
    """Extract a readable counterparty without claiming entity-resolution certainty."""
    tokens = re.sub(r"[^A-Za-z0-9 ]+", " ", text or "").split()
    noise = {
        "UPI", "NEFT", "IMPS", "RTGS", "ACH", "NACH", "ECS", "DEBIT", "CREDIT",
        "DR", "CR", "TXN", "TRANSFER", "PAYMENT", "REF", "BANK", "TO", "FROM",
    }
    candidates = [token for token in tokens if token.upper() not in noise and not token.isdigit()]
    if not candidates:
        return None
    return " ".join(candidates[:4]).title()


def classify_narration(narration: str, direction: str) -> dict[str, Any]:
    """Classify one narration and return the evidence behind the label."""
    text = _normalise_text(narration)
    direction = direction.lower()

    for rule in SIGNAL_RULES:
        if rule.direction not in {"any", direction}:
            continue
        matches = [pattern.strip() for pattern in rule.patterns if pattern in text]
        if matches:
            return {
                "category": rule.category,
                "subcategory": rule.subcategory,
                "intent": rule.intent,
                "counterparty": _extract_counterparty(narration),
                "confidence": rule.confidence,
                "explanation": f"Matched {', '.join(matches[:3])} in the transaction narration.",
                "matched_terms": matches,
                "classifier_version": CLASSIFIER_VERSION,
            }

    generic_matches = [pattern for pattern in GENERIC_TRANSFER_PATTERNS if pattern in text]
    if generic_matches:
        return {
            "category": "transfer",
            "subcategory": "incoming_transfer" if direction == "credit" else "outgoing_transfer",
            "intent": "Electronic transfer requiring counterparty context",
            "counterparty": _extract_counterparty(narration),
            "confidence": 0.62,
            "explanation": "Detected a transfer rail, but the narration has no stronger semantic marker.",
            "matched_terms": generic_matches,
            "classifier_version": CLASSIFIER_VERSION,
        }

    return {
        "category": "unclassified_credit" if direction == "credit" else "unclassified_debit",
        "subcategory": "unknown",
        "intent": "Insufficient narration context",
        "counterparty": _extract_counterparty(narration),
        "confidence": 0.25,
        "explanation": "No taxonomy rule matched; retained for analyst review.",
        "matched_terms": [],
        "classifier_version": CLASSIFIER_VERSION,
    }


def _month_key(value: date | None) -> str:
    return value.strftime("%Y-%m") if value else "Unknown"


def _round(value: float) -> float:
    return round(float(value), 2)


def _risk_band(score: float) -> str:
    if score >= 70:
        return "critical"
    if score >= 50:
        return "high"
    if score >= 30:
        return "moderate"
    return "low"


def analyze_transactions(transactions: Iterable[Any]) -> dict[str, Any]:
    """Build a complete financial-behavior profile from transaction-like objects."""
    rows = []
    monthly = defaultdict(lambda: {"credits": 0.0, "debits": 0.0, "income": 0.0, "obligations": 0.0, "cash_in": 0.0})
    category_amounts: Counter[str] = Counter()

    for tx in transactions:
        direction = _value(tx.transaction_type).lower()
        signal = classify_narration(tx.description, direction)
        amount = float(tx.amount or 0.0)
        month = _month_key(tx.transaction_date)
        record = {
            "transaction_id": tx.id,
            "date": str(tx.transaction_date) if tx.transaction_date else None,
            "narration": tx.description,
            "direction": direction,
            "amount": _round(amount),
            "balance_after": _round(tx.balance_after) if tx.balance_after is not None else None,
            **signal,
        }
        rows.append(record)
        category_amounts[signal["subcategory"]] += amount
        monthly[month]["credits" if direction == "credit" else "debits"] += amount
        if signal["category"] == "income":
            monthly[month]["income"] += amount
        if signal["category"] == "obligation":
            monthly[month]["obligations"] += amount
        if signal["subcategory"] == "cash_deposit":
            monthly[month]["cash_in"] += amount

    known_months = sorted(month for month in monthly if month != "Unknown")
    analysis_months = known_months or (["Unknown"] if rows else [])
    monthly_income = [monthly[month]["income"] for month in analysis_months]
    monthly_obligations = [monthly[month]["obligations"] for month in analysis_months]
    monthly_surplus = [monthly[m]["credits"] - monthly[m]["debits"] for m in analysis_months]

    avg_income = mean(monthly_income) if monthly_income else 0.0
    avg_obligations = mean(monthly_obligations) if monthly_obligations else 0.0
    income_cv = (pstdev(monthly_income) / avg_income) if len(monthly_income) > 1 and avg_income > 0 else (0.0 if avg_income > 0 else 1.0)
    income_stability = max(0.0, min(100.0, 100.0 - income_cv * 100.0))
    foir = avg_obligations / avg_income if avg_income > 0 else (1.0 if avg_obligations > 0 else 0.0)

    total_credits = sum(row["amount"] for row in rows if row["direction"] == "credit")
    total_debits = sum(row["amount"] for row in rows if row["direction"] == "debit")
    cash_in = sum(row["amount"] for row in rows if row["subcategory"] == "cash_deposit")
    cash_dependency = cash_in / total_credits if total_credits else 0.0
    bounce_rows = [row for row in rows if row["subcategory"] == "returned_payment"]
    gambling_rows = [row for row in rows if row["subcategory"] == "gaming_or_betting"]
    unexplained_credits = [
        row for row in rows
        if row["direction"] == "credit"
        and row["category"] == "unclassified_credit"
        and row["amount"] >= max(100_000.0, avg_income * 0.5)
    ]

    flags: list[dict[str, Any]] = []

    def add_flag(code: str, title: str, severity: str, description: str, evidence: list[dict[str, Any]], points: float) -> None:
        flags.append({
            "code": code,
            "title": title,
            "severity": severity,
            "description": description,
            "score_impact": points,
            "evidence": [
                {"transaction_id": row["transaction_id"], "date": row["date"], "narration": row["narration"], "amount": row["amount"]}
                for row in evidence[:8]
            ],
        })

    if len(known_months) < 3:
        add_flag("SIG001", "Limited statement history", "medium", "Fewer than three dated months are available, so stability estimates have limited confidence.", [], 8)
    if bounce_rows:
        add_flag("SIG002", "Repayment failures detected", "high", f"Detected {len(bounce_rows)} returned or failed payment narration(s).", bounce_rows, min(30, 12 * len(bounce_rows)))
    if foir > 0.5:
        add_flag("SIG003", "High fixed-obligation ratio", "high", f"Average identified obligations consume {foir:.0%} of identified monthly income.", [row for row in rows if row["category"] == "obligation"], 24)
    elif foir > 0.35:
        add_flag("SIG003", "Elevated fixed-obligation ratio", "medium", f"Average identified obligations consume {foir:.0%} of identified monthly income.", [row for row in rows if row["category"] == "obligation"], 14)
    if income_stability < 55 and avg_income > 0:
        add_flag("SIG004", "Volatile identified income", "medium", f"Month-to-month identified income stability is {income_stability:.0f}/100.", [row for row in rows if row["category"] == "income"], 14)
    if cash_dependency > 0.4:
        add_flag("SIG005", "High cash dependency", "medium", f"Cash deposits represent {cash_dependency:.0%} of all account credits.", [row for row in rows if row["subcategory"] == "cash_deposit"], 12)
    if monthly_surplus and mean(monthly_surplus) < 0:
        add_flag("SIG006", "Negative average cash flow", "high", "Average monthly debits exceed account credits for the available period.", [], 18)
    if gambling_rows:
        add_flag("SIG007", "High-risk gaming or betting spend", "high", f"Detected {len(gambling_rows)} gaming or betting transaction(s).", gambling_rows, min(20, 7 * len(gambling_rows)))
    if unexplained_credits:
        add_flag("SIG008", "Large unexplained credits", "medium", f"Detected {len(unexplained_credits)} large credit(s) with insufficient narration context.", unexplained_credits, min(16, 6 * len(unexplained_credits)))

    risk_score = min(100.0, sum(flag["score_impact"] for flag in flags))
    repayment_discipline = max(0.0, 100.0 - len(bounce_rows) * 20.0)
    low_confidence_count = sum(1 for row in rows if row["confidence"] < 0.6)
    coverage = (len(rows) - low_confidence_count) / len(rows) if rows else 0.0

    metrics = {
        "statement_months": len(known_months),
        "transaction_count": len(rows),
        "total_credits": _round(total_credits),
        "total_debits": _round(total_debits),
        "average_monthly_income": _round(avg_income),
        "average_monthly_obligations": _round(avg_obligations),
        "average_monthly_surplus": _round(mean(monthly_surplus) if monthly_surplus else 0.0),
        "fixed_obligation_to_income_ratio": _round(foir),
        "income_stability_score": _round(income_stability),
        "repayment_discipline_score": _round(repayment_discipline),
        "cash_dependency_ratio": _round(cash_dependency),
        "classification_coverage": _round(coverage),
        "returned_payment_count": len(bounce_rows),
        "unexplained_large_credit_count": len(unexplained_credits),
    }

    monthly_cash_flow = [
        {
            "month": month,
            "credits": _round(monthly[month]["credits"]),
            "debits": _round(monthly[month]["debits"]),
            "identified_income": _round(monthly[month]["income"]),
            "obligations": _round(monthly[month]["obligations"]),
            "net_flow": _round(monthly[month]["credits"] - monthly[month]["debits"]),
        }
        for month in analysis_months
    ]
    category_breakdown = {key: _round(value) for key, value in category_amounts.most_common()}

    band = _risk_band(risk_score)
    summary = (
        f"The statement contains {len(rows)} transactions across {len(known_months)} dated month(s). "
        f"Identified monthly income averages INR {avg_income:,.0f}, with an income stability score of {income_stability:.0f}/100. "
        f"Identified fixed obligations consume {foir:.0%} of monthly income, and repayment discipline is {repayment_discipline:.0f}/100. "
        f"The explainable risk engine assigns a {band.upper()} risk band ({risk_score:.0f}/100) based on {len(flags)} visible signal(s)."
    )

    return {
        "risk_score": _round(risk_score),
        "risk_band": band,
        "metrics": metrics,
        "category_breakdown": category_breakdown,
        "monthly_cash_flow": monthly_cash_flow,
        "risk_flags": flags,
        "signals": rows,
        "summary": summary,
        "engine_version": "statement-v1",
    }
