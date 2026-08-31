"""Milestone 10 import, report, dashboard, and audit API tests."""

from decimal import Decimal

from fastapi.testclient import TestClient

from app.services.admin import AdminService
from tests.test_grading_api import create_grade, seed_grading_context
from tests.test_people_academic_api import (
    create_academic_year,
    create_class,
    create_guardian,
    create_teacher,
    login_headers,
)

ADMIN_PERMISSIONS = (
    "teachers.read",
    "teachers.manage",
    "guardians.read",
    "guardians.manage",
    "students.read",
    "students.manage",
    "students.verify",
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
    "imports.students",
    "reports.read",
    "audit_logs.read",
    "dashboard.read",
)


def test_report_font_selection_supports_english_and_arabic_subject_names() -> None:
    assert AdminService._font_and_display("Mathematics", "Arabic", "Latin") == (
        "Latin",
        "Mathematics",
    )
    arabic_font, arabic_name = AdminService._font_and_display("الرياضيات", "Arabic", "Latin")
    assert arabic_font == "Arabic"
    assert arabic_name


def test_report_decimal_formatting_uses_fixed_numbers() -> None:
    assert AdminService._format_decimal(Decimal("100")) == "100"
    assert AdminService._format_decimal(Decimal("45.50")) == "45.5"


def test_student_import_dry_run_commit_duplicate_review_and_audit(
    client: TestClient, seed_account
) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    headers = login_headers(client, admin)
    teacher_user = seed_account(email="import-teacher@example.com", role_name="Teacher")
    guardian_user = seed_account(email="import-guardian@example.com", role_name="Guardian")
    teacher_id = create_teacher(client, headers, teacher_user.user_id)
    guardian_id = create_guardian(client, headers, guardian_user.user_id)
    year_id = create_academic_year(client, headers, "2026/2027", "2026-09-01", "2027-06-30")
    class_id = create_class(client, headers, year_id, teacher_id, "7A")
    content = (
        "guardian_id,name,gender,date_of_birth,address,class_id\n"
        f"{guardian_id},Imported Child,FEMALE,2014-01-01,Old city,{class_id}\n"
    ).encode()
    validated = client.post(
        "/api/v1/imports/students",
        headers=headers,
        files={"file": ("students.csv", content, "text/csv")},
        data={"academic_year_id": str(year_id), "dry_run": "true"},
    )
    assert validated.status_code == 202, validated.text
    job_id = validated.json()["job_id"]
    status = client.get(f"/api/v1/jobs/{job_id}", headers=headers)
    assert status.status_code == 200
    assert status.json()["status"] == "VALIDATED"
    assert status.json()["summary"]["valid_rows"] == 1

    committed = client.post(f"/api/v1/imports/students/{job_id}/commit", headers=headers)
    assert committed.status_code == 200, committed.text
    assert committed.json()["status"] == "COMPLETED"
    students = client.get("/api/v1/students", headers=headers).json()["items"]
    imported = next(item for item in students if item["name"] == "Imported Child")
    assert imported["is_verified"] is False
    assert client.get(
        f"/api/v1/students/{imported['student_id']}/enrollments", headers=headers
    ).json()

    duplicate = client.post(
        "/api/v1/imports/students",
        headers=headers,
        files={"file": ("students.csv", content, "text/csv")},
        data={"academic_year_id": str(year_id), "dry_run": "true"},
    )
    duplicate_job_id = duplicate.json()["job_id"]
    review = client.post(f"/api/v1/imports/students/{duplicate_job_id}/commit", headers=headers)
    assert review.status_code == 409
    assert review.json()["code"] == "IMPORT_REVIEW_REQUIRED"

    race_content = (
        "guardian_id,name,gender,date_of_birth,address,class_id\n"
        f"{guardian_id},Must Roll Back,MALE,2014-02-01,,{class_id}\n"
        f"{guardian_id},Race Winner,FEMALE,2014-03-01,,{class_id}\n"
    ).encode()
    raced = client.post(
        "/api/v1/imports/students",
        headers=headers,
        files={"file": ("race.csv", race_content, "text/csv")},
        data={"academic_year_id": str(year_id), "dry_run": "true"},
    )
    assert raced.status_code == 202
    winner = client.post(
        "/api/v1/students",
        headers=headers,
        json={
            "guardian_id": guardian_id,
            "name": "Race Winner",
            "gender": "FEMALE",
            "date_of_birth": "2014-03-01",
            "initial_class_id": class_id,
        },
    )
    assert winner.status_code == 201
    failed_commit = client.post(
        f"/api/v1/imports/students/{raced.json()['job_id']}/commit", headers=headers
    )
    assert failed_commit.status_code == 409
    assert failed_commit.json()["code"] == "IMPORT_CONFLICT"
    names = {
        item["name"] for item in client.get("/api/v1/students", headers=headers).json()["items"]
    }
    assert "Must Roll Back" not in names
    audit = client.get("/api/v1/audit-logs?action=STUDENT_IMPORTED", headers=headers)
    assert audit.status_code == 200
    assert audit.json()["meta"]["total_items"] == 1


