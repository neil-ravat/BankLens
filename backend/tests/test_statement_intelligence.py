"""Tests for the explainable statement-intelligence engine and API."""

from datetime import date
from types import SimpleNamespace

from sqlalchemy import select

from app.models.case import Case
from app.models.document import Document
from app.models.statement_analysis import AgentReview
from app.models.transaction import Transaction
from app.services.statement_intelligence.engine import analyze_transactions, classify_narration
from app.services.statement_intelligence.review_agent import run_review_agent


def tx(
    tx_id: str,
    when: date,
    narration: str,
    amount: float,
    direction: str,
    balance: float = 50_000,
):
    return SimpleNamespace(
        id=tx_id,
        transaction_date=when,
        description=narration,
        amount=amount,
        transaction_type=direction,
        balance_after=balance,
    )


def test_narration_taxonomy_separates_income_and_obligations():
    salary = classify_narration("NEFT CR ACME PVT LTD SALARY APR", "credit")
    emi = classify_narration("NACH DEBIT HDFC HOME LOAN EMI", "debit")

    assert salary["category"] == "income"
    assert salary["subcategory"] == "salary"
    assert salary["confidence"] >= 0.9
    assert emi["category"] == "obligation"
    assert emi["subcategory"] == "emi"


def test_analysis_calculates_income_stability_and_foir():
    transactions = []
    for index, month in enumerate((1, 2, 3), start=1):
        transactions.extend(
            [
                tx(f"sal-{index}", date(2026, month, 1), "SALARY CREDIT ACME LTD", 100_000, "credit"),
                tx(f"emi-{index}", date(2026, month, 5), "ACH D HOME LOAN EMI", 30_000, "debit"),
                tx(f"food-{index}", date(2026, month, 10), "UPI SWIGGY", 5_000, "debit"),
            ]
        )

    result = analyze_transactions(transactions)

    assert result["metrics"]["statement_months"] == 3
    assert result["metrics"]["average_monthly_income"] == 100_000
    assert result["metrics"]["fixed_obligation_to_income_ratio"] == 0.3
    assert result["metrics"]["income_stability_score"] == 100
    assert result["risk_band"] == "low"


def test_analysis_links_failed_repayment_to_evidence():
    transactions = [
        tx("salary", date(2026, 1, 1), "SALARY CREDIT", 80_000, "credit"),
        tx("bounce", date(2026, 1, 6), "NACH RETURN INSUFFICIENT FUNDS", 18_000, "debit"),
    ]

    result = analyze_transactions(transactions)
    flag = next(item for item in result["risk_flags"] if item["code"] == "SIG002")

    assert flag["severity"] == "high"
    assert flag["evidence"][0]["transaction_id"] == "bounce"
    assert result["metrics"]["repayment_discipline_score"] == 80


async def test_statement_analysis_api_persists_signals(db, authed_client):
    case = Case(id="statement-case", name="Statement Demo", status="open", created_by="test-user")
    document = Document(
        id="statement-doc",
        case_id=case.id,
        filename="statement.csv",
        file_path="/tmp/statement.csv",
        file_type="bank_statement",
        status="parsed",
    )
    transactions = [
        Transaction(
            id="statement-salary",
            case_id=case.id,
            document_id=document.id,
            transaction_date=date(2026, 1, 1),
            description="SALARY CREDIT ACME LTD",
            amount=90_000,
            transaction_type="credit",
        ),
        Transaction(
            id="statement-emi",
            case_id=case.id,
            document_id=document.id,
            transaction_date=date(2026, 1, 5),
            description="ACH D PERSONAL LOAN EMI",
            amount=25_000,
            transaction_type="debit",
        ),
    ]
    db.add_all([case, document, *transactions])
    await db.flush()

    response = await authed_client.post(f"/intelligence/cases/{case.id}/analyze")
    assert response.status_code == 200
    payload = response.json()
    assert payload["metrics"]["transaction_count"] == 2
    assert payload["metrics"]["average_monthly_obligations"] == 25_000

    signals_response = await authed_client.get(f"/intelligence/cases/{case.id}/signals")
    assert signals_response.status_code == 200
    assert {item["subcategory"] for item in signals_response.json()} == {"salary", "emi"}


async def test_review_agent_builds_memo_without_changing_score(db, authed_client):
    case = Case(id="agent-case", name="Agent Demo", status="open", created_by="test-user")
    document = Document(
        id="agent-doc",
        case_id=case.id,
        filename="statement.csv",
        file_path="/tmp/statement.csv",
        file_type="bank_statement",
        status="parsed",
    )
    transactions = [
        Transaction(
            id="agent-salary",
            case_id=case.id,
            document_id=document.id,
            transaction_date=date(2026, 1, 1),
            description="SALARY CREDIT ACME LTD",
            amount=80_000,
            transaction_type="credit",
        ),
        Transaction(
            id="agent-bounce",
            case_id=case.id,
            document_id=document.id,
            transaction_date=date(2026, 1, 5),
            description="NACH RETURN INSUFFICIENT FUNDS",
            amount=18_000,
            transaction_type="debit",
        ),
    ]
    db.add_all([case, document, *transactions])
    await db.flush()

    analysis_response = await authed_client.post(f"/intelligence/cases/{case.id}/analyze")
    assert analysis_response.status_code == 200
    analysis_payload = analysis_response.json()

    review_response = await authed_client.post(f"/intelligence/cases/{case.id}/agent-review")
    assert review_response.status_code == 200
    review = review_response.json()

    assert review["risk_score"] == analysis_payload["risk_score"]
    assert review["risk_band"] == analysis_payload["risk_band"]
    assert review["agent_version"] == "review-agent-v1"
    assert review["provider"] == "deterministic"
    assert "Human underwriting review required." in review["memo"]
    assert any(finding["citation"] == "SIG002" for finding in review["findings"])
    assert review["follow_up_questions"]

    persisted = (await db.execute(select(AgentReview).where(AgentReview.case_id == case.id))).scalar_one()
    assert persisted.analysis_id == review["analysis_id"]


