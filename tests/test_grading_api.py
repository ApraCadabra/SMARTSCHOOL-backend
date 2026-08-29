"""Milestone 7 grading, student-result, and exam business-rule tests."""

from fastapi.testclient import TestClient

from tests.test_homework_api import create_student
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
    "enrollments.read",
    "enrollments.manage",
    "subjects.read",
    "subjects.manage",
    "grades.read",
    "grades.manage",
    "student_grades.read",
    "student_grades.manage",
    "exams.read",
    "exams.manage",
)


def seed_grading_context(client: TestClient, seed_account) -> dict[str, object]:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    admin_headers = login_headers(client, admin)
    assigned_user = seed_account(
        email="assigned-grading-teacher@example.com",
        role_name="Teacher",
        permissions=("student_grades.read", "student_grades.manage", "reports.read"),
    )
    other_user = add_user_to_existing_role("other-grading-teacher@example.com", "Teacher")
    guardian_user = seed_account(
        email="grading-guardian@example.com",
        role_name="Guardian",
        permissions=("reports.read",),
    )
    other_guardian_user = add_user_to_existing_role(
        "other-grading-guardian@example.com", "Guardian"
    )
    teacher_id = create_teacher(client, admin_headers, assigned_user.user_id)
    other_teacher_id = create_teacher(client, admin_headers, other_user.user_id)
    guardian_id = create_guardian(client, admin_headers, guardian_user.user_id)
    other_guardian_id = create_guardian(client, admin_headers, other_guardian_user.user_id)
    year_id = create_academic_year(client, admin_headers, "2026/2027", "2026-09-01", "2027-06-30")
    class_id = create_class(client, admin_headers, year_id, teacher_id, "7A")
    other_class_id = create_class(client, admin_headers, year_id, other_teacher_id, "7B")
    subject_id = create_subject(client, admin_headers, name="Mathematics")
    assigned = client.post(
        "/api/v1/class-subjects",
        headers=admin_headers,
        json={"class_id": class_id, "subject_id": subject_id, "teacher_id": teacher_id},
    )
    assert assigned.status_code == 201, assigned.text
    student_id = create_student(client, admin_headers, guardian_id, class_id, "Student One")
    other_student_id = create_student(
        client, admin_headers, other_guardian_id, other_class_id, "Student Two"
    )
    return {
        "admin_headers": admin_headers,
        "teacher_headers": login_headers(client, assigned_user),
        "other_teacher_headers": login_headers(client, other_user),
        "year_id": year_id,
        "subject_id": subject_id,
        "student_id": student_id,
        "other_student_id": other_student_id,
        "guardian_id": guardian_id,
        "guardian_headers": login_headers(client, guardian_user),
        "other_guardian_headers": login_headers(client, other_guardian_user),
    }


def create_grade(
    client: TestClient, headers: dict[str, str], subject_id: int, value: int = 50
) -> int:
    response = client.post(
        "/api/v1/grades",
        headers=headers,
        json={"subject_id": subject_id, "name": "Exam", "value": value},
    )
    assert response.status_code == 201, response.text
    return response.json()["grade_id"]


