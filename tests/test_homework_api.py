"""Milestone 6 homework and eager student-homework business-rule tests."""

from fastapi.testclient import TestClient

from tests.test_people_academic_api import (
    add_user_to_existing_role,
    create_academic_year,
    create_class,
    create_guardian,
    create_teacher,
    login_headers,
)
from tests.test_teaching_api import create_subject

ADMIN_PERMISSIONS = (
    "teachers.read",
    "teachers.manage",
    "guardians.read",
    "guardians.manage",
    "students.read",
    "students.manage",
    "academic_years.read",
    "academic_years.manage",
    "classes.read",
    "classes.manage",
    "subjects.read",
    "subjects.manage",
    "enrollments.read",
    "enrollments.manage",
    "homework.read",
    "homework.manage",
    "attachments.read",
    "attachments.manage",
)

PDF_BYTES = b"%PDF-1.7\nstudent homework"


def create_student(
    client: TestClient,
    headers: dict[str, str],
    guardian_id: int,
    class_id: int,
    name: str,
) -> int:
    response = client.post(
        "/api/v1/students",
        headers=headers,
        json={
            "guardian_id": guardian_id,
            "name": name,
            "gender": "FEMALE",
            "date_of_birth": "2014-01-01",
            "initial_class_id": class_id,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["student_id"]


def seed_homework_context(client: TestClient, seed_account) -> dict[str, object]:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    admin_headers = login_headers(client, admin)
    teacher_user = seed_account(
        email="assigned-teacher@example.com",
        role_name="Teacher",
        permissions=(
            "homework.read",
            "homework.manage",
            "attachments.read",
            "attachments.manage",
        ),
    )
    other_teacher_user = add_user_to_existing_role("other-teacher@example.com", "Teacher")
    guardian_user = seed_account(
        email="guardian@example.com",
        role_name="Guardian",
        permissions=("homework.read", "attachments.read"),
    )
    other_guardian_user = add_user_to_existing_role("other-guardian@example.com", "Guardian")
    teacher_id = create_teacher(client, admin_headers, teacher_user.user_id)
    other_teacher_id = create_teacher(client, admin_headers, other_teacher_user.user_id)
    guardian_id = create_guardian(client, admin_headers, guardian_user.user_id)
    other_guardian_id = create_guardian(client, admin_headers, other_guardian_user.user_id)
    year_id = create_academic_year(client, admin_headers, "2026/2027", "2026-09-01", "2027-06-30")
    class_id = create_class(client, admin_headers, year_id, teacher_id, "7A")
    other_class_id = create_class(client, admin_headers, year_id, other_teacher_id, "7B")
    subject_id = create_subject(client, admin_headers, name="Mathematics")
    class_subject_response = client.post(
        "/api/v1/class-subjects",
        headers=admin_headers,
        json={"class_id": class_id, "subject_id": subject_id, "teacher_id": teacher_id},
    )
    assert class_subject_response.status_code == 201, class_subject_response.text
    class_subject_id = class_subject_response.json()["class_subject_id"]
    student_id = create_student(client, admin_headers, guardian_id, class_id, "Student One")
    other_student_id = create_student(
        client,
        admin_headers,
        other_guardian_id,
        other_class_id,
        "Student Two",
    )
    return {
        "admin_headers": admin_headers,
        "teacher_headers": login_headers(client, teacher_user),
        "other_teacher_headers": login_headers(client, other_teacher_user),
        "guardian_headers": login_headers(client, guardian_user),
        "class_subject_id": class_subject_id,
        "student_id": student_id,
        "other_student_id": other_student_id,
    }


def create_homework(client: TestClient, headers: dict[str, str], class_subject_id: int) -> int:
    response = client.post(
        "/api/v1/homework",
        headers=headers,
        json={
            "class_subject_id": class_subject_id,
            "details": "Complete exercises 1 through 10.",
            "semester": 1,
            "date": "2026-10-01",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["homework_id"]


def test_homework_eagerly_creates_completion_rows_and_enforces_teacher_scope(
    client: TestClient,
    seed_account,
) -> None:
    context = seed_homework_context(client, seed_account)
    homework_id = create_homework(
        client,
        context["teacher_headers"],
        context["class_subject_id"],
    )

    completions = client.get(
        f"/api/v1/homework/{homework_id}/students",
        headers=context["teacher_headers"],
    )
    assert completions.status_code == 200, completions.text
    payload = completions.json()
    assert payload["meta"] == {
        "page": 1,
        "page_size": 50,
        "total_items": 1,
        "total_pages": 1,
    }
    assert payload["items"] == [
        {
            "student_homework_id": payload["items"][0]["student_homework_id"],
            "homework_id": homework_id,
            "student_id": context["student_id"],
            "is_completed": False,
        }
    ]
    assert payload["items"][0]["student_homework_id"] > 0

    uploaded = client.post(
        "/api/v1/attachments",
        headers=context["teacher_headers"],
        data={
            "table_name": "student_homeworks",
            "foreign_key_id": str(payload["items"][0]["student_homework_id"]),
        },
        files={"file": ("submission.pdf", PDF_BYTES, "application/pdf")},
    )
    assert uploaded.status_code == 201, uploaded.text
    downloaded = client.get(
        f"/api/v1/attachments/{uploaded.json()['attachment_id']}/content",
        headers=context["guardian_headers"],
    )
    assert downloaded.status_code == 200
    assert downloaded.content == PDF_BYTES
    unrelated_teacher = client.get(
        f"/api/v1/attachments/{uploaded.json()['attachment_id']}",
        headers=context["other_teacher_headers"],
    )
    assert unrelated_teacher.status_code == 403

    unrelated_assignment = client.post(
        "/api/v1/homework",
        headers=context["other_teacher_headers"],
        json={
            "class_subject_id": context["class_subject_id"],
            "details": "Unauthorized assignment",
            "semester": 1,
            "date": "2026-10-01",
        },
    )
    assert unrelated_assignment.status_code == 403

    out_of_year = client.post(
        "/api/v1/homework",
        headers=context["teacher_headers"],
        json={
            "class_subject_id": context["class_subject_id"],
            "details": "Wrong date",
            "semester": 1,
            "date": "2028-10-01",
        },
    )
    assert out_of_year.status_code == 409
    assert out_of_year.json()["code"] == "HOMEWORK_DATE_OUTSIDE_ACADEMIC_YEAR"


def test_completion_update_requires_enrollment_and_guardian_is_row_scoped(
    client: TestClient,
    seed_account,
) -> None:
    context = seed_homework_context(client, seed_account)
    homework_id = create_homework(
        client,
        context["teacher_headers"],
        context["class_subject_id"],
    )

    completed = client.patch(
        f"/api/v1/student-homework/{homework_id}/{context['student_id']}",
        headers=context["teacher_headers"],
        json={"is_completed": True},
    )
    assert completed.status_code == 200, completed.text
    assert completed.json()["is_completed"] is True

    guardian_view = client.get(
        f"/api/v1/student-homework/{homework_id}/{context['student_id']}",
        headers=context["guardian_headers"],
    )
    assert guardian_view.status_code == 200
    guardian_list = client.get("/api/v1/homework", headers=context["guardian_headers"])
    assert guardian_list.status_code == 200, guardian_list.text
    assert [row["homework_id"] for row in guardian_list.json()["items"]] == [homework_id]
    other_student = client.get(
        f"/api/v1/student-homework/{homework_id}/{context['other_student_id']}",
        headers=context["guardian_headers"],
    )
    assert other_student.status_code == 404

    unenrolled_update = client.patch(
        f"/api/v1/student-homework/{homework_id}/{context['other_student_id']}",
        headers=context["teacher_headers"],
        json={"is_completed": True},
    )
    assert unenrolled_update.status_code == 409
    assert unenrolled_update.json()["code"] == "STUDENT_HOMEWORK_ENROLLMENT_REQUIRED"


def test_homework_soft_deletion_restoration_and_historical_dependencies(
    client: TestClient,
    seed_account,
) -> None:
    context = seed_homework_context(client, seed_account)
    homework_id = create_homework(
        client,
        context["teacher_headers"],
        context["class_subject_id"],
    )

    deleted = client.delete(f"/api/v1/homework/{homework_id}", headers=context["teacher_headers"])
    assert deleted.status_code == 204
    hidden = client.get(f"/api/v1/homework/{homework_id}", headers=context["teacher_headers"])
    assert hidden.status_code == 404

    blocked_assignment_delete = client.delete(
        f"/api/v1/class-subjects/{context['class_subject_id']}",
        headers=context["admin_headers"],
    )
    assert blocked_assignment_delete.status_code == 409
    assert blocked_assignment_delete.json()["code"] == "CLASS_SUBJECT_HOMEWORK_IN_USE"

    restored = client.post(
        f"/api/v1/homework/{homework_id}/restore",
        headers=context["teacher_headers"],
    )
    assert restored.status_code == 200
    assert restored.json()["deleted_at"] is None

    enrollments = client.get(
        f"/api/v1/students/{context['student_id']}/enrollments",
        headers=context["admin_headers"],
    )
    enrollment_id = enrollments.json()[0]["enrollment_id"]
    blocked_enrollment_delete = client.delete(
        f"/api/v1/enrollments/{enrollment_id}",
        headers=context["admin_headers"],
    )
    assert blocked_enrollment_delete.status_code == 409
    assert blocked_enrollment_delete.json()["code"] == "ENROLLMENT_HOMEWORK_IN_USE"
