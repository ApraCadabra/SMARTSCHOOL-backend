"""Milestone 5 attendance exception and daily roster business-rule tests."""

import asyncio

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.session import async_session_maker
from app.models.audit_log import AuditLog
from tests.test_people_academic_api import (
    add_user_to_existing_role,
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
    "academic_years.read",
    "academic_years.manage",
    "classes.read",
    "classes.manage",
    "enrollments.read",
    "enrollments.manage",
    "attendance.read",
    "attendance.mark",
    "attendance.override",
)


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
            "gender": "MALE",
            "date_of_birth": "2014-01-01",
            "initial_class_id": class_id,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["student_id"]


def seed_attendance_context(client: TestClient, seed_account) -> dict[str, object]:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    admin_headers = login_headers(client, admin)
    supervisor_user = seed_account(
        email="supervisor@example.com",
        role_name="Teacher",
        permissions=("attendance.read", "attendance.mark"),
    )
    other_teacher_user = add_user_to_existing_role("other-teacher@example.com", "Teacher")
    staff_user = seed_account(
        email="staff@example.com",
        role_name="Secretary",
        permissions=("attendance.mark",),
    )
    guardian_user = seed_account(
        email="guardian@example.com",
        role_name="Guardian",
        permissions=("attendance.read",),
    )
    other_guardian_user = add_user_to_existing_role("other-guardian@example.com", "Guardian")
    supervisor_id = create_teacher(client, admin_headers, supervisor_user.user_id)
    other_teacher_id = create_teacher(client, admin_headers, other_teacher_user.user_id)
    guardian_id = create_guardian(client, admin_headers, guardian_user.user_id)
    other_guardian_id = create_guardian(client, admin_headers, other_guardian_user.user_id)
    year_id = create_academic_year(client, admin_headers, "2026/2027", "2026-09-01", "2027-06-30")
    class_id = create_class(client, admin_headers, year_id, supervisor_id, "7A")
    other_class_id = create_class(client, admin_headers, year_id, other_teacher_id, "7B")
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
        "supervisor_headers": login_headers(client, supervisor_user),
        "other_teacher_headers": login_headers(client, other_teacher_user),
        "staff_headers": login_headers(client, staff_user),
        "guardian_headers": login_headers(client, guardian_user),
        "class_id": class_id,
        "student_id": student_id,
        "other_student_id": other_student_id,
    }


def test_daily_attendance_uses_exception_only_present_and_supervisor_scope(
    client: TestClient,
    seed_account,
) -> None:
    context = seed_attendance_context(client, seed_account)
    class_id = context["class_id"]
    student_id = context["student_id"]
    supervisor_headers = context["supervisor_headers"]

    submitted = client.put(
        f"/api/v1/classes/{class_id}/attendance",
        headers=supervisor_headers,
        json={
            "date": "2026-10-01",
            "exceptions": [{"student_id": student_id, "status": "ABSENT"}],
        },
    )
    assert submitted.status_code == 200, submitted.text
    student_status = submitted.json()["students"][0]
    assert student_status["status"] == "ABSENT"
    exception_id = student_status["attendance_exception_id"]

    changed_to_late = client.put(
        f"/api/v1/classes/{class_id}/attendance",
        headers=supervisor_headers,
        json={
            "date": "2026-10-01",
            "exceptions": [
                {
                    "student_id": student_id,
                    "status": "LATE",
                    "arrival_time": "08:15:00",
                }
            ],
        },
    )
    assert changed_to_late.status_code == 200
    late_status = changed_to_late.json()["students"][0]
    assert late_status["attendance_exception_id"] == exception_id
    assert late_status["status"] == "LATE"

    restored_to_present = client.put(
        f"/api/v1/classes/{class_id}/attendance",
        headers=supervisor_headers,
        json={"date": "2026-10-01", "exceptions": []},
    )
    assert restored_to_present.status_code == 200
    assert restored_to_present.json()["students"][0]["status"] == "PRESENT"
    assert restored_to_present.json()["students"][0]["attendance_exception_id"] is None

    non_supervisor = client.put(
        f"/api/v1/classes/{class_id}/attendance",
        headers=context["other_teacher_headers"],
        json={"date": "2026-10-01", "exceptions": []},
    )
    assert non_supervisor.status_code == 403

    non_admin_staff = client.put(
        f"/api/v1/classes/{class_id}/attendance",
        headers=context["staff_headers"],
        json={"date": "2026-10-01", "exceptions": []},
    )
    assert non_admin_staff.status_code == 403

    admin_override = client.put(
        f"/api/v1/classes/{class_id}/attendance",
        headers=context["admin_headers"],
        json={
            "date": "2026-10-01",
            "exceptions": [{"student_id": student_id, "status": "ABSENT"}],
        },
    )
    assert admin_override.status_code == 200


