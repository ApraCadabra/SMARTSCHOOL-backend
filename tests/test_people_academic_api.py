"""Milestone 3 people and academic-core business-rule tests."""

import asyncio
from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import async_session_maker
from app.models.audit_log import AuditLog
from app.models.people import Student
from app.models.rbac import Role
from app.models.user import User
from app.schemas.student import Gender
from tests.conftest import SeededAccount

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
    "users.manage",
)


def login_headers(client: TestClient, account: SeededAccount) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": account.email, "password": account.password},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def add_user_to_existing_role(email: str, role_name: str) -> SeededAccount:
    password = "correct horse battery staple"

    async def create() -> SeededAccount:
        async with async_session_maker() as session:
            role = await session.scalar(select(Role).where(Role.name == role_name))
            assert role is not None
            user = User(
                role_id=role.role_id,
                email=email,
                password_hash=hash_password(password),
                name="Second Role User",
            )
            session.add(user)
            await session.commit()
            return SeededAccount(
                user_id=user.user_id,
                role_id=role.role_id,
                email=email,
                password=password,
            )

    return asyncio.run(create())


def create_teacher(client: TestClient, headers: dict[str, str], user_id: int) -> int:
    response = client.post("/api/v1/teachers", headers=headers, json={"user_id": user_id})
    assert response.status_code == 201, response.text
    return response.json()["teacher_id"]


def create_guardian(client: TestClient, headers: dict[str, str], user_id: int) -> int:
    response = client.post("/api/v1/guardians", headers=headers, json={"user_id": user_id})
    assert response.status_code == 201, response.text
    return response.json()["guardian_id"]


def create_academic_year(
    client: TestClient,
    headers: dict[str, str],
    name: str,
    start_date: str,
    end_date: str,
) -> int:
    response = client.post(
        "/api/v1/academic-years",
        headers=headers,
        json={"name": name, "start_date": start_date, "end_date": end_date},
    )
    assert response.status_code == 201, response.text
    return response.json()["academic_year_id"]


