"""Foundation configuration, database, and error tests."""

import pytest
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import DEFAULT_SECRET_KEY, Settings


def test_production_rejects_default_secret() -> None:
    with pytest.raises(ValidationError, match="must be changed"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="postgresql+asyncpg://user:password@localhost/database",
            secret_key=DEFAULT_SECRET_KEY,
        )


def test_production_rejects_sqlite() -> None:
    with pytest.raises(ValidationError, match="PostgreSQL is required"):
        Settings(
            _env_file=None,
            environment="production",
            database_url="sqlite+aiosqlite:///:memory:",
            secret_key="a-secure-production-key-that-is-long-enough",
        )


@pytest.mark.anyio
async def test_isolated_database_session(db_session: AsyncSession) -> None:
    result = await db_session.execute(text("SELECT 1"))

    assert result.scalar_one() == 1
