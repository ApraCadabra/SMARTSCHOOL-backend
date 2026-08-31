"""Milestone 8 current-timetable and generation business-rule tests."""

from collections import Counter

from fastapi.testclient import TestClient

from tests.test_people_academic_api import (
    add_user_to_existing_role,
    create_academic_year,
    create_class,
    create_teacher,
    login_headers,
)
from tests.test_teaching_api import create_day, create_session

ADMIN_PERMISSIONS = (
    "teachers.read",
    "teachers.manage",
    "academic_years.read",
    "academic_years.manage",
    "classes.read",
    "classes.manage",
    "subjects.read",
    "subjects.manage",
    "timetable.read",
    "timetable.manage",
)


def create_subject(client: TestClient, headers: dict[str, str], name: str, sessions: int) -> int:
    response = client.post(
        "/api/v1/subjects",
        headers=headers,
        json={
            "grade_level": 7,
            "name": name,
            "total_grade": 100,
            "number_of_sessions": sessions,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["subject_id"]


def assign(
    client: TestClient, headers: dict[str, str], class_id: int, subject_id: int, teacher_id: int
) -> int:
    response = client.post(
        "/api/v1/class-subjects",
        headers=headers,
        json={"class_id": class_id, "subject_id": subject_id, "teacher_id": teacher_id},
    )
    assert response.status_code == 201, response.text
    return response.json()["class_subject_id"]


def seed_timetable_context(client: TestClient, seed_account) -> dict[str, object]:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    headers = login_headers(client, admin)
    first_teacher_user = seed_account(email="timetable-one@example.com", role_name="Teacher")
    second_teacher_user = add_user_to_existing_role("timetable-two@example.com", "Teacher")
    first_teacher_id = create_teacher(client, headers, first_teacher_user.user_id)
    second_teacher_id = create_teacher(client, headers, second_teacher_user.user_id)
    year_id = create_academic_year(client, headers, "2026/2027", "2026-09-01", "2027-06-30")
    first_class_id = create_class(client, headers, year_id, first_teacher_id, "7A")
    second_class_id = create_class(client, headers, year_id, second_teacher_id, "7B")
    mathematics_id = create_subject(client, headers, "Mathematics", sessions=3)
    science_id = create_subject(client, headers, "Science", sessions=1)
    mathematics_assignment = assign(
        client, headers, first_class_id, mathematics_id, first_teacher_id
    )
    science_assignment = assign(client, headers, first_class_id, science_id, second_teacher_id)
    second_class_assignment = assign(client, headers, second_class_id, science_id, first_teacher_id)
    sunday_id = create_day(client, headers, "SUNDAY")
    monday_id = create_day(client, headers, "MONDAY")
    tuesday_id = create_day(client, headers, "TUESDAY")
    sessions = [
        create_session(client, headers, sunday_id, "08:00:00", "08:45:00"),
        create_session(client, headers, sunday_id, "08:45:00", "09:30:00"),
        create_session(client, headers, monday_id, "08:00:00", "08:45:00"),
        create_session(client, headers, monday_id, "08:45:00", "09:30:00"),
        create_session(client, headers, tuesday_id, "08:00:00", "08:45:00"),
    ]
    for teacher_id in (first_teacher_id, second_teacher_id):
        availability = client.put(
            f"/api/v1/teachers/{teacher_id}/availability",
            headers=headers,
            json={"session_ids": sessions},
        )
        assert availability.status_code == 200, availability.text
    return {
        "headers": headers,
        "year_id": year_id,
        "first_class_id": first_class_id,
        "first_teacher_id": first_teacher_id,
        "second_teacher_id": second_teacher_id,
        "mathematics_assignment": mathematics_assignment,
        "science_assignment": science_assignment,
        "second_class_assignment": second_class_assignment,
        "sessions": sessions,
    }


def test_manual_timetable_rejects_unavailable_teacher_and_slot_conflicts(
    client: TestClient, seed_account
) -> None:
    context = seed_timetable_context(client, seed_account)
    created = client.post(
        "/api/v1/timetable",
        headers=context["headers"],
        json={
            "session_id": context["sessions"][0],
            "class_subject_id": context["mathematics_assignment"],
        },
    )
    assert created.status_code == 201, created.text

    class_conflict = client.post(
        "/api/v1/timetable",
        headers=context["headers"],
        json={
            "session_id": context["sessions"][0],
            "class_subject_id": context["science_assignment"],
        },
    )
    assert class_conflict.status_code == 409
    assert class_conflict.json()["code"] == "TIMETABLE_SLOT_CONFLICT"

    teacher_conflict = client.post(
        "/api/v1/timetable",
        headers=context["headers"],
        json={
            "session_id": context["sessions"][0],
            "class_subject_id": context["second_class_assignment"],
        },
    )
    assert teacher_conflict.status_code == 409
    assert teacher_conflict.json()["code"] == "TIMETABLE_SLOT_CONFLICT"

    removed = client.put(
        f"/api/v1/teachers/{context['second_teacher_id']}/availability",
        headers=context["headers"],
        json={"session_ids": [context["sessions"][1]]},
    )
    assert removed.status_code == 200
    unavailable = client.post(
        "/api/v1/timetable",
        headers=context["headers"],
        json={
            "session_id": context["sessions"][2],
            "class_subject_id": context["science_assignment"],
        },
    )
    assert unavailable.status_code == 409
    assert unavailable.json()["code"] == "TEACHER_UNAVAILABLE"


def test_manual_timetable_draft_allows_conflicts_but_will_not_commit_them(
    client: TestClient, seed_account
) -> None:
    context = seed_timetable_context(client, seed_account)
    first = client.post(
        "/api/v1/timetable",
        headers=context["headers"],
        json={
            "session_id": context["sessions"][0],
            "class_subject_id": context["mathematics_assignment"],
        },
    )
    second = client.post(
        "/api/v1/timetable",
        headers=context["headers"],
        json={
            "session_id": context["sessions"][1],
            "class_subject_id": context["science_assignment"],
        },
    )
    assert first.status_code == 201, first.text
    assert second.status_code == 201, second.text

    conflicting = client.put(
        "/api/v1/timetable/commit",
        headers=context["headers"],
        json={
            "entries": [
                {
                    "timetable_id": first.json()["timetable_id"],
                    "session_id": context["sessions"][1],
                }
            ]
        },
    )
    assert conflicting.status_code == 200, conflicting.text
    assert conflicting.json()["valid"] is False
    conflict = next(
        item
        for item in conflicting.json()["conflicts"]
        if item["conflict_type"] == "CLASS_SESSION_CONFLICT"
    )
    assert set(conflict["class_subject_ids"]) == {
        context["mathematics_assignment"],
        context["science_assignment"],
    }

    current = client.get("/api/v1/timetable", headers=context["headers"])
    assert current.status_code == 200
    current_by_id = {entry["timetable_id"]: entry for entry in current.json()["items"]}
    assert current_by_id[first.json()["timetable_id"]]["session_id"] == context["sessions"][0]

    committed = client.put(
        "/api/v1/timetable/commit",
        headers=context["headers"],
        json={
            "entries": [
                {
                    "timetable_id": first.json()["timetable_id"],
                    "session_id": context["sessions"][1],
                },
                {
                    "timetable_id": second.json()["timetable_id"],
                    "session_id": context["sessions"][0],
                },
            ]
        },
    )
    assert committed.status_code == 200, committed.text
    assert committed.json()["valid"] is True
    current = client.get("/api/v1/timetable", headers=context["headers"])
    current_by_id = {entry["timetable_id"]: entry for entry in current.json()["items"]}
    assert current_by_id[first.json()["timetable_id"]]["session_id"] == context["sessions"][1]
    assert current_by_id[second.json()["timetable_id"]]["session_id"] == context["sessions"][0]


def test_class_subject_teacher_change_defers_timetable_conflicts_to_validation(
    client: TestClient, seed_account
) -> None:
    context = seed_timetable_context(client, seed_account)
    science_entry = client.post(
        "/api/v1/timetable",
        headers=context["headers"],
        json={
            "session_id": context["sessions"][1],
            "class_subject_id": context["science_assignment"],
        },
    )
    assert science_entry.status_code == 201, science_entry.text
    other_class_entry = client.post(
        "/api/v1/timetable",
        headers=context["headers"],
        json={
            "session_id": context["sessions"][1],
            "class_subject_id": context["second_class_assignment"],
        },
    )
    assert other_class_entry.status_code == 201, other_class_entry.text

    changed = client.patch(
        f"/api/v1/class-subjects/{context['second_class_assignment']}",
        headers=context["headers"],
        json={"teacher_id": context["second_teacher_id"]},
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["teacher_id"] == context["second_teacher_id"]

    validation = client.get("/api/v1/timetable/validation", headers=context["headers"])
    assert validation.status_code == 200, validation.text
    assert validation.json()["valid"] is False
    conflict = next(
        item
        for item in validation.json()["conflicts"]
        if item["conflict_type"] == "TEACHER_SESSION_CONFLICT"
    )
    assert conflict["session_id"] == context["sessions"][1]
    assert set(conflict["class_subject_ids"]) == {
        context["science_assignment"],
        context["second_class_assignment"],
    }
    assert conflict["teacher_ids"] == [context["second_teacher_id"]]


def test_generation_meets_required_sessions_and_two_per_day_cap_and_replaces_current(
    client: TestClient, seed_account
) -> None:
    context = seed_timetable_context(client, seed_account)
    preview = client.post(
        "/api/v1/timetable/generate",
        headers=context["headers"],
        json={"commit": False},
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["valid"] is True
    mathematics = [
        entry
        for entry in body["entries"]
        if entry["class_subject_id"] == context["mathematics_assignment"]
    ]
    assert len(mathematics) == 3
    session_to_day = {
        context["sessions"][0]: "SUNDAY",
        context["sessions"][1]: "SUNDAY",
        context["sessions"][2]: "MONDAY",
        context["sessions"][3]: "MONDAY",
        context["sessions"][4]: "TUESDAY",
    }
    daily_counts = Counter(session_to_day[entry["session_id"]] for entry in mathematics)
    assert max(daily_counts.values()) <= 2

    committed = client.post(
        "/api/v1/timetable/generate",
        headers=context["headers"],
        json={"commit": True},
    )
    assert committed.status_code == 200, committed.text
    assert committed.json()["valid"] is True
    current = client.get("/api/v1/timetable", headers=context["headers"])
    assert current.status_code == 200
    assert len(current.json()["items"]) == len(committed.json()["entries"])


def test_generation_returns_conflict_when_daily_cap_makes_required_total_impossible(
    client: TestClient, seed_account
) -> None:
    context = seed_timetable_context(client, seed_account)
    restricted = client.put(
        f"/api/v1/teachers/{context['first_teacher_id']}/availability",
        headers=context["headers"],
        json={"session_ids": context["sessions"][:2]},
    )
    assert restricted.status_code == 200
    generated = client.post(
        "/api/v1/timetable/generate",
        headers=context["headers"],
        json={"commit": True},
    )
    assert generated.status_code == 200, generated.text
    assert generated.json()["valid"] is False
    assert generated.json()["entries"] == []
    assert "two-per-day cap" in generated.json()["conflicts"][0]
    assert client.get("/api/v1/timetable", headers=context["headers"]).json()["items"] == []
