"""Milestone 9 protected attachment upload, content, and authorization tests."""

from fastapi.testclient import TestClient

from tests.test_people_academic_api import (
    add_user_to_existing_role,
    create_guardian,
    login_headers,
)

ADMIN_PERMISSIONS = (
    "guardians.read",
    "guardians.manage",
    "students.read",
    "students.manage",
    "attachments.read",
    "attachments.manage",
)

PNG_BYTES = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"


def create_student(client: TestClient, headers: dict[str, str], guardian_id: int, name: str) -> int:
    response = client.post(
        "/api/v1/students",
        headers=headers,
        json={
            "guardian_id": guardian_id,
            "name": name,
            "gender": "FEMALE",
            "date_of_birth": "2014-01-01",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["student_id"]


def seed_attachment_context(client: TestClient, seed_account) -> dict[str, object]:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    admin_headers = login_headers(client, admin)
    first_guardian_user = seed_account(
        email="attachment-guardian@example.com",
        role_name="Guardian",
        permissions=("attachments.read",),
    )
    second_guardian_user = add_user_to_existing_role(
        "other-attachment-guardian@example.com", "Guardian"
    )
    first_guardian_id = create_guardian(client, admin_headers, first_guardian_user.user_id)
    second_guardian_id = create_guardian(client, admin_headers, second_guardian_user.user_id)
    first_student_id = create_student(client, admin_headers, first_guardian_id, "First Student")
    second_student_id = create_student(client, admin_headers, second_guardian_id, "Second Student")
    return {
        "admin_headers": admin_headers,
        "guardian_headers": login_headers(client, first_guardian_user),
        "first_student_id": first_student_id,
        "second_student_id": second_student_id,
    }


def upload_student_png(client: TestClient, headers: dict[str, str], student_id: int):
    return client.post(
        "/api/v1/attachments",
        headers=headers,
        data={"table_name": "students", "foreign_key_id": str(student_id)},
        files={"file": ("../../spoofed.pdf", PNG_BYTES, "application/pdf")},
    )


def test_attachment_derives_metadata_and_uses_protected_content_endpoint(
    client: TestClient, seed_account
) -> None:
    context = seed_attachment_context(client, seed_account)
    uploaded = upload_student_png(client, context["admin_headers"], context["first_student_id"])
    assert uploaded.status_code == 201, uploaded.text
    attachment = uploaded.json()
    assert attachment["table_name"] == "students"
    assert attachment["mime_type"] == "image/png"
    assert attachment["size"] == len(PNG_BYTES)
    assert attachment["original_name"] == "spoofed.pdf"
    assert attachment["stored_name"].endswith(".png")
    assert attachment["path"] == attachment["stored_name"]

    content = client.get(
        f"/api/v1/attachments/{attachment['attachment_id']}/content",
        headers=context["admin_headers"],
    )
    assert content.status_code == 200
    assert content.headers["content-type"].startswith("image/png")
    assert content.content == PNG_BYTES

    deleted = client.delete(
        f"/api/v1/attachments/{attachment['attachment_id']}", headers=context["admin_headers"]
    )
    assert deleted.status_code == 204
    assert (
        client.get(
            f"/api/v1/attachments/{attachment['attachment_id']}",
            headers=context["admin_headers"],
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/v1/students/{context['first_student_id']}", headers=context["admin_headers"]
        ).status_code
        == 204
    )
    deleted_target = upload_student_png(
        client, context["admin_headers"], context["first_student_id"]
    )
    assert deleted_target.status_code == 404


def test_attachment_rejects_untrusted_content_and_unauthorized_target_access(
    client: TestClient, seed_account
) -> None:
    context = seed_attachment_context(client, seed_account)
    unsupported = client.post(
        "/api/v1/attachments",
        headers=context["admin_headers"],
        data={"table_name": "students", "foreign_key_id": str(context["first_student_id"])},
        files={"file": ("report.pdf", b"not a PDF", "application/pdf")},
    )
    assert unsupported.status_code == 400
    assert unsupported.json()["code"] == "ATTACHMENT_UNSUPPORTED_CONTENT"

    oversized = client.post(
        "/api/v1/attachments",
        headers=context["admin_headers"],
        data={"table_name": "students", "foreign_key_id": str(context["first_student_id"])},
        files={"file": ("large.png", PNG_BYTES + b"x" * (10 * 1024 * 1024), "image/png")},
    )
    assert oversized.status_code == 400
    assert oversized.json()["code"] == "ATTACHMENT_TOO_LARGE"

    uploaded = upload_student_png(client, context["admin_headers"], context["second_student_id"])
    assert uploaded.status_code == 201, uploaded.text
    attachment_id = uploaded.json()["attachment_id"]
    denied = client.get(f"/api/v1/attachments/{attachment_id}", headers=context["guardian_headers"])
    assert denied.status_code == 403
    denied_content = client.get(
        f"/api/v1/attachments/{attachment_id}/content", headers=context["guardian_headers"]
    )
    assert denied_content.status_code == 403
    assert (
        client.delete(
            f"/api/v1/attachments/{attachment_id}", headers=context["admin_headers"]
        ).status_code
        == 204
    )
