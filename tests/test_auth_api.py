"""Authentication, session, and security-audit API tests."""

import asyncio
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.session import async_session_maker
from app.models.audit_log import AuditLog
from app.models.user import AuthSession, User
from tests.conftest import SeededAccount


def login(client: TestClient, account: SeededAccount) -> dict[str, object]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": account.email.upper(), "password": account.password},
    )
    assert response.status_code == 200
    return response.json()


def test_authentication_is_required(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_is_case_insensitive_and_never_exposes_password(
    client: TestClient,
    admin_account: SeededAccount,
) -> None:
    payload = login(client, admin_account)

    assert payload["token_type"] == "Bearer"
    assert payload["refresh_token"]
    assert "password" not in payload["user"]
    assert "password_hash" not in payload["user"]

    async def stored_secrets() -> tuple[str, str]:
        async with async_session_maker() as session:
            user = await session.scalar(select(User).where(User.user_id == admin_account.user_id))
            auth_session = await session.scalar(select(AuthSession))
            assert user is not None
            assert auth_session is not None
            return user.password_hash, auth_session.refresh_token_hash

    password_hash, refresh_hash = asyncio.run(stored_secrets())
    assert password_hash != admin_account.password
    assert refresh_hash != payload["refresh_token"]


def test_me_returns_role_and_resolved_permissions(
    client: TestClient,
    admin_account: SeededAccount,
) -> None:
    tokens = login(client, admin_account)
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )

    assert response.status_code == 200
    assert response.json()["role"]["name"] == "Admin"
    assert response.json()["permissions"] == ["roles.manage", "users.manage", "users.read"]


def test_failed_login_is_audited_without_password(
    client: TestClient,
    admin_account: SeededAccount,
) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": admin_account.email, "password": "incorrect password"},
    )

    assert response.status_code == 401

    async def audit_details() -> dict[str, object] | None:
        async with async_session_maker() as session:
            audit_log = await session.scalar(
                select(AuditLog).where(AuditLog.action == "LOGIN_FAILED")
            )
            assert audit_log is not None
            return audit_log.details

    details = asyncio.run(audit_details())
    assert details is not None
    assert "password" not in details


def test_refresh_token_is_rotated_and_cannot_be_reused(
    client: TestClient,
    admin_account: SeededAccount,
) -> None:
    first_tokens = login(client, admin_account)
    old_refresh_token = first_tokens["refresh_token"]

    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh_token},
    )
    assert response.status_code == 200
    assert response.json()["refresh_token"] != old_refresh_token

    reused = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh_token},
    )
    assert reused.status_code == 401


def test_logout_revokes_current_access_session(
    client: TestClient,
    admin_account: SeededAccount,
) -> None:
    tokens = login(client, admin_account)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_inactive_session_is_rejected(
    client: TestClient,
    admin_account: SeededAccount,
) -> None:
    tokens = login(client, admin_account)

    async def expire_by_inactivity() -> None:
        async with async_session_maker() as session:
            auth_session = await session.scalar(select(AuthSession))
            assert auth_session is not None
            auth_session.last_activity_at = datetime.now(UTC) - timedelta(minutes=31)
            await session.commit()

    asyncio.run(expire_by_inactivity())
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )

    assert response.status_code == 401
    assert response.json()["code"] == "SESSION_INACTIVE"


def test_change_password_revokes_existing_session(
    client: TestClient,
    admin_account: SeededAccount,
) -> None:
    tokens = login(client, admin_account)
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    new_password = "a different secure password"

    response = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={
            "current_password": admin_account.password,
            "new_password": new_password,
        },
    )
    assert response.status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": admin_account.email, "password": new_password},
        ).status_code
        == 200
    )


def test_login_rate_limit_is_enforced(
    client: TestClient,
    admin_account: SeededAccount,
) -> None:
    for _ in range(5):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": admin_account.email, "password": "incorrect password"},
        )
        assert response.status_code == 401

    limited = client.post(
        "/api/v1/auth/login",
        json={"email": admin_account.email, "password": "incorrect password"},
    )
    assert limited.status_code == 429
    assert limited.json()["code"] == "LOGIN_RATE_LIMITED"