def test_import_rejects_invalid_csv_without_creating_job(client: TestClient, seed_account) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    headers = login_headers(client, admin)
    year_id = create_academic_year(client, headers, "2026/2027", "2026-09-01", "2027-06-30")
    response = client.post(
        "/api/v1/imports/students",
        headers=headers,
        files={"file": ("students.csv", b"name,gender\nChild,FEMALE\n", "text/csv")},
        data={"academic_year_id": str(year_id), "dry_run": "true"},
    )
    assert response.status_code == 400
    assert response.json()["code"] == "IMPORT_INVALID_COLUMNS"


def test_report_card_completeness_pdf_dashboard_and_read_only_audit(
    client: TestClient, seed_account
) -> None:
    context = seed_grading_context(client, seed_account)
    admin = seed_account(email="reports-admin@example.com", permissions=ADMIN_PERMISSIONS)
    headers = login_headers(client, admin)
    first_grade = create_grade(client, headers, context["subject_id"], value=50)
    second = client.post(
        "/api/v1/grades",
        headers=headers,
        json={"subject_id": context["subject_id"], "name": "Activity", "value": 50},
    )
    assert second.status_code == 201
    incomplete = client.get(
        f"/api/v1/students/{context['student_id']}/report-card",
        headers=headers,
        params={"academic_year_id": context["year_id"], "semester": 1},
    )
    assert incomplete.status_code == 409
    assert incomplete.json()["code"] == "REPORT_CARD_INCOMPLETE"
    for grade_id, value in ((first_grade, 45), (second.json()["grade_id"], 48)):
        saved = client.post(
            "/api/v1/student-grades",
            headers=context["teacher_headers"],
            json={
                "grade_id": grade_id,
                "student_id": context["student_id"],
                "academic_year_id": context["year_id"],
                "semester": 1,
                "value": value,
            },
        )
        assert saved.status_code == 201, saved.text
    report = client.get(
        f"/api/v1/students/{context['student_id']}/report-card",
        headers=headers,
        params={"academic_year_id": context["year_id"], "semester": 1},
    )
    assert report.status_code == 200, report.text
    assert report.headers["content-type"] == "application/pdf"
    assert report.content.startswith(b"%PDF")
    teacher_report = client.get(
        f"/api/v1/students/{context['student_id']}/report-card",
        headers=context["teacher_headers"],
        params={"academic_year_id": context["year_id"], "semester": 1},
    )
    assert teacher_report.status_code == 200
    guardian_report = client.get(
        f"/api/v1/students/{context['student_id']}/report-card",
        headers=context["guardian_headers"],
        params={"academic_year_id": context["year_id"], "semester": 1},
    )
    assert guardian_report.status_code == 200
    forbidden_report = client.get(
        f"/api/v1/students/{context['other_student_id']}/report-card",
        headers=context["guardian_headers"],
        params={"academic_year_id": context["year_id"], "semester": 1},
    )
    assert forbidden_report.status_code == 403
    summary = client.get(
        f"/api/v1/dashboard/summary?academic_year_id={context['year_id']}", headers=headers
    )
    assert summary.status_code == 200
    assert summary.json()["students"] == 2
    assert summary.json()["classes"] == 2
    logs = client.get("/api/v1/audit-logs?page_size=1", headers=headers)
    assert logs.status_code == 200
    assert logs.json()["items"]
    detail = client.get(
        f"/api/v1/audit-logs/{logs.json()['items'][0]['audit_log_id']}", headers=headers
    )
    assert detail.status_code == 200
    assert client.post("/api/v1/audit-logs", headers=headers, json={}).status_code == 405
