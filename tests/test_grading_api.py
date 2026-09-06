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
    "attachments.read",
    "attachments.manage",
)

PDF_BYTES = b"%PDF-1.7\nguardian restrictions"


def seed_grading_context(client: TestClient, seed_account) -> dict[str, object]:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    admin_headers = login_headers(client, admin)
    assigned_user = seed_account(
        email="assigned-grading-teacher@example.com",
        role_name="Teacher",
        permissions=("grades.read", "student_grades.read", "student_grades.manage", "reports.read"),
    )
    other_user = add_user_to_existing_role("other-grading-teacher@example.com", "Teacher")
    guardian_user = seed_account(
        email="grading-guardian@example.com",
        role_name="Guardian",
        permissions=("reports.read", "student_grades.read", "exams.read", "attachments.read"),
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
        "class_id": class_id,
        "other_class_id": other_class_id,
        "other_teacher_id": other_teacher_id,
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


def test_teacher_grade_reads_are_limited_to_assigned_subjects_and_students(
    client: TestClient, seed_account
) -> None:
    context = seed_grading_context(client, seed_account)
    assigned_grade_id = create_grade(
        client, context["admin_headers"], context["subject_id"]
    )
    other_subject_id = create_subject(client, context["admin_headers"], name="Science")
    other_assignment = client.post(
        "/api/v1/class-subjects",
        headers=context["admin_headers"],
        json={
            "class_id": context["other_class_id"],
            "subject_id": other_subject_id,
            "teacher_id": context["other_teacher_id"],
        },
    )
    assert other_assignment.status_code == 201, other_assignment.text
    other_grade_id = create_grade(
        client, context["admin_headers"], other_subject_id
    )

    assigned_student_grade = client.post(
        "/api/v1/student-grades",
        headers=context["admin_headers"],
        json={
            "grade_id": assigned_grade_id,
            "student_id": context["student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 40,
        },
    )
    assert assigned_student_grade.status_code == 201, assigned_student_grade.text
    other_student_grade = client.post(
        "/api/v1/student-grades",
        headers=context["admin_headers"],
        json={
            "grade_id": other_grade_id,
            "student_id": context["other_student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 40,
        },
    )
    assert other_student_grade.status_code == 201, other_student_grade.text

    grades = client.get("/api/v1/grades", headers=context["teacher_headers"])
    assert grades.status_code == 200, grades.text
    assert [item["grade_id"] for item in grades.json()["items"]] == [assigned_grade_id]

    hidden_grade = client.get(
        f"/api/v1/grades/{other_grade_id}", headers=context["teacher_headers"]
    )
    assert hidden_grade.status_code == 403

    student_grades = client.get(
        "/api/v1/student-grades", headers=context["teacher_headers"]
    )
    assert student_grades.status_code == 200, student_grades.text
    assert [item["student_grade_id"] for item in student_grades.json()["items"]] == [
        assigned_student_grade.json()["student_grade_id"]
    ]

    hidden_student_grade = client.get(
        f"/api/v1/student-grades/{other_student_grade.json()['student_grade_id']}",
        headers=context["teacher_headers"],
    )
    assert hidden_student_grade.status_code == 403


def test_grade_and_student_grade_filters_by_grade_level_and_class(
    client: TestClient, seed_account
) -> None:
    context = seed_grading_context(client, seed_account)
    grade_id = create_grade(client, context["admin_headers"], context["subject_id"])
    grade_eight_subject_id = create_subject(
        client, context["admin_headers"], grade_level=8, name="Science"
    )
    grade_eight_id = create_grade(client, context["admin_headers"], grade_eight_subject_id)

    seventh_grade_components = client.get(
        "/api/v1/grades", headers=context["admin_headers"], params={"grade_level": 7}
    )
    assert seventh_grade_components.status_code == 200
    assert [item["grade_id"] for item in seventh_grade_components.json()["items"]] == [grade_id]

    eighth_grade_components = client.get(
        "/api/v1/grades", headers=context["admin_headers"], params={"grade_level": 8}
    )
    assert eighth_grade_components.status_code == 200
    assert [item["grade_id"] for item in eighth_grade_components.json()["items"]] == [
        grade_eight_id
    ]

    subject_grade_components = client.get(
        "/api/v1/grades",
        headers=context["admin_headers"],
        params={"subject_id": grade_eight_subject_id},
    )
    assert subject_grade_components.status_code == 200
    assert [item["grade_id"] for item in subject_grade_components.json()["items"]] == [
        grade_eight_id
    ]

    saved = client.post(
        "/api/v1/student-grades",
        headers=context["admin_headers"],
        json={
            "grade_id": grade_id,
            "student_id": context["student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 40,
        },
    )
    assert saved.status_code == 201, saved.text
    student_grade_id = saved.json()["student_grade_id"]

    matching_entries = client.get(
        "/api/v1/student-grades",
        headers=context["admin_headers"],
        params={"grade_level": 7, "class_id": context["class_id"]},
    )
    assert matching_entries.status_code == 200
    assert [item["student_grade_id"] for item in matching_entries.json()["items"]] == [
        student_grade_id
    ]

    subject_entries = client.get(
        "/api/v1/student-grades",
        headers=context["admin_headers"],
        params={"subject_id": context["subject_id"]},
    )
    assert subject_entries.status_code == 200
    assert [item["student_grade_id"] for item in subject_entries.json()["items"]] == [
        student_grade_id
    ]

    nonmatching_class = client.get(
        "/api/v1/student-grades",
        headers=context["admin_headers"],
        params={"class_id": context["other_class_id"]},
    )
    assert nonmatching_class.status_code == 200
    assert nonmatching_class.json()["items"] == []

    grade_seven_exam = client.post(
        "/api/v1/exams",
        headers=context["admin_headers"],
        json={
            "grade_id": grade_id,
            "academic_year_id": context["year_id"],
            "semester": 1,
            "date": "2026-10-01",
        },
    )
    assert grade_seven_exam.status_code == 201, grade_seven_exam.text
    grade_eight_exam = client.post(
        "/api/v1/exams",
        headers=context["admin_headers"],
        json={
            "grade_id": grade_eight_id,
            "academic_year_id": context["year_id"],
            "semester": 1,
            "date": "2026-10-02",
        },
    )
    assert grade_eight_exam.status_code == 201, grade_eight_exam.text

    grade_seven_exams = client.get(
        "/api/v1/exams", headers=context["admin_headers"], params={"grade_level": 7}
    )
    assert grade_seven_exams.status_code == 200
    assert [item["exam_id"] for item in grade_seven_exams.json()["items"]] == [
        grade_seven_exam.json()["exam_id"]
    ]

    class_exams = client.get(
        "/api/v1/exams",
        headers=context["admin_headers"],
        params={"class_id": context["class_id"]},
    )
    assert class_exams.status_code == 200
    assert [item["exam_id"] for item in class_exams.json()["items"]] == [
        grade_seven_exam.json()["exam_id"]
    ]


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


def test_guardian_grade_and_exam_scope_excludes_attachments(
    client: TestClient, seed_account
) -> None:
    context = seed_grading_context(client, seed_account)
    grade_id = create_grade(client, context["admin_headers"], context["subject_id"])
    related_exam = client.post(
        "/api/v1/exams",
        headers=context["admin_headers"],
        json={
            "grade_id": grade_id,
            "academic_year_id": context["year_id"],
            "semester": 1,
            "date": "2026-10-10",
        },
    )
    assert related_exam.status_code == 201, related_exam.text

    unrelated_subject_id = create_subject(
        client,
        context["admin_headers"],
        grade_level=8,
        name="Science",
    )
    unrelated_grade_id = create_grade(client, context["admin_headers"], unrelated_subject_id)
    unrelated_exam = client.post(
        "/api/v1/exams",
        headers=context["admin_headers"],
        json={
            "grade_id": unrelated_grade_id,
            "academic_year_id": context["year_id"],
            "semester": 1,
            "date": "2026-10-11",
        },
    )
    assert unrelated_exam.status_code == 201, unrelated_exam.text

    own_grade = client.post(
        "/api/v1/student-grades",
        headers=context["admin_headers"],
        json={
            "grade_id": grade_id,
            "student_id": context["student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 42,
        },
    )
    assert own_grade.status_code == 201, own_grade.text
    other_grade = client.post(
        "/api/v1/student-grades",
        headers=context["admin_headers"],
        json={
            "grade_id": grade_id,
            "student_id": context["other_student_id"],
            "academic_year_id": context["year_id"],
            "semester": 1,
            "value": 38,
        },
    )
    assert other_grade.status_code == 201, other_grade.text

    own_grade_attachment = client.post(
        "/api/v1/attachments",
        headers=context["admin_headers"],
        data={
            "table_name": "student_grades",
            "foreign_key_id": str(own_grade.json()["student_grade_id"]),
        },
        files={"file": ("grade.pdf", PDF_BYTES, "application/pdf")},
    )
    assert own_grade_attachment.status_code == 201, own_grade_attachment.text
    exam_attachment = client.post(
        "/api/v1/attachments",
        headers=context["admin_headers"],
        data={"table_name": "exams", "foreign_key_id": str(related_exam.json()["exam_id"])},
        files={"file": ("exam.pdf", PDF_BYTES, "application/pdf")},
    )
    assert exam_attachment.status_code == 201, exam_attachment.text

    guardian_grades = client.get("/api/v1/student-grades", headers=context["guardian_headers"])
    assert guardian_grades.status_code == 200, guardian_grades.text
    assert [row["student_grade_id"] for row in guardian_grades.json()["items"]] == [
        own_grade.json()["student_grade_id"]
    ]
    assert (
        client.get(
            f"/api/v1/student-grades/{other_grade.json()['student_grade_id']}",
            headers=context["guardian_headers"],
        ).status_code
        == 403
    )

    guardian_exams = client.get("/api/v1/exams", headers=context["guardian_headers"])
    assert guardian_exams.status_code == 200, guardian_exams.text
    assert [row["exam_id"] for row in guardian_exams.json()["items"]] == [
        related_exam.json()["exam_id"]
    ]
    assert (
        client.get(
            f"/api/v1/exams/{unrelated_exam.json()['exam_id']}",
            headers=context["guardian_headers"],
        ).status_code
        == 403
    )

    for attachment_id in (
        own_grade_attachment.json()["attachment_id"],
        exam_attachment.json()["attachment_id"],
    ):
        assert (
            client.get(
                f"/api/v1/attachments/{attachment_id}/content",
                headers=context["guardian_headers"],
            ).status_code
            == 403
        )
