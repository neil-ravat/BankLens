"""Bank-statement parsing and structural validation."""

import csv
from typing import Any


class ParserError(Exception):
    """Raised when an uploaded statement cannot be parsed."""


def _encoding_for(file_path: str) -> str:
    try:
        with open(file_path, "r", encoding="utf-8") as handle:
            handle.read(1024)
        return "utf-8"
    except UnicodeDecodeError:
        return "latin-1"


def _amount(value: str) -> float:
    cleaned = value.replace(",", "").replace("$", "").replace("₹", "").replace("Rs", "").strip()
    if not cleaned:
        return 0.0
    try:
        return float(cleaned)
    except ValueError:
        return 0.0


def parse_document(file_path: str, file_type: str) -> dict[str, Any]:
    """Validate a CSV bank statement and return ingestion metadata."""
    if file_type != "bank_statement":
        raise ParserError(f"Unsupported document type: {file_type}")

    try:
        with open(file_path, "r", encoding=_encoding_for(file_path), newline="") as handle:
            reader = csv.reader(handle)
            try:
                header = [column.strip() for column in next(reader)]
            except StopIteration as exc:
                raise ParserError("Empty bank statement file") from exc

            columns = [column for column in header if column]
            lowered = [column.lower() for column in header]
            if not any("date" in column for column in lowered):
                raise ParserError("Statement must include a date column")
            narration_tokens = ("description", "narration", "particulars", "details", "remarks")
            if not any(token in column for column in lowered for token in narration_tokens):
                raise ParserError("Statement must include a narration or description column")

            def index_for(*tokens: str) -> int:
                return next(
                    (index for index, column in enumerate(lowered) if any(token in column for token in tokens)),
                    -1,
                )

            credit_index = index_for("credit", "deposit", "cr")
            debit_index = index_for("debit", "withdrawal", "dr")
            amount_index = index_for("amount") if credit_index == debit_index == -1 else -1
            if credit_index == debit_index == amount_index == -1:
                raise ParserError("Statement must include credit/debit columns or an amount column")

            row_count = 0
            total_credits = 0.0
            total_debits = 0.0
            sample_rows: list[list[str]] = []
            for row in reader:
                if not row or not any(value.strip() for value in row):
                    continue
                row_count += 1
                if credit_index >= 0 and credit_index < len(row):
                    total_credits += abs(_amount(row[credit_index]))
                if debit_index >= 0 and debit_index < len(row):
                    total_debits += abs(_amount(row[debit_index]))
                if amount_index >= 0 and amount_index < len(row):
                    amount = _amount(row[amount_index])
                    if amount >= 0:
                        total_credits += amount
                    else:
                        total_debits += abs(amount)
                if len(sample_rows) < 5:
                    sample_rows.append(row)

        if row_count == 0:
            raise ParserError("Statement contains no transaction rows")

        return {
            "columns": columns,
            "row_count": row_count,
            "total_deposits": round(total_credits, 2),
            "total_withdrawals": round(total_debits, 2),
            "net_flow": round(total_credits - total_debits, 2),
            "sample_rows": sample_rows,
        }
    except ParserError:
        raise
    except Exception as exc:
        raise ParserError(f"Failed to parse bank statement: {exc}") from exc