def create_class(
    client: TestClient,
    headers: dict[str, str],
    academic_year_id: int,
    supervisor_id: int,
    name: str,
) -> int:
    response = client.post(
        "/api/v1/classes",
        headers=headers,
        json={
            "academic_year_id": academic_year_id,
            "supervisor_id": supervisor_id,
            "name": name,
            "grade_level": 7,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["class_id"]


def test_profile_role_consistency_and_user_role_change_rejection(
    client: TestClient,
    seed_account,
) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    admin_headers = login_headers(client, admin)
    wrong_user = seed_account(email="wrong@example.com", role_name="Secretary")

    response = client.post(
        "/api/v1/teachers",
        headers=admin_headers,
        json={"user_id": wrong_user.user_id},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "PROFILE_ROLE_CONFLICT"

    teacher_user = seed_account(email="teacher@example.com", role_name="Teacher")
    teacher_id = create_teacher(client, admin_headers, teacher_user.user_id)
    assert teacher_id > 0

    response = client.patch(
        f"/api/v1/users/{teacher_user.user_id}",
        headers=admin_headers,
        json={"role_id": admin.role_id},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "PROFILE_ROLE_CONFLICT"


def test_creating_teacher_or_guardian_creates_the_required_user_account(
    client: TestClient,
    seed_account,
) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    headers = login_headers(client, admin)
    teacher_role_user = seed_account(
        email="existing-teacher-role@example.com", role_name="Teacher"
    )
    guardian_role_user = seed_account(
        email="existing-guardian-role@example.com", role_name="Guardian"
    )

    teacher = client.post(
        "/api/v1/teachers/create-user",
        headers=headers,
        json={
            "name": "New Teacher",
            "email": "new-teacher@example.com",
            "password": "correct horse battery staple",
            "phone_number": "0912345678",
        },
    )
    assert teacher.status_code == 201, teacher.text
    assert teacher.json()["user"]["name"] == "New Teacher"
    assert teacher.json()["user"]["role_id"] == teacher_role_user.role_id

    guardian = client.post(
        "/api/v1/guardians/create-user",
        headers=headers,
        json={
            "name": "New Guardian",
            "email": "new-guardian@example.com",
            "password": "correct horse battery staple",
        },
    )
    assert guardian.status_code == 201, guardian.text
    assert guardian.json()["user"]["name"] == "New Guardian"
    assert guardian.json()["user"]["role_id"] == guardian_role_user.role_id

    teacher_login = client.post(
        "/api/v1/auth/login",
        json={"email": "new-teacher@example.com", "password": "correct horse battery staple"},
    )
    assert teacher_login.status_code == 200


def test_academic_year_overlap_and_class_active_reference_rules(
    client: TestClient,
    seed_account,
) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    headers = login_headers(client, admin)
    teacher_user = seed_account(email="teacher@example.com", role_name="Teacher")
    teacher_id = create_teacher(client, headers, teacher_user.user_id)
    year_id = create_academic_year(
        headers=headers,
        client=client,
        name="2026/2027",
        start_date="2026-09-01",
        end_date="2027-06-30",
    )

    overlap = client.post(
        "/api/v1/academic-years",
        headers=headers,
        json={"name": "overlap", "start_date": "2027-06-30", "end_date": "2028-06-30"},
    )
    assert overlap.status_code == 409
    assert overlap.json()["code"] == "ACADEMIC_YEAR_OVERLAP"

    class_id = create_class(client, headers, year_id, teacher_id, "7A")
    duplicate = client.post(
        "/api/v1/classes",
        headers=headers,
        json={
            "academic_year_id": year_id,
            "supervisor_id": teacher_id,
            "name": "7A",
            "grade_level": 7,
        },
    )
    assert duplicate.status_code == 409

    deleted_teacher = client.delete(f"/api/v1/teachers/{teacher_id}", headers=headers)
    assert deleted_teacher.status_code == 204
    inactive_reference = client.post(
        "/api/v1/classes",
        headers=headers,
        json={
            "academic_year_id": year_id,
            "supervisor_id": teacher_id,
            "name": "7B",
            "grade_level": 7,
        },
    )
    assert inactive_reference.status_code == 404
    assert class_id > 0


def test_enrollment_one_per_year_transfer_and_later_year(
    client: TestClient,
    seed_account,
) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    headers = login_headers(client, admin)
    teacher_user = seed_account(email="teacher@example.com", role_name="Teacher")
    guardian_user = seed_account(email="guardian@example.com", role_name="Guardian")
    teacher_id = create_teacher(client, headers, teacher_user.user_id)
    guardian_id = create_guardian(client, headers, guardian_user.user_id)
    first_year = create_academic_year(client, headers, "2026/2027", "2026-09-01", "2027-06-30")
    second_year = create_academic_year(client, headers, "2027/2028", "2027-09-01", "2028-06-30")
    first_class = create_class(client, headers, first_year, teacher_id, "7A")
    transfer_class = create_class(client, headers, first_year, teacher_id, "7B")
    next_year_class = create_class(client, headers, second_year, teacher_id, "8A")

    student_response = client.post(
        "/api/v1/students",
        headers=headers,
        json={
            "guardian_id": guardian_id,
            "name": "Student One",
            "gender": "MALE",
            "date_of_birth": "2014-01-01",
            "initial_class_id": first_class,
        },
    )
    assert student_response.status_code == 201, student_response.text
    student_id = student_response.json()["student_id"]
    assert student_response.json()["is_verified"] is True

    duplicate_year = client.post(
        "/api/v1/enrollments",
        headers=headers,
        json={"student_id": student_id, "class_id": transfer_class},
    )
    assert duplicate_year.status_code == 409
    assert duplicate_year.json()["code"] == "ENROLLMENT_ACADEMIC_YEAR_CONFLICT"

    history = client.get(f"/api/v1/students/{student_id}/enrollments", headers=headers)
    assert history.status_code == 200
    first_enrollment_id = history.json()[0]["enrollment_id"]
    transfer = client.patch(
        f"/api/v1/enrollments/{first_enrollment_id}",
        headers=headers,
        json={"class_id": transfer_class},
    )
    assert transfer.status_code == 200
    assert transfer.json()["class_id"] == transfer_class

    later_year = client.post(
        "/api/v1/enrollments",
        headers=headers,
        json={"student_id": student_id, "class_id": next_year_class},
    )
    assert later_year.status_code == 201

    cross_year_transfer = client.patch(
        f"/api/v1/enrollments/{first_enrollment_id}",
        headers=headers,
        json={"class_id": next_year_class},
    )
    assert cross_year_transfer.status_code == 409
    assert cross_year_transfer.json()["code"] == "ENROLLMENT_TRANSFER_YEAR_CONFLICT"


def test_guardian_row_scope_and_soft_deleted_guardian_rejection(
    client: TestClient,
    seed_account,
) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    admin_headers = login_headers(client, admin)
    guardian_permissions = ("guardians.read", "students.read", "enrollments.read")
    guardian_one_user = seed_account(
        email="guardian-one@example.com",
        role_name="Guardian",
        permissions=guardian_permissions,
    )
    guardian_two_user = add_user_to_existing_role("guardian-two@example.com", "Guardian")
    guardian_one_id = create_guardian(client, admin_headers, guardian_one_user.user_id)
    guardian_two_id = create_guardian(client, admin_headers, guardian_two_user.user_id)
    student_one = client.post(
        "/api/v1/students",
        headers=admin_headers,
        json={
            "guardian_id": guardian_one_id,
            "name": "Child One",
            "gender": "FEMALE",
            "date_of_birth": "2014-01-01",
        },
    )
    student_two = client.post(
        "/api/v1/students",
        headers=admin_headers,
        json={
            "guardian_id": guardian_two_id,
            "name": "Child Two",
            "gender": "MALE",
            "date_of_birth": "2014-02-01",
        },
    )
    assert student_one.status_code == student_two.status_code == 201

    guardian_headers = login_headers(client, guardian_one_user)
    mine = client.get("/api/v1/guardians/me/students", headers=guardian_headers)
    assert mine.status_code == 200
    assert [item["student_id"] for item in mine.json()] == [student_one.json()["student_id"]]
    forbidden = client.get(
        f"/api/v1/students/{student_two.json()['student_id']}",
        headers=guardian_headers,
    )
    assert forbidden.status_code == 403

    deleted = client.delete(f"/api/v1/guardians/{guardian_one_id}", headers=admin_headers)
    assert deleted.status_code == 204
    rejected = client.post(
        "/api/v1/students",
        headers=admin_headers,
        json={
            "guardian_id": guardian_one_id,
            "name": "Rejected Child",
            "gender": "MALE",
            "date_of_birth": "2014-03-01",
        },
    )
    assert rejected.status_code == 404

    deleted_student = client.delete(
        f"/api/v1/students/{student_one.json()['student_id']}",
        headers=admin_headers,
    )
    assert deleted_student.status_code == 204
    hidden_student = client.get(
        f"/api/v1/students/{student_one.json()['student_id']}",
        headers=admin_headers,
    )
    assert hidden_student.status_code == 404
    blocked_restore = client.post(
        f"/api/v1/students/{student_one.json()['student_id']}/restore",
        headers=admin_headers,
    )
    assert blocked_restore.status_code == 409
    restored_guardian = client.post(
        f"/api/v1/guardians/{guardian_one_id}/restore",
        headers=admin_headers,
    )
    assert restored_guardian.status_code == 200
    restored_student = client.post(
        f"/api/v1/students/{student_one.json()['student_id']}/restore",
        headers=admin_headers,
    )
    assert restored_student.status_code == 200


def test_student_verification_is_audited(client: TestClient, seed_account) -> None:
    admin = seed_account(permissions=ADMIN_PERMISSIONS)
    headers = login_headers(client, admin)
    guardian_user = seed_account(email="guardian@example.com", role_name="Guardian")
    guardian_id = create_guardian(client, headers, guardian_user.user_id)

    async def create_imported_student() -> int:
        async with async_session_maker() as session:
            student = Student(
                guardian_id=guardian_id,
                name="Imported Child",
                gender=Gender.FEMALE,
                date_of_birth=date(2014, 1, 1),
                is_verified=False,
            )
            session.add(student)
            await session.commit()
            return student.student_id

    student_id = asyncio.run(create_imported_student())
    response = client.post(
        f"/api/v1/students/{student_id}/verify",
        headers=headers,
        json={"note": "paper record checked"},
    )
    assert response.status_code == 200
    assert response.json()["is_verified"] is True

    async def verification_audited() -> bool:
        async with async_session_maker() as session:
            audit = await session.scalar(
                select(AuditLog).where(
                    AuditLog.action == "STUDENT_VERIFIED",
                    AuditLog.foreign_key_id == student_id,
                )
            )
            return audit is not None and audit.details == {"note": "paper record checked"}

    assert asyncio.run(verification_audited())