def test_grade_total_and_existing_student_value_constraints(
    client: TestClient, seed_account
) -> None:
    context = seed_grading_context(client, seed_account)
    grade_id = create_grade(client, context["admin_headers"], context["subject_id"])
    second = client.post(
        "/api/v1/grades",
        headers=context["admin_headers"],
        json={"subject_id": context["subject_id"], "name": "Quiz", "value": 40},
    )
    assert second.status_code == 201
    excessive = client.post(
        "/api/v1/grades",
        headers=context["admin_headers"],
        json={"subject_id": context["subject_id"], "name": "Activity", "value": 20},
    )
    assert excessive.status_code == 409
    assert excessive.json()["code"] == "GRADE_TOTAL_EXCEEDED"

    saved = client.post(
        "/api/v1/student-grades",
        headers=context["teacher_headers"],
        json={
            "grade_id": grade_id,
            "student_id": context["student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 45,
        },
    )
    assert saved.status_code == 201, saved.text
    lower_maximum = client.patch(
        f"/api/v1/grades/{grade_id}", headers=context["admin_headers"], json={"value": 40}
    )
    assert lower_maximum.status_code == 409
    assert lower_maximum.json()["code"] == "GRADE_VALUE_IN_USE"


def test_grade_list_search_filters_by_name(client: TestClient, seed_account) -> None:
    context = seed_grading_context(client, seed_account)
    create_grade(client, context["admin_headers"], context["subject_id"], value=50)
    second_subject_id = create_subject(client, context["admin_headers"], name="Science")
    create_grade(client, context["admin_headers"], second_subject_id, value=50)
    quiz = client.post(
        "/api/v1/grades",
        headers=context["admin_headers"],
        json={"subject_id": second_subject_id, "name": "Quiz", "value": 30},
    )
    assert quiz.status_code == 201, quiz.text

    matched = client.get(
        "/api/v1/grades", headers=context["admin_headers"], params={"search": "quiz"}
    )
    assert matched.status_code == 200
    assert [g["name"] for g in matched.json()["items"]] == ["Quiz"]

    unmatched = client.get(
        "/api/v1/grades",
        headers=context["admin_headers"],
        params={"search": "does-not-exist"},
    )
    assert unmatched.status_code == 200
    assert unmatched.json()["items"] == []


def test_student_grade_enrollment_value_and_teacher_row_rules(
    client: TestClient, seed_account
) -> None:
    context = seed_grading_context(client, seed_account)
    grade_id = create_grade(client, context["admin_headers"], context["subject_id"])
    too_high = client.post(
        "/api/v1/student-grades",
        headers=context["teacher_headers"],
        json={
            "grade_id": grade_id,
            "student_id": context["student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 51,
        },
    )
    assert too_high.status_code == 409
    assert too_high.json()["code"] == "STUDENT_GRADE_VALUE_EXCEEDED"

    unenrolled_student = client.post(
        "/api/v1/students",
        headers=context["admin_headers"],
        json={
            "guardian_id": context["guardian_id"],
            "name": "No Enrollment",
            "gender": "FEMALE",
            "date_of_birth": "2014-03-01",
        },
    )
    assert unenrolled_student.status_code == 201
    missing_enrollment = client.post(
        "/api/v1/student-grades",
        headers=context["admin_headers"],
        json={
            "grade_id": grade_id,
            "student_id": unenrolled_student.json()["student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 20,
        },
    )
    assert missing_enrollment.status_code == 409
    assert missing_enrollment.json()["code"] == "STUDENT_ENROLLMENT_REQUIRED"

    unrelated = client.post(
        "/api/v1/student-grades",
        headers=context["teacher_headers"],
        json={
            "grade_id": grade_id,
            "student_id": context["other_student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 20,
        },
    )
    assert unrelated.status_code == 403

    saved = client.post(
        "/api/v1/student-grades",
        headers=context["teacher_headers"],
        json={
            "grade_id": grade_id,
            "student_id": context["student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 20,
        },
    )
    assert saved.status_code == 201, saved.text
    duplicate = client.post(
        "/api/v1/student-grades",
        headers=context["teacher_headers"],
        json={
            "grade_id": grade_id,
            "student_id": context["student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 30,
        },
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "STUDENT_GRADE_CONFLICT"


def test_exam_date_and_student_grade_restore_validation(client: TestClient, seed_account) -> None:
    context = seed_grading_context(client, seed_account)
    grade_id = create_grade(client, context["admin_headers"], context["subject_id"])
    outside_year = client.post(
        "/api/v1/exams",
        headers=context["admin_headers"],
        json={
            "grade_id": grade_id,
            "academic_year_id": context["year_id"],
            "semester": 1,
            "date": "2028-01-01",
        },
    )
    assert outside_year.status_code == 409
    assert outside_year.json()["code"] == "EXAM_DATE_OUTSIDE_ACADEMIC_YEAR"

    created = client.post(
        "/api/v1/student-grades",
        headers=context["teacher_headers"],
        json={
            "grade_id": grade_id,
            "student_id": context["student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 20,
        },
    )
    assert created.status_code == 201
    student_grade_id = created.json()["student_grade_id"]
    assert (
        client.delete(
            f"/api/v1/student-grades/{student_grade_id}", headers=context["teacher_headers"]
        ).status_code
        == 204
    )
    replacement = client.post(
        "/api/v1/student-grades",
        headers=context["teacher_headers"],
        json={
            "grade_id": grade_id,
            "student_id": context["student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 25,
        },
    )
    assert replacement.status_code == 201
    restored = client.post(
        f"/api/v1/student-grades/{student_grade_id}/restore", headers=context["teacher_headers"]
    )
    assert restored.status_code == 409
    assert restored.json()["code"] == "STUDENT_GRADE_CONFLICT"
