"""Shared test environment and async database fixtures."""

import asyncio
import os
import shutil
import tempfile
from collections.abc import AsyncIterator, Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

database_fd, database_path = tempfile.mkstemp(prefix="smartschool-tests-", suffix=".db")
os.close(database_fd)
attachment_storage_path = tempfile.mkdtemp(prefix="smartschool-attachments-tests-")
os.environ["SMARTSCHOOL_ENVIRONMENT"] = "test"
os.environ["SMARTSCHOOL_DATABASE_URL"] = f"sqlite+aiosqlite:///{database_path}"
os.environ["SMARTSCHOOL_SQL_ECHO"] = "false"
os.environ["SMARTSCHOOL_ATTACHMENT_STORAGE_DIR"] = attachment_storage_path

import app.models  # noqa: E402, F401
from app.core.rate_limit import login_rate_limiter  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import async_session_maker, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.rbac import Permission, PermissionMatrix, Role  # noqa: E402
from app.models.user import User  # noqa: E402


@dataclass(frozen=True)
class SeededAccount:
    user_id: int
    role_id: int
    email: str
    password: str


async def reset_application_database() -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def client() -> Iterator[TestClient]:
    asyncio.run(reset_application_database())
    asyncio.run(login_rate_limiter.reset())
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def seed_account(client: TestClient) -> Callable[..., SeededAccount]:
    """Seed an account and its exact role permissions in the application database."""

    def seed(
        *,
        email: str = "admin@example.com",
        password: str = "correct horse battery staple",
        role_name: str = "Admin",
        permissions: tuple[str, ...] = ("users.read", "users.manage", "roles.manage"),
    ) -> SeededAccount:
        async def create() -> SeededAccount:
            async with async_session_maker() as session:
                role = await session.scalar(select(Role).where(Role.name == role_name))
                if role is None:
                    role = Role(name=role_name)
                    session.add(role)
                    await session.flush()
                for permission_name in permissions:
                    permission = await session.scalar(
                        select(Permission).where(Permission.name == permission_name)
                    )
                    if permission is None:
                        permission = Permission(name=permission_name)
                        session.add(permission)
                        await session.flush()
                    matrix_row = await session.scalar(
                        select(PermissionMatrix).where(
                            PermissionMatrix.role_id == role.role_id,
                            PermissionMatrix.permission_id == permission.permission_id,
                        )
                    )
                    if matrix_row is None:
                        session.add(
                            PermissionMatrix(
                                role_id=role.role_id,
                                permission_id=permission.permission_id,
                            )
                        )
                user = User(
                    role_id=role.role_id,
                    email=email.casefold(),
                    password_hash=hash_password(password),
                    name="Test User",
                )
                session.add(user)
                await session.commit()
                return SeededAccount(
                    user_id=user.user_id,
                    role_id=role.role_id,
                    email=email,
                    password=password,
                )

        return asyncio.run(create())

    return seed


@pytest.fixture
def admin_account(seed_account: Callable[..., SeededAccount]) -> SeededAccount:
    return seed_account()


@pytest.fixture
def admin_headers(client: TestClient, admin_account: SeededAccount) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": admin_account.email, "password": admin_account.password},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
async def db_session() -> AsyncIterator[AsyncSession]:
    """Provide an isolated SQLAlchemy session for repository/service tests."""
    test_engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(test_engine, expire_on_commit=False)
    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with session_factory() as session:
        yield session
        await session.rollback()
    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    asyncio.run(engine.dispose())
    Path(database_path).unlink(missing_ok=True)
    shutil.rmtree(attachment_storage_path, ignore_errors=True)
