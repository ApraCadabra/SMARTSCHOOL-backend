"""User and RBAC API business-rule tests."""

import asyncio
from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.session import async_session_maker
from app.models.audit_log import AuditLog
from tests.conftest import SeededAccount


def test_permission_dependency_rejects_missing_permission(
    client: TestClient,
    seed_account: Callable[..., SeededAccount],
) -> None:
    account = seed_account(role_name="Teacher", permissions=())
    login = client.post(
        "/api/v1/auth/login",
        json={"email": account.email, "password": account.password},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    response = client.get("/api/v1/users", headers=headers)

    assert response.status_code == 403
    assert response.json()["code"] == "PERMISSION_REQUIRED"


def test_user_email_is_unique_case_insensitively_and_password_is_hidden(
    client: TestClient,
    admin_account: SeededAccount,
    admin_headers: dict[str, str],
) -> None:
    create_payload = {
        "role_id": admin_account.role_id,
        "email": "New.User@Example.com",
        "password": "a secure user password",
        "name": "New User",
    }
    created = client.post("/api/v1/users", headers=admin_headers, json=create_payload)

    assert created.status_code == 201
    assert created.json()["email"] == "new.user@example.com"
    assert "password" not in created.json()
    assert "password_hash" not in created.json()

    duplicate = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={**create_payload, "email": "NEW.USER@example.COM"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "EMAIL_CONFLICT"


def test_user_restore_rechecks_active_email_conflict(
    client: TestClient,
    admin_account: SeededAccount,
    admin_headers: dict[str, str],
) -> None:
    payload = {
        "role_id": admin_account.role_id,
        "email": "restore@example.com",
        "password": "a secure user password",
        "name": "Original User",
    }
    original = client.post("/api/v1/users", headers=admin_headers, json=payload).json()
    assert (
        client.delete(f"/api/v1/users/{original['user_id']}", headers=admin_headers).status_code
        == 204
    )
    assert (
        client.get(f"/api/v1/users/{original['user_id']}", headers=admin_headers).status_code == 404
    )

    replacement = client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={**payload, "name": "Replacement User"},
    )
    assert replacement.status_code == 201

    restore = client.post(
        f"/api/v1/users/{original['user_id']}/restore",
        headers=admin_headers,
    )
    assert restore.status_code == 409
    assert restore.json()["code"] == "EMAIL_CONFLICT"


def test_role_permission_replacement_and_security_changes_are_audited(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    role = client.post(
        "/api/v1/roles",
        headers=admin_headers,
        json={"name": "Custom", "color": "#1D4ED8"},
    )
    permission = client.post(
        "/api/v1/permissions",
        headers=admin_headers,
        json={"name": "custom.read"},
    )
    assert role.status_code == 201
    assert role.json()["color"] == "#1D4ED8"
    assert permission.status_code == 201

    assigned = client.put(
        f"/api/v1/roles/{role.json()['role_id']}/permissions",
        headers=admin_headers,
        json={"permission_ids": [permission.json()["permission_id"]]},
    )
    assert assigned.status_code == 200
    assert [item["name"] for item in assigned.json()] == ["custom.read"]

    recolored = client.patch(
        f"/api/v1/roles/{role.json()['role_id']}",
        headers=admin_headers,
        json={"color": "#DC2626"},
    )
    assert recolored.status_code == 200
    assert recolored.json()["color"] == "#DC2626"

    async def audited_actions() -> set[str]:
        async with async_session_maker() as session:
            return set((await session.scalars(select(AuditLog.action))).all())

    assert {"ROLE_CREATED", "PERMISSION_CREATED", "PERMISSIONS_CHANGED"}.issubset(
        asyncio.run(audited_actions())
    )


def test_assigned_role_cannot_be_deleted(
    client: TestClient,
    admin_account: SeededAccount,
    admin_headers: dict[str, str],
) -> None:
    response = client.delete(
        f"/api/v1/roles/{admin_account.role_id}",
        headers=admin_headers,
    )

    assert response.status_code == 409
    assert response.json()["code"] == "ROLE_IN_USE"


def test_required_roles_are_provisioned_and_cannot_be_removed_or_renamed(
    client: TestClient,
    admin_headers: dict[str, str],
) -> None:
    roles = client.get("/api/v1/roles", headers=admin_headers)

    assert roles.status_code == 200
    role_ids = {role["name"]: role["role_id"] for role in roles.json()["items"]}
    assert {"Admin", "Teacher", "Guardian"}.issubset(role_ids)

    deleted = client.delete(f"/api/v1/roles/{role_ids['Teacher']}", headers=admin_headers)
    assert deleted.status_code == 409
    assert deleted.json()["code"] == "ROLE_PROTECTED"

    renamed = client.patch(
        f"/api/v1/roles/{role_ids['Guardian']}",
        headers=admin_headers,
        json={"name": "Family"},
    )
    assert renamed.status_code == 409
    assert renamed.json()["code"] == "ROLE_PROTECTED"


def test_user_cannot_delete_self_or_change_own_role_permissions(
    client: TestClient,
    admin_account: SeededAccount,
    admin_headers: dict[str, str],
) -> None:
    deleted = client.delete(f"/api/v1/users/{admin_account.user_id}", headers=admin_headers)
    assert deleted.status_code == 403
    assert deleted.json()["code"] == "SELF_DELETION_FORBIDDEN"

    permissions_changed = client.put(
        f"/api/v1/roles/{admin_account.role_id}/permissions",
        headers=admin_headers,
        json={"permission_ids": []},
    )
    assert permissions_changed.status_code == 403
    assert permissions_changed.json()["code"] == "OWN_ROLE_PERMISSIONS_FORBIDDEN"
