"""Tests for the explainable statement-intelligence engine and API."""

from datetime import date
from types import SimpleNamespace

from app.models.case import Case
from app.models.document import Document
from app.models.transaction import Transaction
from app.services.statement_intelligence.engine import analyze_transactions, classify_narration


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