async def test_analyst_feedback_is_audit_only_and_preserves_evidence(db, authed_client):
    case = Case(id="feedback-case", name="Feedback Demo", status="open", created_by="test-user")
    document = Document(
        id="feedback-doc",
        case_id=case.id,
        filename="statement.csv",
        file_path="/tmp/statement.csv",
        file_type="bank_statement",
        status="parsed",
    )
    transaction = Transaction(
        id="feedback-salary",
        case_id=case.id,
        document_id=document.id,
        transaction_date=date(2026, 1, 1),
        description="SALARY CREDIT ACME LTD",
        amount=90_000,
        transaction_type="credit",
    )
    db.add_all([case, document, transaction])
    await db.flush()

    analysis_response = await authed_client.post(f"/intelligence/cases/{case.id}/analyze")
    original_analysis = analysis_response.json()
    signal = (await authed_client.get(f"/intelligence/cases/{case.id}/signals")).json()[0]

    feedback_response = await authed_client.post(
        f"/intelligence/cases/{case.id}/signals/{signal['id']}/feedback",
        json={"corrected_subcategory": "transfer", "note": "Analyst confirmed this is not payroll."},
    )
    assert feedback_response.status_code == 201
    feedback = feedback_response.json()
    assert feedback["analyst_id"] == "test-user"
    assert feedback["original_subcategory"] == "salary"
    assert feedback["corrected_subcategory"] == "transfer"

    assert (await authed_client.get(f"/intelligence/cases/{case.id}/feedback")).json() == [feedback]
    unchanged_signal = (await authed_client.get(f"/intelligence/cases/{case.id}/signals")).json()[0]
    unchanged_analysis = (await authed_client.get(f"/intelligence/cases/{case.id}/analysis")).json()
    assert unchanged_signal["subcategory"] == "salary"
    assert unchanged_analysis["risk_score"] == original_analysis["risk_score"]


async def test_agent_review_history_returns_all_persisted_snapshots(db, authed_client):
    case = Case(id="history-case", name="History Demo", status="open", created_by="test-user")
    document = Document(
        id="history-doc",
        case_id=case.id,
        filename="statement.csv",
        file_path="/tmp/statement.csv",
        file_type="bank_statement",
        status="parsed",
    )
    transaction = Transaction(
        id="history-salary",
        case_id=case.id,
        document_id=document.id,
        transaction_date=date(2026, 1, 1),
        description="SALARY CREDIT ACME LTD",
        amount=90_000,
        transaction_type="credit",
    )
    db.add_all([case, document, transaction])
    await db.flush()

    assert (await authed_client.post(f"/intelligence/cases/{case.id}/analyze")).status_code == 200
    first = (await authed_client.post(f"/intelligence/cases/{case.id}/agent-review")).json()
    second = (await authed_client.post(f"/intelligence/cases/{case.id}/agent-review")).json()

    history_response = await authed_client.get(f"/intelligence/cases/{case.id}/agent-reviews")
    assert history_response.status_code == 200
    history = history_response.json()
    assert {item["id"] for item in history} == {first["id"], second["id"]}
    assert all(item["analysis_id"] == first["analysis_id"] for item in history)


async def test_review_agent_service_routes_uncertainty_to_human():
    analysis = type("Analysis", (), {
        "risk_score": 8,
        "risk_band": "low",
        "risk_flags": [],
        "metrics": {
            "statement_months": 1,
            "transaction_count": 1,
            "average_monthly_income": 0,
            "average_monthly_surplus": 0,
            "fixed_obligation_to_income_ratio": 0,
            "income_stability_score": 0,
            "classification_coverage": 0,
            "returned_payment_count": 0,
            "unexplained_large_credit_count": 0,
            "cash_dependency_ratio": 0,
        },
    })()
    signals = [
        type("Signal", (), {
            "transaction_id": "unknown-credit",
            "category": "unclassified_credit",
            "subcategory": "unknown",
            "confidence": 0.25,
            "explanation": "No taxonomy rule matched.",
        })()
    ]

    review = await run_review_agent(analysis, signals)

    assert review["provider"] == "deterministic"
    assert any(step["status"] == "attention" for step in review["review_plan"])
    assert any("low-confidence" in question for question in review["follow_up_questions"])
    assert "Does not approve, reject" in " ".join(review["guardrails"])
