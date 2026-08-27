"""Normalize CSV bank-statement rows into transaction records."""

import csv
from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.transaction import Transaction, TransactionCategory, TransactionType


_CREDIT_KEYWORDS = {
    "salary": TransactionCategory.salary,
    "payroll": TransactionCategory.salary,
    "rent received": TransactionCategory.rental_income,
    "rental": TransactionCategory.rental_income,
    "dividend": TransactionCategory.investment,
    "interest credit": TransactionCategory.investment,
    "loan disbursement": TransactionCategory.loan_receipt,
    "cash deposit": TransactionCategory.cash_deposit,
    "neft cr": TransactionCategory.transfer_in,
    "rtgs cr": TransactionCategory.transfer_in,
    "imps cr": TransactionCategory.transfer_in,
    "upi credit": TransactionCategory.transfer_in,
}

_DEBIT_KEYWORDS = {
    "emi": TransactionCategory.loan_repayment,
    "loan repayment": TransactionCategory.loan_repayment,
    "neft dr": TransactionCategory.transfer_out,
    "rtgs dr": TransactionCategory.transfer_out,
    "imps dr": TransactionCategory.transfer_out,
    "upi debit": TransactionCategory.transfer_out,
}


def _category(description: str, transaction_type: TransactionType) -> TransactionCategory:
    lookup = _CREDIT_KEYWORDS if transaction_type == TransactionType.credit else _DEBIT_KEYWORDS
    lowered = description.lower()
    for keyword, category in lookup.items():
        if keyword in lowered:
            return category
    return TransactionCategory.expense if transaction_type == TransactionType.debit else TransactionCategory.unknown


def _amount(value: str) -> float:
    cleaned = value.replace(",", "").replace("₹", "").replace("$", "").replace("Rs", "").strip()
    try:
        return abs(float(cleaned))
    except ValueError:
        return 0.0


def _date(value: str) -> date | None:
    for date_format in (
        "%d-%b-%Y", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y",
        "%d %b %Y", "%b %d, %Y", "%Y/%m/%d",
    ):
        try:
            return datetime.strptime(value.strip(), date_format).date()
        except ValueError:
            continue
    return None


async def normalise_bank_statement(
    file_path: str,
    case_id: str,
    document_id: str,
    db: AsyncSession,
) -> list[Transaction]:
    """Parse and stage normalized transactions from one statement."""
    encoding = "utf-8"
    try:
        with open(file_path, "r", encoding=encoding) as handle:
            handle.read(1024)
    except UnicodeDecodeError:
        encoding = "latin-1"

    transactions: list[Transaction] = []
    with open(file_path, "r", encoding=encoding, newline="") as handle:
        reader = csv.reader(handle)
        try:
            header = [column.strip().lower() for column in next(reader)]
        except StopIteration:
            return transactions

        def column_index(*tokens: str) -> int:
            return next(
                (index for index, column in enumerate(header) if any(token in column for token in tokens)),
                -1,
            )

        date_index = column_index("date")
        description_index = column_index("description", "narration", "particulars", "details", "remarks")
        credit_index = column_index("credit", "deposit", "cr")
        debit_index = column_index("debit", "withdrawal", "dr")
        amount_index = column_index("amount") if credit_index == debit_index == -1 else -1
        balance_index = column_index("balance", "closing")
        reference_index = column_index("reference", "ref", "cheque")
        account_index = column_index("account")

        for row in reader:
            if not row or not any(value.strip() for value in row):
                continue

            def value_at(index: int) -> str:
                return row[index].strip() if index >= 0 and index < len(row) else ""

            credit = _amount(value_at(credit_index))
            debit = _amount(value_at(debit_index))
            raw_amount = value_at(amount_index)
            if raw_amount and credit == debit == 0:
                parsed_amount = _amount(raw_amount)
                if raw_amount.lstrip().startswith("-"):
                    debit = parsed_amount
                else:
                    credit = parsed_amount
            if credit == debit == 0:
                continue

            transaction_type = TransactionType.credit if credit > 0 else TransactionType.debit
            description = value_at(description_index)
            transaction = Transaction(
                case_id=case_id,
                document_id=document_id,
                transaction_date=_date(value_at(date_index)),
                description=description,
                amount=credit or debit,
                transaction_type=transaction_type,
                category=_category(description, transaction_type),
                bank_account=value_at(account_index) or None,
                reference_number=value_at(reference_index) or None,
                balance_after=_amount(value_at(balance_index)) if value_at(balance_index) else None,
            )
            db.add(transaction)
            transactions.append(transaction)

    return transactions
