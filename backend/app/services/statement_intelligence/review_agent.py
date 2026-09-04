"""Agentic credit-review workflow built on persisted statement evidence."""

from __future__ import annotations

import json
from typing import Any

from app.services.llm.client import generate_text

AGENT_VERSION = "review-agent-v1"

SYSTEM_PROMPT = """
You are BankLens Review Agent, a credit-risk analyst assistant.
Use only the supplied JSON evidence. Do not approve, reject, or recommend a
final credit decision. Write a concise grounded credit memo with these sections:
1. Review posture
2. Evidence-backed concerns
3. Positive or neutral evidence
4. Follow-up questions
Every concern must reference supplied flag codes or transaction IDs.
End with: Human underwriting review required.
""".strip()

GUARDRAILS = [
    "Uses only computed statement metrics, risk flags, and persisted narration signals.",
    "Does not alter risk score, risk band, transaction labels, or source data.",
    "Does not approve, reject, or recommend a final credit decision.",
    "Routes uncertainty and missing evidence to a human analyst.",
]


def _pct(value: float | int | None) -> str:
    return f"{float(value or 0):.0%}"


def _money(value: float | int | None) -> str:
    return f"INR {float(value or 0):,.0f}"


def _low_confidence_signals(signals: list[Any]) -> list[Any]:
    return [signal for signal in signals if float(signal.confidence or 0) < 0.6]


def build_review_plan(analysis: Any, signals: list[Any]) -> list[dict[str, Any]]:
    """Create ordered review steps from coverage, metrics, and risk evidence."""
    metrics = analysis.metrics
    low_confidence_count = len(_low_confidence_signals(signals))
    plan = [
        {
            "step": "Statement coverage",
            "status": "attention" if metrics.get("statement_months", 0) < 3 else "complete",
            "rationale": f"Review uses {metrics.get('statement_months', 0)} dated month(s) and {metrics.get('transaction_count', 0)} transactions.",
        },
        {
            "step": "Income quality",
            "status": "attention" if metrics.get("income_stability_score", 0) < 55 else "complete",
            "rationale": f"Average identified income is {_money(metrics.get('average_monthly_income'))} with stability score {metrics.get('income_stability_score', 0):.0f}/100.",
        },
        {
            "step": "Obligation load",
            "status": "attention" if metrics.get("fixed_obligation_to_income_ratio", 0) > 0.35 else "complete",
            "rationale": f"FOIR is {_pct(metrics.get('fixed_obligation_to_income_ratio'))}.",
        },
        {
            "step": "Repayment behavior",
            "status": "attention" if metrics.get("returned_payment_count", 0) else "complete",
            "rationale": f"Returned payment count is {metrics.get('returned_payment_count', 0)}.",
        },
        {
            "step": "Narration confidence",
            "status": "attention" if low_confidence_count else "complete",
            "rationale": f"{low_confidence_count} low-confidence narration(s) need analyst review.",
        },
    ]
    if analysis.risk_flags:
        plan.append({
            "step": "Risk evidence memo",
            "status": "complete",
            "rationale": f"Memo must cite {len(analysis.risk_flags)} active signal flag(s).",
        })
    return plan


def build_findings(analysis: Any, signals: list[Any]) -> list[dict[str, Any]]:
    """Convert metrics and flags into agent findings with evidence links."""
    metrics = analysis.metrics
    findings: list[dict[str, Any]] = []

    for flag in analysis.risk_flags:
        findings.append({
            "type": "risk_flag",
            "severity": flag["severity"],
            "title": flag["title"],
            "evidence": flag.get("evidence", []),
            "citation": flag["code"],
            "agent_note": flag["description"],
        })

    findings.append({
        "type": "metric_check",
        "severity": "medium" if metrics.get("fixed_obligation_to_income_ratio", 0) > 0.35 else "low",
        "title": "Obligation affordability check",
        "evidence": [],
        "citation": "METRIC:FOIR",
        "agent_note": f"Identified fixed obligations consume {_pct(metrics.get('fixed_obligation_to_income_ratio'))} of average identified monthly income.",
    })

    low_confidence = _low_confidence_signals(signals)
    if low_confidence:
        findings.append({
            "type": "analyst_review",
            "severity": "medium",
            "title": "Low-confidence narration review",
            "evidence": [
                {
                    "transaction_id": signal.transaction_id,
                    "category": signal.category,
                    "subcategory": signal.subcategory,
                    "confidence": signal.confidence,
                    "explanation": signal.explanation,
                }
                for signal in low_confidence[:8]
            ],
            "citation": "REVIEW:LOW_CONFIDENCE",
            "agent_note": "Narrations below 60% confidence should be checked before relying on the memo.",
        })

    return findings


