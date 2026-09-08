"""Tests for uploaded statement storage adapters."""

from pathlib import Path

import pytest

from app.services.storage import LocalStatementStorage


@pytest.mark.asyncio
async def test_local_statement_storage_writes_object_key(tmp_path):
    """Local storage should behave like object storage from the app's view."""
    storage = LocalStatementStorage(str(tmp_path / "objects"))

    stored = await storage.put_bytes(
        b"Date,Description,Deposit\n2026-01-01,Salary,1000\n",
        case_id="case-123",
        filename="../statement.csv",
    )

    assert stored.backend == "local"
    assert stored.key.startswith("cases/case-123/documents/")
    assert stored.key.endswith("-statement.csv")
    assert stored.size_bytes == 48
    assert Path(stored.local_path).exists()
    assert Path(stored.local_path).read_text(encoding="utf-8").startswith("Date")


@pytest.mark.asyncio
async def test_local_statement_storage_health(tmp_path):
    """Health should verify that the upload root is writable."""
    storage = LocalStatementStorage(str(tmp_path / "objects"))

    health = await storage.health()

    assert health == {"status": "healthy", "backend": "local"}
