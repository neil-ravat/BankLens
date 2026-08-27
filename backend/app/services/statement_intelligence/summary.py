"""Grounded GenAI overlay for statement-analysis snapshots."""

import json
from typing import Any

from app.services.llm.client import generate_text, get_gemini_client


STATEMENT_SUMMARY_SYSTEM_PROMPT = """
You are a bank-statement risk analyst supporting credit underwriting.
Write a concise assessment using only the supplied JSON. Do not infer identity,
creditworthiness, fraud, or intent beyond the explicit metrics and flags.

Use exactly these sections:
1. Executive assessment
2. Income and cash-flow profile
3. Obligations and repayment behavior
4. Risk signals requiring human review

Every risk statement must reference a supplied flag code such as SIG002.
Amounts should be written in INR. End with: "Human review required before any credit decision."
""".strip()


def _deterministic_summary(analysis: dict[str, Any]) -> str:
    metrics = analysis["metrics"]
    flags = analysis["risk_flags"]
    flag_text = (
        "; ".join(f"{flag['code']} {flag['title']}" for flag in flags)
        if flags
        else "No material rule-based flags were identified"
    )
    return (
        "1. Executive assessment\n"
        f"The explainable engine assigns a {analysis['risk_band'].upper()} risk band "
        f"({analysis['risk_score']:.0f}/100) from {metrics['statement_months']} months of statement history.\n\n"
        "2. Income and cash-flow profile\n"
        f"Identified monthly income averages INR {metrics['average_monthly_income']:,.0f}; "
        f"income stability is {metrics['income_stability_score']:.0f}/100 and average monthly "
        f"surplus is INR {metrics['average_monthly_surplus']:,.0f}.\n\n"
        "3. Obligations and repayment behavior\n"
        f"Average identified obligations are INR {metrics['average_monthly_obligations']:,.0f}, "
        f"or {metrics['fixed_obligation_to_income_ratio']:.0%} of identified income. "
        f"Repayment discipline is {metrics['repayment_discipline_score']:.0f}/100 with "
        f"{metrics['returned_payment_count']} returned payment(s).\n\n"
        "4. Risk signals requiring human review\n"
        f"{flag_text}.\n\n"
        "Human review required before any credit decision."
    )


async def generate_statement_summary(analysis: dict[str, Any], fallback: str) -> tuple[str, str]:
    """Return a grounded summary and the provider used to produce it."""
    deterministic = _deterministic_summary(analysis)
    if get_gemini_client() is None:
        return deterministic, "deterministic"

    payload = {
        "risk_score": analysis["risk_score"],
        "risk_band": analysis["risk_band"],
        "metrics": analysis["metrics"],
        "risk_flags": analysis["risk_flags"],
        "monthly_cash_flow": analysis["monthly_cash_flow"],
    }
    summary = await generate_text(
        STATEMENT_SUMMARY_SYSTEM_PROMPT,
        "Analyze this statement-intelligence snapshot:\n" + json.dumps(payload, ensure_ascii=True),
    )
    required_ending = "Human review required before any credit decision."
    if len(summary.strip()) < 300 or required_ending not in summary:
        return deterministic, "deterministic_quality_fallback"
    return summary, "gemini"
