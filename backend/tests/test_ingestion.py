"""Unit tests for the Case creation and Document Ingestion (Phase 1) system."""

import io
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_case_creation_and_listing(client: AsyncClient):
    """Verify case node initialization and registry fetching."""
    # 1. Create a User first to authenticate
    user_payload = {
        "email": "analyst@example.com",
        "password": "strongpassword",
        "full_name": "Test Agent",
        "role": "investigator",
    }
    reg_res = await client.post("/auth/register", json=user_payload)
    token = reg_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Create Case Node
    case_payload = {
        "name": "Acme Customer Review",
        "description": "Review six months of bank-statement activity.",
    }
    case_res = await client.post("/cases", json=case_payload, headers=headers)
    assert case_res.status_code == 201
    case_data = case_res.json()
    assert case_data["name"] == case_payload["name"]
    assert case_data["description"] == case_payload["description"]
    assert case_data["status"] == "open"
    assert case_data["classification"] is None

    # 3. Retrieve Case Registry
    list_res = await client.get("/cases", headers=headers)
    assert list_res.status_code == 200
    list_data = list_res.json()
    assert len(list_data) >= 1
    assert list_data[0]["id"] == case_data["id"]


@pytest.mark.asyncio
async def test_document_ingestion_workflow(client: AsyncClient):
    """Verify document upload, validation, and metadata extraction triggers."""
    # 1. Setup authenticated investigator
    user_payload = {
        "email": "reviewer@example.com",
        "password": "strongpassword",
        "full_name": "Credit Analyst",
        "role": "investigator",
    }
    reg_res = await client.post("/auth/register", json=user_payload)
    token = reg_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Create Case Node
    case_res = await client.post(
        "/cases",
        json={"name": "Sample Review", "description": "Statement analysis"},
        headers=headers,
    )
    case_id = case_res.json()["id"]

    # 3. Upload a mock Bank Statement (CSV)
    mock_csv_content = "Date,Description,Withdrawal,Deposit,Balance\n2026-01-01,Deposit,0,1500000,1500000\n2026-01-10,Debit,3000,0,1497000"
    file_bytes = io.BytesIO(mock_csv_content.encode("utf-8"))
    files = {"file": ("statement.csv", file_bytes, "text/csv")}

    upload_res = await client.post(
        f"/cases/{case_id}/documents?file_type=bank_statement",
        files=files,
        headers=headers,
    )
    assert upload_res.status_code == 201
    upload_data = upload_res.json()
    assert upload_data["filename"] == "statement.csv"
    assert upload_data["file_type"] == "bank_statement"
    assert upload_data["status"] == "processing"
    assert upload_data["doc_metadata"]["storage"]["backend"] == "local"
    assert upload_data["doc_metadata"]["storage"]["key"].startswith(
        f"cases/{case_id}/documents/"
    )
    assert upload_data["doc_metadata"]["storage"]["size_bytes"] == len(
        mock_csv_content.encode("utf-8")
    )

    # 4. Check Case documents list
    docs_res = await client.get(f"/cases/{case_id}/documents", headers=headers)
    assert docs_res.status_code == 200
    docs_data = docs_res.json()
    assert len(docs_data) == 1
    assert docs_data[0]["id"] == upload_data["id"]

    # 5. Raw statement remains downloadable through the storage adapter
    download_res = await client.get(
        f"/cases/{case_id}/documents/{upload_data['id']}/download",
        headers=headers,
    )
    assert download_res.status_code == 200
    assert download_res.text == mock_csv_content