def build_follow_up_questions(analysis: Any, signals: list[Any]) -> list[str]:
    """Generate analyst questions from missing or uncertain evidence."""
    metrics = analysis.metrics
    questions: list[str] = []

    if metrics.get("statement_months", 0) < 3:
        questions.append("Can the applicant provide at least three months of complete bank statements?")
    if metrics.get("unexplained_large_credit_count", 0):
        questions.append("Can the applicant explain the large credits that were not classified as income?")
    if metrics.get("returned_payment_count", 0):
        questions.append("Were the returned payments one-off operational issues or recurring repayment stress?")
    if metrics.get("cash_dependency_ratio", 0) > 0.4:
        questions.append("What is the documented source of recurring cash deposits?")
    if _low_confidence_signals(signals):
        questions.append("Which low-confidence narrations should be corrected before final review?")
    if not questions:
        questions.append("Does the analyst have any external liabilities or bureau findings to compare against this statement view?")
    return questions


def build_deterministic_memo(
    analysis: Any,
    plan: list[dict[str, Any]],
    findings: list[dict[str, Any]],
    questions: list[str],
) -> str:
    """Create a grounded memo without relying on an LLM provider."""
    metrics = analysis.metrics
    active_flags = ", ".join(flag["code"] for flag in analysis.risk_flags) or "no material SIG flags"
    attention_steps = [step["step"] for step in plan if step["status"] == "attention"]
    main_findings = findings[:4]

    concerns = "\n".join(
        f"- {item['title']} ({item['citation']}): {item['agent_note']}"
        for item in main_findings
    )
    follow_ups = "\n".join(f"- {question}" for question in questions)

    return (
        "1. Review posture\n"
        f"The agent reviewed {metrics.get('transaction_count', 0)} transactions across "
        f"{metrics.get('statement_months', 0)} dated month(s). The deterministic engine remains "
        f"the source of truth with {analysis.risk_band.upper()} risk ({analysis.risk_score:.0f}/100). "
        f"Active evidence codes: {active_flags}.\n\n"
        "2. Evidence-backed concerns\n"
        f"{concerns or '- No material concerns were identified from the current statement evidence.'}\n\n"
        "3. Positive or neutral evidence\n"
        f"- Average identified monthly income is {_money(metrics.get('average_monthly_income'))}.\n"
        f"- Average monthly surplus is {_money(metrics.get('average_monthly_surplus'))}.\n"
        f"- Classification coverage is {_pct(metrics.get('classification_coverage'))}.\n"
        f"- Attention steps: {', '.join(attention_steps) if attention_steps else 'none'}.\n\n"
        "4. Follow-up questions\n"
        f"{follow_ups}\n\n"
        "Human underwriting review required."
    )


async def run_review_agent(analysis: Any, signals: list[Any]) -> dict[str, Any]:
    """Run the complete agentic review loop over frozen statement evidence."""
    plan = build_review_plan(analysis, signals)
    findings = build_findings(analysis, signals)
    questions = build_follow_up_questions(analysis, signals)
    deterministic_memo = build_deterministic_memo(analysis, plan, findings, questions)

    payload = {
        "risk_score": analysis.risk_score,
        "risk_band": analysis.risk_band,
        "metrics": analysis.metrics,
        "risk_flags": analysis.risk_flags,
        "review_plan": plan,
        "findings": findings,
        "follow_up_questions": questions,
        "guardrails": GUARDRAILS,
    }
    generated = await generate_text(
        SYSTEM_PROMPT,
        "Draft a grounded agent review memo from this evidence:\n"
        + json.dumps(payload, ensure_ascii=True),
    )

    required_ending = "Human underwriting review required."
    if generated.startswith("[MOCK RESPONSE") or required_ending not in generated:
        return {
            "agent_version": AGENT_VERSION,
            "review_plan": plan,
            "findings": findings,
            "memo": deterministic_memo,
            "follow_up_questions": questions,
            "guardrails": GUARDRAILS,
            "provider": "deterministic",
        }

    return {
        "agent_version": AGENT_VERSION,
        "review_plan": plan,
        "findings": findings,
        "memo": generated,
        "follow_up_questions": questions,
        "guardrails": GUARDRAILS,
        "provider": "gemini",
    }
