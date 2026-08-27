"""Bank-statement normalization and transaction query endpoints."""

from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.case import Case
from app.models.document import Document
from app.models.transaction import Transaction
from app.services.normaliser import normalise_bank_statement
from app.services.parser import parse_document

router = APIRouter(prefix="/financial", tags=["Transactions"])


class TransactionOut(BaseModel):
    """Serialized normalized transaction."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    document_id: str
    transaction_date: date | None
    description: str
    amount: float
    transaction_type: str
    category: str
    bank_account: str | None
    reference_number: str | None
    counterparty: str | None
    balance_after: float | None
    currency: str


class NormalisationResult(BaseModel):
    case_id: str
    documents_processed: int
    transactions_created: int
    errors: list[dict[str, str]]


class CashFlowSummary(BaseModel):
    case_id: str
    total_credits: float
    total_debits: float
    net_flow: float
    transaction_count: int
    category_breakdown: dict[str, float]


async def _require_case(case_id: str, db: AsyncSession) -> Case:
    case = (await db.execute(select(Case).where(Case.id == case_id))).scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Case not found")
    return case


@router.post(
    "/cases/{case_id}/normalise",
    response_model=NormalisationResult,
    summary="Normalize uploaded bank statements",
)
async def normalise_case(
    case_id: str,
    db: AsyncSession = Depends(get_db),
) -> NormalisationResult:
    """Replace derived transactions for each uploaded statement."""
    await _require_case(case_id, db)
    documents = list(
        (
            await db.execute(
                select(Document).where(
                    Document.case_id == case_id,
                    Document.file_type == "bank_statement",
                )
            )
        ).scalars().all()
    )

    processed = 0
    created = 0
    errors: list[dict[str, str]] = []
    for document in documents:
        try:
            parse_document(document.file_path, document.file_type)
            await db.execute(delete(Transaction).where(Transaction.document_id == document.id))
            transactions = await normalise_bank_statement(
                document.file_path,
                case_id,
                document.id,
                db,
            )
            processed += 1
            created += len(transactions)
        except Exception as exc:  # noqa: BLE001
            errors.append({"document_id": document.id, "error": str(exc)})

    await db.flush()
    return NormalisationResult(
        case_id=case_id,
        documents_processed=processed,
        transactions_created=created,
        errors=errors,
    )


@router.get("/cases/{case_id}/transactions", response_model=list[TransactionOut])
async def list_transactions(
    case_id: str,
    limit: int = Query(default=100, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> list[Transaction]:
    """Return normalized transactions in statement order."""
    await _require_case(case_id, db)
    result = await db.execute(
        select(Transaction)
        .where(Transaction.case_id == case_id)
        .order_by(Transaction.transaction_date, Transaction.created_at)
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all())


@router.get("/cases/{case_id}/summary", response_model=CashFlowSummary)
async def cash_flow_summary(
    case_id: str,
    db: AsyncSession = Depends(get_db),
) -> CashFlowSummary:
    """Return compact transaction totals for a customer case."""
    await _require_case(case_id, db)
    transactions = list(
        (
            await db.execute(select(Transaction).where(Transaction.case_id == case_id))
        ).scalars().all()
    )
    total_credits = sum(
        transaction.amount
        for transaction in transactions
        if transaction.transaction_type.value == "credit"
    )
    total_debits = sum(
        transaction.amount
        for transaction in transactions
        if transaction.transaction_type.value == "debit"
    )
    category_breakdown: dict[str, float] = {}
    for transaction in transactions:
        key = transaction.category.value
        category_breakdown[key] = round(category_breakdown.get(key, 0.0) + transaction.amount, 2)

    return CashFlowSummary(
        case_id=case_id,
        total_credits=round(total_credits, 2),
        total_debits=round(total_debits, 2),
        net_flow=round(total_credits - total_debits, 2),
        transaction_count=len(transactions),
        category_breakdown=category_breakdown,
    )