def test_exception_override_validates_enrollment_status_and_audits(
    client: TestClient,
    seed_account,
) -> None:
    context = seed_attendance_context(client, seed_account)
    headers = context["admin_headers"]
    student_id = context["student_id"]

    late_without_arrival = client.post(
        "/api/v1/attendance-exceptions",
        headers=headers,
        json={"student_id": student_id, "date": "2026-10-02", "status": "LATE"},
    )
    assert late_without_arrival.status_code == 422
    excused_without_reason = client.post(
        "/api/v1/attendance-exceptions",
        headers=headers,
        json={"student_id": student_id, "date": "2026-10-02", "status": "EXCUSED_ABSENCE"},
    )
    assert excused_without_reason.status_code == 422

    created = client.post(
        "/api/v1/attendance-exceptions",
        headers=headers,
        json={"student_id": student_id, "date": "2026-10-02", "status": "ABSENT"},
    )
    assert created.status_code == 201, created.text
    exception_id = created.json()["attendance_exception_id"]
    assert created.json()["updated_by_id"] > 0

    duplicate = client.post(
        "/api/v1/attendance-exceptions",
        headers=headers,
        json={"student_id": student_id, "date": "2026-10-02", "status": "ABSENT"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["code"] == "ATTENDANCE_EXCEPTION_CONFLICT"

    invalid_patch = client.patch(
        f"/api/v1/attendance-exceptions/{exception_id}",
        headers=headers,
        json={"status": "LATE"},
    )
    assert invalid_patch.status_code == 409
    valid_patch = client.patch(
        f"/api/v1/attendance-exceptions/{exception_id}",
        headers=headers,
        json={"status": "LATE", "arrival_time": "08:20:00"},
    )
    assert valid_patch.status_code == 200
    assert valid_patch.json()["status"] == "LATE"

    outside_year = client.post(
        "/api/v1/attendance-exceptions",
        headers=headers,
        json={"student_id": student_id, "date": "2028-10-02", "status": "ABSENT"},
    )
    assert outside_year.status_code == 409
    assert outside_year.json()["code"] == "ATTENDANCE_ENROLLMENT_REQUIRED"

    deleted = client.delete(f"/api/v1/attendance-exceptions/{exception_id}", headers=headers)
    assert deleted.status_code == 204

    async def audit_actions() -> list[str]:
        async with async_session_maker() as session:
            return list(
                (
                    await session.scalars(
                        select(AuditLog.action)
                        .where(
                            AuditLog.foreign_key_id == exception_id,
                            AuditLog.table_name == "attendance_exceptions",
                        )
                        .order_by(AuditLog.audit_log_id)
                    )
                ).all()
            )

    actions = asyncio.run(audit_actions())
    assert actions == [
        "ATTENDANCE_EXCEPTION_CREATED",
        "ATTENDANCE_EXCEPTION_UPDATED",
        "ATTENDANCE_EXCEPTION_DELETED",
    ]


def test_attendance_read_scope_and_enrollment_reference_protection(
    client: TestClient,
    seed_account,
) -> None:
    context = seed_attendance_context(client, seed_account)
    headers = context["admin_headers"]
    student_id = context["student_id"]
    other_student_id = context["other_student_id"]
    create_first = client.post(
        "/api/v1/attendance-exceptions",
        headers=headers,
        json={"student_id": student_id, "date": "2026-10-03", "status": "ABSENT"},
    )
    assert create_first.status_code == 201
    create_second = client.post(
        "/api/v1/attendance-exceptions",
        headers=headers,
        json={"student_id": other_student_id, "date": "2026-10-03", "status": "ABSENT"},
    )
    assert create_second.status_code == 201

    own_history = client.get(
        f"/api/v1/students/{student_id}/attendance",
        headers=context["guardian_headers"],
    )
    assert own_history.status_code == 200
    assert [row["status"] for row in own_history.json()] == ["ABSENT"]
    other_history = client.get(
        f"/api/v1/students/{other_student_id}/attendance",
        headers=context["guardian_headers"],
    )
    assert other_history.status_code == 403

    teacher_hidden = client.get(
        f"/api/v1/students/{other_student_id}/attendance",
        headers=context["supervisor_headers"],
    )
    assert teacher_hidden.status_code == 403
    teacher_list = client.get(
        "/api/v1/attendance-exceptions",
        headers=context["supervisor_headers"],
    )
    assert teacher_list.status_code == 200
    assert [row["student_id"] for row in teacher_list.json()["items"]] == [student_id]

    enrollments = client.get(f"/api/v1/students/{student_id}/enrollments", headers=headers)
    enrollment_id = enrollments.json()[0]["enrollment_id"]
    protected = client.delete(f"/api/v1/enrollments/{enrollment_id}", headers=headers)
    assert protected.status_code == 409
    assert protected.json()["code"] == "ENROLLMENT_ATTENDANCE_IN_USE"
