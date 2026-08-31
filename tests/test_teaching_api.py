"""Milestone 4 subject, assignment, slot, and availability tests."""

from fastapi.testclient import TestClient

from tests.test_people_academic_api import (
    add_user_to_existing_role,
    create_academic_year,
    create_class,
    create_teacher,
    login_headers,
)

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


def create_subject(
    client: TestClient,
    headers: dict[str, str],
    *,
    grade_level: int = 7,
    name: str = "Mathematics",
) -> int:
    response = client.post(
        "/api/v1/subjects",
        headers=headers,
        json={
            "grade_level": grade_level,
            "name": name,
            "total_grade": 100,
            "number_of_sessions": 5,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["subject_id"]


def create_day(client: TestClient, headers: dict[str, str], day: str = "SUNDAY") -> int:
    response = client.post("/api/v1/days", headers=headers, json={"day": day})
    assert response.status_code == 201, response.text
    return response.json()["day_id"]


def create_session(
    client: TestClient,
    headers: dict[str, str],
    day_id: int,
    start_time: str = "08:00:00",
    end_time: str = "08:45:00",
) -> int:
    response = client.post(
        "/api/v1/sessions",
        headers=headers,
        json={"day_id": day_id, "start_time": start_time, "end_time": end_time},
    )
    assert response.status_code == 201, response.text
    return response.json()["session_id"]


def test_subject_uniqueness_soft_delete_restore_and_assignment_grade_guards(
    client: TestClient,
    seed_account,
) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    headers = login_headers(client, admin)
    subject_id = create_subject(client, headers)

    duplicate = client.post(
        "/api/v1/subjects",
        headers=headers,
        json={
            "grade_level": 7,
            "name": "Mathematics",
            "total_grade": 100,
            "number_of_sessions": 5,
        },
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "SUBJECT_NAME_CONFLICT"
    assert create_subject(client, headers, grade_level=8) > 0

    teacher_user = seed_account(email="teacher@example.com", role_name="Teacher")
    teacher_id = create_teacher(client, headers, teacher_user.user_id)
    year_id = create_academic_year(client, headers, "2026/2027", "2026-09-01", "2027-06-30")
    class_id = create_class(client, headers, year_id, teacher_id, "7A")
    assigned = client.post(
        "/api/v1/class-subjects",
        headers=headers,
        json={"class_id": class_id, "subject_id": subject_id, "teacher_id": teacher_id},
    )
    assert assigned.status_code == 201, assigned.text

    subject_level_change = client.patch(
        f"/api/v1/subjects/{subject_id}", headers=headers, json={"grade_level": 8}
    )
    assert subject_level_change.status_code == 409
    assert subject_level_change.json()["code"] == "SUBJECT_GRADE_LEVEL_IN_USE"

    class_level_change = client.patch(
        f"/api/v1/classes/{class_id}", headers=headers, json={"grade_level": 8}
    )
    assert class_level_change.status_code == 409
    assert class_level_change.json()["code"] == "CLASS_GRADE_LEVEL_IN_USE"

    deleted = client.delete(f"/api/v1/subjects/{subject_id}", headers=headers)
    assert deleted.status_code == 204
    hidden = client.get(f"/api/v1/subjects/{subject_id}", headers=headers)
    assert hidden.status_code == 404
    inactive_reference = client.post(
        "/api/v1/class-subjects",
        headers=headers,
        json={"class_id": class_id, "subject_id": subject_id, "teacher_id": teacher_id},
    )
    assert inactive_reference.status_code == 404

    restored = client.post(f"/api/v1/subjects/{subject_id}/restore", headers=headers)
    assert restored.status_code == 200
    assert restored.json()["deleted_at"] is None


def test_subject_and_class_list_grade_filters_are_paginated(
    client: TestClient,
    seed_account,
) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    headers = login_headers(client, admin)
    create_subject(client, headers, grade_level=7, name="Mathematics")
    create_subject(client, headers, grade_level=7, name="Science")
    create_subject(client, headers, grade_level=8, name="Mathematics")

    first_subject_page = client.get(
        "/api/v1/subjects",
        headers=headers,
        params={"grade_level": 7, "page": 1, "page_size": 1},
    )
    assert first_subject_page.status_code == 200
    assert first_subject_page.json()["meta"] == {
        "page": 1,
        "page_size": 1,
        "total_items": 2,
        "total_pages": 2,
    }
    second_subject_page = client.get(
        "/api/v1/subjects",
        headers=headers,
        params={"grade_level": 7, "page": 2, "page_size": 1},
    )
    assert second_subject_page.status_code == 200
    assert (
        second_subject_page.json()["items"][0]["subject_id"]
        != first_subject_page.json()["items"][0]["subject_id"]
    )

    teacher_user = seed_account(email="teacher@example.com", role_name="Teacher")
    teacher_id = create_teacher(client, headers, teacher_user.user_id)
    year_id = create_academic_year(client, headers, "2026/2027", "2026-09-01", "2027-06-30")
    create_class(client, headers, year_id, teacher_id, "7A")
    grade_eight_class = client.post(
        "/api/v1/classes",
        headers=headers,
        json={
            "academic_year_id": year_id,
            "supervisor_id": teacher_id,
            "name": "8A",
            "grade_level": 8,
        },
    )
    assert grade_eight_class.status_code == 201, grade_eight_class.text

    filtered_classes = client.get(
        "/api/v1/classes",
        headers=headers,
        params={"grade_level": 8, "search": "8a", "page_size": 1},
    )
    assert filtered_classes.status_code == 200
    assert filtered_classes.json()["meta"]["total_items"] == 1
    assert [row["name"] for row in filtered_classes.json()["items"]] == ["8A"]


def test_class_subject_rejects_mismatches_and_duplicate_assignments(
    client: TestClient,
    seed_account,
) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    headers = login_headers(client, admin)
    teacher_user = seed_account(email="teacher@example.com", role_name="Teacher")
    teacher_id = create_teacher(client, headers, teacher_user.user_id)
    year_id = create_academic_year(client, headers, "2026/2027", "2026-09-01", "2027-06-30")
    class_id = create_class(client, headers, year_id, teacher_id, "7A")
    wrong_subject_id = create_subject(client, headers, grade_level=8, name="Science")

    mismatch = client.post(
        "/api/v1/class-subjects",
        headers=headers,
        json={"class_id": class_id, "subject_id": wrong_subject_id, "teacher_id": teacher_id},
    )
    assert mismatch.status_code == 409
    assert mismatch.json()["code"] == "CLASS_SUBJECT_GRADE_LEVEL_MISMATCH"

    subject_id = create_subject(client, headers, name="Science")
    created = client.post(
        "/api/v1/class-subjects",
        headers=headers,
        json={"class_id": class_id, "subject_id": subject_id, "teacher_id": teacher_id},
    )
    assert created.status_code == 201
    duplicate = client.post(
        "/api/v1/class-subjects",
        headers=headers,
        json={"class_id": class_id, "subject_id": subject_id, "teacher_id": teacher_id},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "CLASS_SUBJECT_CONFLICT"


def test_sessions_reject_overlap_and_allow_adjacent_slots(
    client: TestClient,
    seed_account,
) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    headers = login_headers(client, admin)
    day_id = create_day(client, headers)
    first_id = create_session(client, headers, day_id)
    assert first_id > 0
    assert create_session(client, headers, day_id, "08:45:00", "09:30:00") > 0

    overlap = client.post(
        "/api/v1/sessions",
        headers=headers,
        json={"day_id": day_id, "start_time": "08:30:00", "end_time": "09:15:00"},
    )
    assert overlap.status_code == 409
    assert overlap.json()["code"] == "SESSION_OVERLAP"

    invalid_order = client.post(
        "/api/v1/sessions",
        headers=headers,
        json={"day_id": day_id, "start_time": "10:00:00", "end_time": "09:15:00"},
    )
    assert invalid_order.status_code == 422

    update_overlap = client.patch(
        f"/api/v1/sessions/{first_id}",
        headers=headers,
        json={"end_time": "09:00:00"},
    )
    assert update_overlap.status_code == 409
    assert update_overlap.json()["code"] == "SESSION_OVERLAP"


def test_teacher_availability_replaces_atomically_and_enforces_self_scope(
    client: TestClient,
    seed_account,
) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    admin_headers = login_headers(client, admin)
    first_teacher_user = seed_account(
        email="teacher-one@example.com",
        role_name="Teacher",
        permissions=("timetable.read", "timetable.manage"),
    )
    second_teacher_user = add_user_to_existing_role("teacher-two@example.com", "Teacher")
    first_teacher_id = create_teacher(client, admin_headers, first_teacher_user.user_id)
    second_teacher_id = create_teacher(client, admin_headers, second_teacher_user.user_id)
    day_id = create_day(client, admin_headers)
    first_session_id = create_session(client, admin_headers, day_id)
    second_session_id = create_session(client, admin_headers, day_id, "08:45:00", "09:30:00")
    teacher_headers = login_headers(client, first_teacher_user)

    own_empty = client.get("/api/v1/teachers/me/availability", headers=teacher_headers)
    assert own_empty.status_code == 200, own_empty.text
    assert own_empty.json() == []

    saved = client.put(
        f"/api/v1/teachers/{first_teacher_id}/availability",
        headers=teacher_headers,
        json={"session_ids": [first_session_id, second_session_id]},
    )
    assert saved.status_code == 200, saved.text
    assert {row["session_id"] for row in saved.json()} == {first_session_id, second_session_id}

    own_saved = client.put(
        "/api/v1/teachers/me/availability",
        headers=teacher_headers,
        json={"session_ids": [first_session_id]},
    )
    assert own_saved.status_code == 200, own_saved.text
    assert [row["session_id"] for row in own_saved.json()] == [first_session_id]

    replacement = client.put(
        f"/api/v1/teachers/{first_teacher_id}/availability",
        headers=teacher_headers,
        json={"session_ids": [second_session_id]},
    )
    assert replacement.status_code == 200
    assert [row["session_id"] for row in replacement.json()] == [second_session_id]

    other_teacher = client.put(
        f"/api/v1/teachers/{second_teacher_id}/availability",
        headers=teacher_headers,
        json={"session_ids": [first_session_id]},
    )
    assert other_teacher.status_code == 403

    other_teacher_availability = client.get(
        f"/api/v1/teachers/{second_teacher_id}/availability",
        headers=teacher_headers,
    )
    assert other_teacher_availability.status_code == 403

    unknown_session = client.put(
        f"/api/v1/teachers/{first_teacher_id}/availability",
        headers=teacher_headers,
        json={"session_ids": [99999]},
    )
    assert unknown_session.status_code == 404
    retained = client.get(
        f"/api/v1/teachers/{first_teacher_id}/availability",
        headers=teacher_headers,
    )
    assert retained.status_code == 200
    assert [row["session_id"] for row in retained.json()] == [second_session_id]

    admin_override = client.put(
        f"/api/v1/teachers/{second_teacher_id}/availability",
        headers=admin_headers,
        json={"session_ids": [first_session_id]},
    )
    assert admin_override.status_code == 200


def test_teacher_availability_can_be_filtered_by_day(
    client: TestClient,
    seed_account,
) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    admin_headers = login_headers(client, admin)
    teacher_user = seed_account(
        email="teacher@example.com",
        role_name="Teacher",
        permissions=("timetable.read", "timetable.manage"),
    )
    teacher_id = create_teacher(client, admin_headers, teacher_user.user_id)
    sunday_id = create_day(client, admin_headers, "SUNDAY")
    monday_id = create_day(client, admin_headers, "MONDAY")
    sunday_session_id = create_session(client, admin_headers, sunday_id)
    monday_session_id = create_session(client, admin_headers, monday_id)
    teacher_headers = login_headers(client, teacher_user)

    saved = client.put(
        "/api/v1/teachers/me/availability",
        headers=teacher_headers,
        json={"session_ids": [sunday_session_id, monday_session_id]},
    )
    assert saved.status_code == 200, saved.text

    own_filtered = client.get(
        "/api/v1/teachers/me/availability",
        headers=teacher_headers,
        params={"day_id": monday_id},
    )
    assert own_filtered.status_code == 200, own_filtered.text
    assert [row["session_id"] for row in own_filtered.json()] == [monday_session_id]

    filtered = client.get(
        f"/api/v1/teachers/{teacher_id}/availability",
        headers=admin_headers,
        params={"day_id": sunday_id},
    )
    assert filtered.status_code == 200, filtered.text
    assert [row["session_id"] for row in filtered.json()] == [sunday_session_id]

    invalid_day = client.get(
        f"/api/v1/teachers/{teacher_id}/availability",
        headers=admin_headers,
        params={"day_id": 0},
    )
    assert invalid_day.status_code == 422
