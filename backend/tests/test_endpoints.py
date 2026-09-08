"""Unit tests for BankLens health check and authentication endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_root_endpoint(client: AsyncClient):
    """Verify that root endpoint returns app metadata."""
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["service"] == "BankLens Intelligence"
    assert "version" in data
    assert data["docs"] == "/docs"


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    """Verify that health check reports database connection status."""
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"
    assert data["storage"] == "healthy"


@pytest.mark.asyncio
async def test_liveness_and_readiness_checks(client: AsyncClient):
    """Verify cloud-style liveness and readiness endpoints."""
    live_response = await client.get("/live")
    assert live_response.status_code == 200
    assert live_response.json()["status"] == "alive"

    ready_response = await client.get("/ready")
    assert ready_response.status_code == 200
    ready_data = ready_response.json()
    assert ready_data["status"] == "ready"
    assert ready_data["checks"]["database"]["status"] == "healthy"
    assert ready_data["checks"]["storage"]["status"] == "healthy"


@pytest.mark.asyncio
async def test_cors_preflight_does_not_require_auth(client: AsyncClient):
    """Verify browser preflight requests reach the CORS middleware."""
    response = await client.options(
        "/cases",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


@pytest.mark.asyncio
async def test_auth_workflow(client: AsyncClient):
    """Verify registration, login, and token validation workflow."""
    user_payload = {
        "email": "test-investigator@agency.gov",
        "password": "supersecretpassword",
        "full_name": "Test Agent",
        "role": "investigator",
    }

    # 1. Register User
    reg_response = await client.post("/auth/register", json=user_payload)
    assert reg_response.status_code == 201
    reg_data = reg_response.json()
    assert "access_token" in reg_data
    assert reg_data["email"] == user_payload["email"]
    assert reg_data["role"] == "investigator"

    # 2. Login User
    login_payload = {
        "email": user_payload["email"],
        "password": user_payload["password"],
    }
    login_response = await client.post("/auth/login", json=login_payload)
    assert login_response.status_code == 200
    login_data = login_response.json()
    assert "access_token" in login_data
    assert login_data["email"] == user_payload["email"]

    # 3. Login with Invalid Password
    bad_login_payload = {
        "email": user_payload["email"],
        "password": "wrongpassword",
    }
    bad_login_response = await client.post("/auth/login", json=bad_login_payload)
    assert bad_login_response.status_code == 401
    assert "detail" in bad_login_response.json()


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    """Verify that registering with a duplicate email fails with 400."""
    user_payload = {
        "email": "duplicate@agency.gov",
        "password": "securepassword",
        "full_name": "Agent Dup",
        "role": "auditor",
    }

    # Register first time
    res1 = await client.post("/auth/register", json=user_payload)
    assert res1.status_code == 201

    # Register second time
    res2 = await client.post("/auth/register", json=user_payload)
    assert res2.status_code == 400
    assert "already registered" in res2.json()["detail"]
