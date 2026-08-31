"""Business rules for profiles and students."""

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.security import hash_password
from app.models.people import Guardian, Student, Teacher
from app.models.user import User
from app.repositories.academic import AcademicRepository
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.people import PeopleRepository
from app.repositories.rbac import RoleRepository
from app.repositories.users import UserRepository
from app.schemas.enrollment import EnrollmentCreateRequest
from app.schemas.guardian import (
    GuardianCreateRequest,
    GuardianUpdateRequest,
    GuardianUserCreateRequest,
)
from app.schemas.page import PagedGuardians, PagedStudents, PagedTeachers
from app.schemas.student import StudentCreateRequest, StudentUpdateRequest
from app.schemas.teacher import (
    TeacherCreateRequest,
    TeacherUpdateRequest,
    TeacherUserCreateRequest,
)
from app.services.auth import Principal, normalize_email
from app.services.pagination import pagination_meta


class PeopleService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.people = PeopleRepository(session)
        self.academic = AcademicRepository(session)
        self.users = UserRepository(session)
        self.roles = RoleRepository(session)
        self.audit_logs = AuditLogRepository(session)

    async def list_teachers(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        search: str | None,
        include_deleted: bool,
    ) -> PagedTeachers:
        self._require_admin_for_deleted(actor, include_deleted)
        rows, total = await self.people.list_teachers(
            offset=(page - 1) * page_size,
            limit=page_size,
            search=search,
            include_deleted=include_deleted,
        )
        return PagedTeachers(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_teacher(
        self,
        actor: Principal,
        teacher_id: int,
        *,
        include_deleted: bool = False,
    ) -> Teacher:
        self._require_admin_for_deleted(actor, include_deleted)
        teacher = await self.people.get_teacher(teacher_id, include_deleted=include_deleted)
        if teacher is None:
            raise NotFoundError("Teacher not found", code="TEACHER_NOT_FOUND")
        return teacher

    async def create_teacher(self, data: TeacherCreateRequest, actor: Principal) -> Teacher:
        user = await self._require_active_profile_user(
            data.user_id,
            self.settings.teacher_role_name,
            "Teacher",
        )
        if await self.people.get_teacher_by_user(data.user_id, include_deleted=True):
            raise ConflictError("User already has a teacher profile", code="TEACHER_USER_CONFLICT")
        try:
            teacher = await self.people.add_teacher(Teacher(user_id=user.user_id))
        except IntegrityError as exc:
            raise ConflictError(
                "User already has a teacher profile", code="TEACHER_USER_CONFLICT"
            ) from exc
        await self._audit(
            "TEACHER_CREATED", actor, "teachers", teacher.teacher_id, {"user_id": user.user_id}
        )
        return teacher

    async def create_teacher_with_user(
        self, data: TeacherUserCreateRequest, actor: Principal
    ) -> Teacher:
        user = await self._create_profile_user(data, self.settings.teacher_role_name, "Teacher")
        await self._audit("USER_CREATED", actor, "users", user.user_id, {"role_id": user.role_id})
        try:
            teacher = await self.people.add_teacher(Teacher(user_id=user.user_id))
        except IntegrityError as exc:
            raise ConflictError(
                "User already has a teacher profile", code="TEACHER_USER_CONFLICT"
            ) from exc
        await self._audit(
            "TEACHER_CREATED", actor, "teachers", teacher.teacher_id, {"user_id": user.user_id}
        )
        return teacher

    async def update_teacher(
        self,
        teacher_id: int,
        data: TeacherUpdateRequest,
        actor: Principal,
    ) -> Teacher:
        teacher = await self._get_active_teacher_for_update(teacher_id)
        user = await self._require_active_profile_user(
            data.user_id,
            self.settings.teacher_role_name,
            "Teacher",
        )
        other = await self.people.get_teacher_by_user(data.user_id, include_deleted=True)
        if other is not None and other.teacher_id != teacher.teacher_id:
            raise ConflictError("User already has a teacher profile", code="TEACHER_USER_CONFLICT")
        old_user_id = teacher.user_id
        teacher.user_id = user.user_id
        teacher.user = user
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "User already has a teacher profile", code="TEACHER_USER_CONFLICT"
            ) from exc
        await self._audit(
            "TEACHER_UPDATED",
            actor,
            "teachers",
            teacher.teacher_id,
            {"old_user_id": old_user_id, "new_user_id": user.user_id},
        )
        return teacher

    async def soft_delete_teacher(self, teacher_id: int, actor: Principal) -> None:
        teacher = await self._get_active_teacher_for_update(teacher_id)
        teacher.deleted_at = datetime.now(UTC)
        teacher.deleted_by = actor.user.user_id
        await self._audit("TEACHER_SOFT_DELETED", actor, "teachers", teacher.teacher_id)

    async def restore_teacher(self, teacher_id: int, actor: Principal) -> Teacher:
        teacher = await self.people.get_teacher(
            teacher_id,
            include_deleted=True,
            for_update=True,
        )
        if teacher is None:
            raise NotFoundError("Teacher not found", code="TEACHER_NOT_FOUND")
        if teacher.deleted_at is None:
            raise ConflictError("Teacher is already active", code="TEACHER_ALREADY_ACTIVE")
        await self._require_active_profile_user(
            teacher.user_id,
            self.settings.teacher_role_name,
            "Teacher",
        )
        teacher.deleted_at = None
        teacher.deleted_by = None
        await self._audit("TEACHER_RESTORED", actor, "teachers", teacher.teacher_id)
        return teacher

    async def list_guardians(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        search: str | None,
        include_deleted: bool,
    ) -> PagedGuardians:
        self._require_admin_for_deleted(actor, include_deleted)
        rows, total = await self.people.list_guardians(
            offset=(page - 1) * page_size,
            limit=page_size,
            search=search,
            include_deleted=include_deleted,
        )
        return PagedGuardians(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_guardian(
        self,
        actor: Principal,
        guardian_id: int,
        *,
        include_deleted: bool = False,
    ) -> Guardian:
        self._require_admin_for_deleted(actor, include_deleted)
        guardian = await self.people.get_guardian(guardian_id, include_deleted=include_deleted)
        if guardian is None:
            raise NotFoundError("Guardian not found", code="GUARDIAN_NOT_FOUND")
        own_profile = await self.people.get_guardian_by_user(actor.user.user_id)
        if own_profile is not None and own_profile.guardian_id != guardian_id:
            raise ForbiddenError("Guardians may access only their own profile")
        return guardian

    async def create_guardian(self, data: GuardianCreateRequest, actor: Principal) -> Guardian:
        user = await self._require_active_profile_user(
            data.user_id,
            self.settings.guardian_role_name,
            "Guardian",
        )
        if await self.people.get_guardian_by_user(data.user_id, include_deleted=True):
            raise ConflictError(
                "User already has a guardian profile", code="GUARDIAN_USER_CONFLICT"
            )
        try:
            guardian = await self.people.add_guardian(Guardian(user_id=user.user_id))
        except IntegrityError as exc:
            raise ConflictError(
                "User already has a guardian profile", code="GUARDIAN_USER_CONFLICT"
            ) from exc
        await self._audit(
            "GUARDIAN_CREATED",
            actor,
            "guardians",
            guardian.guardian_id,
            {"user_id": user.user_id},
        )
        return guardian

    async def create_guardian_with_user(
        self, data: GuardianUserCreateRequest, actor: Principal
    ) -> Guardian:
        user = await self._create_profile_user(data, self.settings.guardian_role_name, "Guardian")
        await self._audit("USER_CREATED", actor, "users", user.user_id, {"role_id": user.role_id})
        try:
            guardian = await self.people.add_guardian(Guardian(user_id=user.user_id))
        except IntegrityError as exc:
            raise ConflictError(
                "User already has a guardian profile", code="GUARDIAN_USER_CONFLICT"
            ) from exc
        await self._audit(
            "GUARDIAN_CREATED", actor, "guardians", guardian.guardian_id, {"user_id": user.user_id}
        )
        return guardian

    async def update_guardian(
        self,
        guardian_id: int,
        data: GuardianUpdateRequest,
        actor: Principal,
    ) -> Guardian:
        guardian = await self._get_active_guardian_for_update(guardian_id)
        user = await self._require_active_profile_user(
            data.user_id,
            self.settings.guardian_role_name,
            "Guardian",
        )
        other = await self.people.get_guardian_by_user(data.user_id, include_deleted=True)
        if other is not None and other.guardian_id != guardian.guardian_id:
            raise ConflictError(
                "User already has a guardian profile", code="GUARDIAN_USER_CONFLICT"
            )
        old_user_id = guardian.user_id
        guardian.user_id = user.user_id
        guardian.user = user
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "User already has a guardian profile", code="GUARDIAN_USER_CONFLICT"
            ) from exc
        await self._audit(
            "GUARDIAN_UPDATED",
            actor,
            "guardians",
            guardian.guardian_id,
            {"old_user_id": old_user_id, "new_user_id": user.user_id},
        )
        return guardian

    async def soft_delete_guardian(self, guardian_id: int, actor: Principal) -> None:
        guardian = await self._get_active_guardian_for_update(guardian_id)
        guardian.deleted_at = datetime.now(UTC)
        guardian.deleted_by = actor.user.user_id
        await self._audit("GUARDIAN_SOFT_DELETED", actor, "guardians", guardian.guardian_id)

    async def restore_guardian(self, guardian_id: int, actor: Principal) -> Guardian:
        guardian = await self.people.get_guardian(
            guardian_id,
            include_deleted=True,
            for_update=True,
        )
        if guardian is None:
            raise NotFoundError("Guardian not found", code="GUARDIAN_NOT_FOUND")
        if guardian.deleted_at is None:
            raise ConflictError("Guardian is already active", code="GUARDIAN_ALREADY_ACTIVE")
        await self._require_active_profile_user(
            guardian.user_id,
            self.settings.guardian_role_name,
            "Guardian",
        )
        guardian.deleted_at = None
        guardian.deleted_by = None
        await self._audit("GUARDIAN_RESTORED", actor, "guardians", guardian.guardian_id)
        return guardian

    async def list_my_guardian_students(self, actor: Principal) -> list[Student]:
        guardian = await self.people.get_guardian_by_user(actor.user.user_id)
        if guardian is None:
            raise NotFoundError("Guardian profile not found", code="GUARDIAN_NOT_FOUND")
        return await self.people.list_students_for_guardian(guardian.guardian_id)

    async def list_students(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        search: str | None,
        academic_year_id: int | None,
        class_id: int | None,
        include_deleted: bool,
    ) -> PagedStudents:
        self._require_admin_for_deleted(actor, include_deleted)
        guardian_id, supervisor_id = await self._student_scope(actor)
        rows, total = await self.people.list_students(
            offset=(page - 1) * page_size,
            limit=page_size,
            search=search,
            academic_year_id=academic_year_id,
            class_id=class_id,
            guardian_id=guardian_id,
            supervisor_id=supervisor_id,
            include_deleted=include_deleted,
        )
        return PagedStudents(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_student(
        self,
        actor: Principal,
        student_id: int,
        *,
        include_deleted: bool = False,
    ) -> Student:
        self._require_admin_for_deleted(actor, include_deleted)
        student = await self.people.get_student(student_id, include_deleted=include_deleted)
        if student is None:
            raise NotFoundError("Student not found", code="STUDENT_NOT_FOUND")
        await self._authorize_student_read(actor, student)
        return student

    async def create_student(self, data: StudentCreateRequest, actor: Principal) -> Student:
        guardian = await self.people.get_guardian(data.guardian_id)
        if guardian is None:
            raise NotFoundError("Guardian not found", code="GUARDIAN_NOT_FOUND")
        student = await self.people.add_student(
            Student(
                guardian_id=data.guardian_id,
                name=data.name,
                address=data.address,
                gender=data.gender,
                date_of_birth=data.date_of_birth,
                is_verified=True,
            )
        )
        if data.initial_class_id is not None:
            from app.services.academic import AcademicService

            await AcademicService(self.session).create_enrollment(
                EnrollmentCreateRequest(
                    student_id=student.student_id,
                    class_id=data.initial_class_id,
                ),
                actor,
            )
        await self._audit(
            "STUDENT_CREATED",
            actor,
            "students",
            student.student_id,
            {"guardian_id": guardian.guardian_id},
        )
        return student

    async def update_student(
        self,
        student_id: int,
        data: StudentUpdateRequest,
        actor: Principal,
    ) -> Student:
        student = await self._get_active_student_for_update(student_id)
        changed: dict[str, object] = {}
        if "guardian_id" in data.model_fields_set and data.guardian_id != student.guardian_id:
            guardian = await self.people.get_guardian(data.guardian_id or 0)
            if guardian is None:
                raise NotFoundError("Guardian not found", code="GUARDIAN_NOT_FOUND")
            changed["guardian_id"] = {"old": student.guardian_id, "new": data.guardian_id}
            student.guardian_id = data.guardian_id  # schema rejects explicit null
        for field_name in ("name", "address", "gender", "date_of_birth"):
            if field_name in data.model_fields_set:
                new_value = getattr(data, field_name)
                old_value = getattr(student, field_name)
                if new_value != old_value:
                    changed[field_name] = {"old": str(old_value), "new": str(new_value)}
                    setattr(student, field_name, new_value)
        await self.session.flush()
        await self._audit(
            "STUDENT_UPDATED",
            actor,
            "students",
            student.student_id,
            {"changes": changed},
        )
        return student

    async def soft_delete_student(self, student_id: int, actor: Principal) -> None:
        student = await self._get_active_student_for_update(student_id)
        student.deleted_at = datetime.now(UTC)
        student.deleted_by = actor.user.user_id
        await self._audit("STUDENT_SOFT_DELETED", actor, "students", student.student_id)

    async def restore_student(self, student_id: int, actor: Principal) -> Student:
        student = await self.people.get_student(
            student_id,
            include_deleted=True,
            for_update=True,
        )
        if student is None:
            raise NotFoundError("Student not found", code="STUDENT_NOT_FOUND")
        if student.deleted_at is None:
            raise ConflictError("Student is already active", code="STUDENT_ALREADY_ACTIVE")
        guardian = await self.people.get_guardian(student.guardian_id)
        if guardian is None:
            raise ConflictError("Student guardian is not active", code="GUARDIAN_INACTIVE")
        student.deleted_at = None
        student.deleted_by = None
        await self._audit("STUDENT_RESTORED", actor, "students", student.student_id)
        return student

    async def verify_student(
        self,
        student_id: int,
        note: str | None,
        actor: Principal,
    ) -> Student:
        student = await self._get_active_student_for_update(student_id)
        student.is_verified = True
        await self._audit(
            "STUDENT_VERIFIED",
            actor,
            "students",
            student.student_id,
            {"note": note} if note is not None else None,
        )
        return student

    async def _student_scope(self, actor: Principal) -> tuple[int | None, int | None]:
        if "students.manage" in actor.permissions:
            return None, None
        guardian = await self.people.get_guardian_by_user(actor.user.user_id)
        if guardian is not None:
            return guardian.guardian_id, None
        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if teacher is not None:
            return None, teacher.teacher_id
        return None, None

    async def _authorize_student_read(self, actor: Principal, student: Student) -> None:
        guardian_id, supervisor_id = await self._student_scope(actor)
        if guardian_id is not None and student.guardian_id != guardian_id:
            raise ForbiddenError("Guardians may access only linked students")
        if supervisor_id is not None:
            rows, _ = await self.academic.list_enrollments(
                offset=0,
                limit=1,
                student_id=student.student_id,
                class_id=None,
                academic_year_id=None,
                supervisor_id=supervisor_id,
                guardian_id=None,
            )
            if not rows:
                raise ForbiddenError("Teacher may access only relevant students")

    async def _require_active_profile_user(self, user_id: int, role_name: str, label: str):
        user = await self.users.get(user_id)
        if user is None:
            raise NotFoundError("User not found", code="USER_NOT_FOUND")
        if user.role.name.casefold() != role_name.casefold():
            raise ConflictError(
                f"Linked user must have the {label} role",
                code="PROFILE_ROLE_CONFLICT",
            )
        return user

    async def _create_profile_user(
        self,
        data: TeacherUserCreateRequest | GuardianUserCreateRequest,
        role_name: str,
        label: str,
    ) -> User:
        role = await self.roles.get_by_name(role_name)
        if role is None:
            raise NotFoundError(f"{label} role not found", code="ROLE_NOT_FOUND")
        email = normalize_email(str(data.email))
        if await self.users.active_email_exists(email):
            raise ConflictError("Email is already in use", code="EMAIL_CONFLICT")
        try:
            return await self.users.add(
                User(
                    role_id=role.role_id,
                    email=email,
                    password_hash=hash_password(data.password),
                    phone_number=data.phone_number,
                    name=data.name,
                )
            )
        except IntegrityError as exc:
            raise ConflictError("Email is already in use", code="EMAIL_CONFLICT") from exc

    async def _get_active_teacher_for_update(self, teacher_id: int) -> Teacher:
        teacher = await self.people.get_teacher(teacher_id, for_update=True)
        if teacher is None:
            raise NotFoundError("Teacher not found", code="TEACHER_NOT_FOUND")
        return teacher

    async def _get_active_guardian_for_update(self, guardian_id: int) -> Guardian:
        guardian = await self.people.get_guardian(guardian_id, for_update=True)
        if guardian is None:
            raise NotFoundError("Guardian not found", code="GUARDIAN_NOT_FOUND")
        return guardian

    async def _get_active_student_for_update(self, student_id: int) -> Student:
        student = await self.people.get_student(student_id, for_update=True)
        if student is None:
            raise NotFoundError("Student not found", code="STUDENT_NOT_FOUND")
        return student

    @staticmethod
    def _require_admin_for_deleted(actor: Principal, include_deleted: bool) -> None:
        if include_deleted and actor.user.role.name != "Admin":
            raise ForbiddenError("Only administrators may include deleted records")

    async def _audit(
        self,
        action: str,
        actor: Principal,
        table_name: str,
        foreign_key_id: int,
        details: dict[str, object] | None = None,
    ) -> None:
        await self.audit_logs.add(
            action=action,
            user_id=actor.user.user_id,
            table_name=table_name,
            foreign_key_id=foreign_key_id,
            details=details,
        )
