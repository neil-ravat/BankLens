"""Pytest fixtures for BankLens API tests.

Overrides the database engine to use sqlite+aiosqlite in-memory for testing,
creating and dropping tables dynamically for each test to ensure isolation.
"""

from collections.abc import AsyncGenerator
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.database import Base, get_db
from app.main import app

# Use an in-memory SQLite database for testing
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
)

TestingSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest.fixture
async def db() -> AsyncGenerator[AsyncSession, None]:
    """Provide a database session, creating tables dynamically for test isolation."""
    # Create tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Establish connection
    async with test_engine.connect() as connection:
        session = TestingSessionLocal(bind=connection)
        yield session
        await session.close()

    # Clean up and drop tables
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture(autouse=True)
async def override_db_dependency(db: AsyncSession):
    """Override get_db with the testing session."""
    app.dependency_overrides[get_db] = lambda: db
    yield
    app.dependency_overrides.pop(get_db, None)


@pytest.fixture(autouse=True)
def isolated_upload_storage(tmp_path, monkeypatch):
    """Keep uploaded statement files isolated per test."""
    from app.config import settings

    monkeypatch.setattr(settings, "storage_backend", "local")
    monkeypatch.setattr(settings, "uploads_dir", str(tmp_path / "uploads"))


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Provide a configured async HTTP client for app testing."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
    ) as async_client:
        yield async_client


@pytest.fixture
async def authed_client() -> AsyncGenerator[AsyncClient, None]:
    """Provide an authenticated HTTP client with a valid JWT Bearer token."""
    from jose import jwt
    from app.config import settings

    token = jwt.encode(
        {"sub": "test-user", "email": "test@example.com", "role": "investigator"},
        settings.secret_key,
        algorithm=settings.algorithm,
    )
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://testserver",
        headers={"Authorization": f"Bearer {token}"},
    ) as async_client:
        yield async_client
