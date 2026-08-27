"""Normalized bank-statement transaction model."""

import enum
import uuid
from datetime import date, datetime, timezone

from sqlalchemy import Date, DateTime, Enum, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class TransactionType(str, enum.Enum):
    """Direction of a financial transaction."""

    credit = "credit"      # money in
    debit = "debit"        # money out


class TransactionCategory(str, enum.Enum):
    """High-level semantic category of a transaction."""

    salary = "salary"
    business_income = "business_income"
    rental_income = "rental_income"
    investment = "investment"
    loan_receipt = "loan_receipt"
    cash_deposit = "cash_deposit"
    transfer_in = "transfer_in"
    expense = "expense"
    tax_payment = "tax_payment"
    loan_repayment = "loan_repayment"
    transfer_out = "transfer_out"
    unknown = "unknown"


class Transaction(Base):
    """Normalised financial transaction record.

    Attributes:
        id: UUID primary key.
        case_id: Parent investigation case.
        document_id: Source document this line was parsed from.
        transaction_date: Date the transaction occurred.
        description: Raw narrative text from the source document.
        amount: Absolute monetary value.
        transaction_type: credit or debit.
        category: Semantic category (salary, expense, …).
        bank_account: Masked account identifier (last 4 digits).
        reference_number: Bank or invoice reference, if available.
        counterparty: Vendor, payer, or payee name.
        balance_after: Closing balance after this transaction, if available.
        currency: ISO 4217 currency code (default INR).
        created_at: UTC timestamp of normalisation.
    """

    __tablename__ = "transactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    case_id: Mapped[str] = mapped_column(String(36), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False, index=True)
    document_id: Mapped[str] = mapped_column(String(36), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    transaction_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=False, default="")
    amount: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    transaction_type: Mapped[TransactionType] = mapped_column(Enum(TransactionType), nullable=False, default=TransactionType.credit)
    category: Mapped[TransactionCategory] = mapped_column(Enum(TransactionCategory), nullable=False, default=TransactionCategory.unknown)
    bank_account: Mapped[str | None] = mapped_column(String(50), nullable=True)
    reference_number: Mapped[str | None] = mapped_column(String(255), nullable=True)
    counterparty: Mapped[str | None] = mapped_column(String(255), nullable=True)
    balance_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="INR")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    def __repr__(self) -> str:
        """Return string representation of the transaction."""
        return f"<Transaction {self.transaction_type.value} {self.currency} {self.amount} on {self.transaction_date}>"
