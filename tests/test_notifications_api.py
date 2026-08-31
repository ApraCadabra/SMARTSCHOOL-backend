"""Notification delivery, privacy, and transaction-behaviour tests."""

import pytest
from fastapi.testclient import TestClient

from app.services.homework import HomeworkService
from tests.test_grading_api import create_grade, seed_grading_context
from tests.test_homework_api import create_homework, seed_homework_context
from tests.test_timetable_api import seed_timetable_context


def list_notifications(client: TestClient, headers: dict[str, str], **params: object) -> dict:
    response = client.get("/api/v1/notifications", headers=headers, params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_homework_notifications_are_private_paginated_and_markable(
    client: TestClient, seed_account
) -> None:
    context = seed_homework_context(client, seed_account)
    first_id = create_homework(client, context["teacher_headers"], context["class_subject_id"])
    second = client.post(
        "/api/v1/homework",
        headers=context["teacher_headers"],
        json={
            "class_subject_id": context["class_subject_id"],
            "details": "A second assignment.",
            "semester": 1,
            "date": "2026-10-02",
        },
    )
    assert second.status_code == 201, second.text

    first_page = list_notifications(client, context["guardian_headers"], page=1, page_size=1)
    assert first_page["meta"] == {
        "page": 1,
        "page_size": 1,
        "total_items": 2,
        "total_pages": 2,
    }
    assert first_page["items"][0]["type"] == "HOMEWORK_CREATED"
    assert first_page["items"][0]["payload"]["student_name"] == "Student One"

    count = client.get("/api/v1/notifications/unread-count", headers=context["guardian_headers"])
    assert count.status_code == 200
    assert count.json() == {"count": 2}

    other_login = client.post(
        "/api/v1/auth/login",
        json={"email": "other-guardian@example.com", "password": "correct horse battery staple"},
    )
    assert other_login.status_code == 200
    other_headers = {"Authorization": f"Bearer {other_login.json()['access_token']}"}
    foreign = client.patch(
        f"/api/v1/notifications/{first_page['items'][0]['notification_id']}/read",
        headers=other_headers,
    )
    assert foreign.status_code == 404
    assert list_notifications(client, other_headers)["items"] == []

    marked = client.patch(
        f"/api/v1/notifications/{first_page['items'][0]['notification_id']}/read",
        headers=context["guardian_headers"],
    )
    assert marked.status_code == 200
    assert marked.json()["read_at"] is not None
    all_marked = client.post(
        "/api/v1/notifications/mark-all-read", headers=context["guardian_headers"]
    )
    assert all_marked.status_code == 200
    assert all_marked.json() == {"updated_count": 1}
    assert client.get(
        "/api/v1/notifications/unread-count", headers=context["guardian_headers"]
    ).json() == {"count": 0}
    assert first_id > 0


def test_grade_exam_and_bulk_grade_notifications(client: TestClient, seed_account) -> None:
    context = seed_grading_context(client, seed_account)
    grade_id = create_grade(client, context["admin_headers"], context["subject_id"])
    row = {
        "grade_id": grade_id,
        "student_id": context["student_id"],
        "academic_year_id": context["year_id"],
        "semester": 1,
        "value": 42,
    }
    first_bulk = client.post(
        "/api/v1/student-grades/bulk", headers=context["teacher_headers"], json={"rows": [row]}
    )
    assert first_bulk.status_code == 200, first_bulk.text
    # Saving the same bulk row is a no-op and must not create notification spam.
    repeat_bulk = client.post(
        "/api/v1/student-grades/bulk", headers=context["teacher_headers"], json={"rows": [row]}
    )
    assert repeat_bulk.status_code == 200, repeat_bulk.text
    exam = client.post(
        "/api/v1/exams",
        headers=context["admin_headers"],
        json={
            "grade_id": grade_id,
            "date": "2026-11-15",
            "semester": 1,
            "academic_year_id": context["year_id"],
        },
    )
    assert exam.status_code == 201, exam.text

    received = list_notifications(client, context["guardian_headers"])
    assert [item["type"] for item in received["items"]] == [
        "EXAM_CREATED",
        "STUDENT_GRADE_CREATED",
    ]
    other_received = list_notifications(client, context["other_guardian_headers"])
    assert [item["type"] for item in other_received["items"]] == ["EXAM_CREATED"]
    assert other_received["items"][0]["payload"]["student_name"] == "Student Two"


def test_timetable_generation_notifies_each_affected_teacher_once(
    client: TestClient, seed_account
) -> None:
    context = seed_timetable_context(client, seed_account)
    generated = client.post(
        "/api/v1/timetable/generate", headers=context["headers"], json={"commit": True}
    )
    assert generated.status_code == 200, generated.text
    assert generated.json()["valid"] is True
    teacher_login = client.post(
        "/api/v1/auth/login",
        json={"email": "timetable-one@example.com", "password": "correct horse battery staple"},
    )
    assert teacher_login.status_code == 200
    teacher_headers = {"Authorization": f"Bearer {teacher_login.json()['access_token']}"}
    received = list_notifications(client, teacher_headers)
    assert len(received["items"]) == 1
    assert received["items"][0]["type"] == "TIMETABLE_CHANGED"
    assert received["items"][0]["payload"] == {"audience": "teacher"}


def test_failed_homework_transaction_leaves_no_notification(
    client: TestClient, seed_account, monkeypatch
) -> None:
    context = seed_homework_context(client, seed_account)

    async def fail_audit(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("force rollback after notification creation")

    monkeypatch.setattr(HomeworkService, "_audit", fail_audit)
    with pytest.raises(RuntimeError, match="force rollback"):
        client.post(
            "/api/v1/homework",
            headers=context["teacher_headers"],
            json={
                "class_subject_id": context["class_subject_id"],
                "details": "This transaction fails.",
                "semester": 1,
                "date": "2026-10-03",
            },
        )
    assert list_notifications(client, context["guardian_headers"])["items"] == []
