"""Homework assignment and completion business rules."""

from datetime import UTC, date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.homework import Homework, StudentHomework
from app.models.people import Student
from app.models.teaching import ClassSubject
from app.repositories.academic import AcademicRepository
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.homework import HomeworkRepository
from app.repositories.people import PeopleRepository
from app.repositories.teaching import TeachingRepository
from app.schemas.homework import HomeworkCreateRequest, HomeworkUpdateRequest
from app.schemas.page import PagedHomeworks, PagedStudentHomeworks
from app.schemas.studentHomework import StudentHomeworkUpdateRequest
from app.services.auth import Principal
from app.services.notifications import NotificationService
from app.services.pagination import pagination_meta


class HomeworkService:
    """Manage eager homework assignments and their completion state."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.academic = AcademicRepository(session)
        self.audit_logs = AuditLogRepository(session)
        self.homework = HomeworkRepository(session)
        self.people = PeopleRepository(session)
        self.teaching = TeachingRepository(session)
        self.notifications = NotificationService(session)

    async def list_homework(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        class_id: int | None,
        subject_id: int | None,
        semester: int | None,
        include_deleted: bool,
    ) -> PagedHomeworks:
        self._require_admin_for_deleted(actor, include_deleted)
        guardian_id, teacher_id = await self._homework_scope(actor)
        rows, total = await self.homework.list_homework(
            offset=(page - 1) * page_size,
            limit=page_size,
            class_id=class_id,
            subject_id=subject_id,
            semester=semester,
            include_deleted=include_deleted,
            guardian_id=guardian_id,
            teacher_id=teacher_id,
        )
        return PagedHomeworks(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_homework(
        self,
        actor: Principal,
        homework_id: int,
        *,
        include_deleted: bool = False,
    ) -> Homework:
        self._require_admin_for_deleted(actor, include_deleted)
        homework = await self.homework.get_homework(homework_id, include_deleted=include_deleted)
        if homework is None:
            raise NotFoundError("Homework not found", code="HOMEWORK_NOT_FOUND")
        await self._validate_homework_references(homework)
        await self._authorize_homework_read(actor, homework)
        return homework

    async def create_homework(self, data: HomeworkCreateRequest, actor: Principal) -> Homework:
        class_subject = await self._get_active_class_subject(data.class_subject_id, for_update=True)
        await self._authorize_homework_manage(actor, class_subject)
        self._validate_homework_date(class_subject, data.date)
        homework = await self.homework.add_homework(
            Homework(
                class_subject_id=class_subject.class_subject_id,
                details=data.details,
                semester=data.semester,
                date=data.date,
            )
        )
        students = await self.academic.list_class_students(class_subject.class_id, for_update=True)
        await self.homework.add_student_homeworks(
            homework.homework_id,
            [student.student_id for student in students],
        )
        await self.notifications.notify_homework(homework, class_subject, updated=False)
        await self._audit(
            "HOMEWORK_CREATED",
            actor,
            "homework",
            homework.homework_id,
            {"class_subject_id": class_subject.class_subject_id, "assignment_strategy": "EAGER"},
        )
        return homework

    async def update_homework(
        self,
        homework_id: int,
        data: HomeworkUpdateRequest,
        actor: Principal,
    ) -> Homework:
        homework = await self.homework.get_homework(homework_id, for_update=True)
        if homework is None:
            raise NotFoundError("Homework not found", code="HOMEWORK_NOT_FOUND")
        await self._validate_homework_references(homework)
        await self._authorize_homework_manage(actor, homework.class_subject)
        next_class_subject_id = (
            data.class_subject_id
            if "class_subject_id" in data.model_fields_set
            else homework.class_subject_id
        )
        next_class_subject = await self._get_active_class_subject(
            next_class_subject_id,
            for_update=True,
        )
        await self._authorize_homework_manage(actor, next_class_subject)
        if (
            next_class_subject.class_subject_id != homework.class_subject_id
            and await self.homework.has_student_homework(homework.homework_id)
        ):
            raise ConflictError(
                "Homework class assignment cannot change after student assignments exist",
                code="HOMEWORK_ASSIGNMENT_IN_USE",
            )
        next_date = data.date if "date" in data.model_fields_set else homework.date
        self._validate_homework_date(next_class_subject, next_date)
        changes: dict[str, object] = {}
        for field_name, value in (
            ("class_subject_id", next_class_subject.class_subject_id),
            ("details", data.details),
            ("semester", data.semester),
            ("date", next_date),
        ):
            if field_name in data.model_fields_set and value != getattr(homework, field_name):
                changes[field_name] = {"old": str(getattr(homework, field_name)), "new": str(value)}
                setattr(homework, field_name, value)
        await self.session.flush()
        if "date" in changes:
            await self.notifications.notify_homework(homework, next_class_subject, updated=True)
        await self._audit(
            "HOMEWORK_UPDATED",
            actor,
            "homework",
            homework.homework_id,
            {"changes": changes},
        )
        return homework

    async def soft_delete_homework(self, homework_id: int, actor: Principal) -> None:
        homework = await self.homework.get_homework(homework_id, for_update=True)
        if homework is None:
            raise NotFoundError("Homework not found", code="HOMEWORK_NOT_FOUND")
        await self._validate_homework_references(homework)
        await self._authorize_homework_manage(actor, homework.class_subject)
        homework.deleted_at = datetime.now(UTC)
        homework.deleted_by = actor.user.user_id
        await self._audit("HOMEWORK_SOFT_DELETED", actor, "homework", homework.homework_id)

    async def restore_homework(self, homework_id: int, actor: Principal) -> Homework:
        homework = await self.homework.get_homework(
            homework_id,
            include_deleted=True,
            for_update=True,
        )
        if homework is None:
            raise NotFoundError("Homework not found", code="HOMEWORK_NOT_FOUND")
        if homework.deleted_at is None:
            raise ConflictError("Homework is already active", code="HOMEWORK_ALREADY_ACTIVE")
        await self._validate_homework_references(homework)
        await self._authorize_homework_manage(actor, homework.class_subject)
        self._validate_homework_date(homework.class_subject, homework.date)
        homework.deleted_at = None
        homework.deleted_by = None
        await self._audit("HOMEWORK_RESTORED", actor, "homework", homework.homework_id)
        return homework

    async def list_homework_students(
        self,
        actor: Principal,
        homework_id: int,
        *,
        page: int,
        page_size: int,
    ) -> PagedStudentHomeworks:
        homework = await self.get_homework(actor, homework_id)
        guardian_id, _ = await self._homework_scope(actor)
        if guardian_id is not None:
            raise ForbiddenError("Guardians cannot access the class completion roster")
        rows, total = await self.homework.list_student_homeworks(
            homework,
            offset=(page - 1) * page_size,
            limit=page_size,
        )
        return PagedStudentHomeworks(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_student_homework(
        self,
        actor: Principal,
        homework_id: int,
        student_id: int,
    ) -> StudentHomework:
        homework = await self.get_homework(actor, homework_id)
        student_homework = await self.homework.get_student_homework(homework_id, student_id)
        if student_homework is None or student_homework.student.deleted_at is not None:
            raise NotFoundError("Student homework not found", code="STUDENT_HOMEWORK_NOT_FOUND")
        if not await self.homework.student_is_enrolled_in_homework_class(homework, student_id):
            raise NotFoundError("Student homework not found", code="STUDENT_HOMEWORK_NOT_FOUND")
        await self._authorize_student_homework_read(actor, homework, student_homework.student)
        return student_homework

    async def update_student_homework(
        self,
        homework_id: int,
        student_id: int,
        data: StudentHomeworkUpdateRequest,
        actor: Principal,
    ) -> StudentHomework:
        homework = await self.homework.get_homework(homework_id, for_update=True)
        if homework is None:
            raise NotFoundError("Homework not found", code="HOMEWORK_NOT_FOUND")
        await self._validate_homework_references(homework)
        await self._authorize_homework_manage(actor, homework.class_subject)
        student = await self.people.get_student(student_id, for_update=True)
        if student is None:
            raise NotFoundError("Student not found", code="STUDENT_NOT_FOUND")
        if not await self.homework.student_is_enrolled_in_homework_class(
            homework, student.student_id
        ):
            raise ConflictError(
                "Student must be enrolled in the homework class",
                code="STUDENT_HOMEWORK_ENROLLMENT_REQUIRED",
            )
        student_homework = await self.homework.get_student_homework(
            homework_id,
            student.student_id,
            for_update=True,
        )
        if student_homework is None:
            raise NotFoundError("Student homework not found", code="STUDENT_HOMEWORK_NOT_FOUND")
        previous = student_homework.is_completed
        student_homework.is_completed = data.is_completed
        await self.session.flush()
        await self._audit(
            "STUDENT_HOMEWORK_UPDATED",
            actor,
            "student_homeworks",
            homework_id,
            {
                "student_id": student.student_id,
                "old_is_completed": previous,
                "new_is_completed": data.is_completed,
            },
        )
        return student_homework

    async def _get_active_class_subject(
        self,
        class_subject_id: int,
        *,
        for_update: bool = False,
    ) -> ClassSubject:
        class_subject = await self.teaching.get_class_subject(
            class_subject_id,
            for_update=for_update,
        )
        if class_subject is None:
            raise NotFoundError("Class subject not found", code="CLASS_SUBJECT_NOT_FOUND")
        await self._validate_class_subject_references(class_subject)
        return class_subject

    async def _validate_homework_references(self, homework: Homework) -> None:
        await self._validate_class_subject_references(homework.class_subject)

    async def _validate_class_subject_references(self, class_subject: ClassSubject) -> None:
        class_ = await self.academic.get_class(class_subject.class_id)
        subject = await self.teaching.get_subject(class_subject.subject_id)
        teacher = await self.people.get_teacher(class_subject.teacher_id)
        if class_ is None or subject is None or teacher is None:
            raise NotFoundError("Class subject not found", code="CLASS_SUBJECT_NOT_FOUND")

    async def _homework_scope(self, actor: Principal) -> tuple[int | None, int | None]:
        guardian = await self.people.get_guardian_by_user(actor.user.user_id)
        if guardian is not None:
            return guardian.guardian_id, None
        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if teacher is not None:
            return None, teacher.teacher_id
        return None, None

    async def _authorize_homework_read(self, actor: Principal, homework: Homework) -> None:
        guardian_id, teacher_id = await self._homework_scope(actor)
        if teacher_id is not None and homework.class_subject.teacher_id != teacher_id:
            raise ForbiddenError("Teacher may access only assigned homework")
        if guardian_id is not None:
            students = await self.academic.list_class_students(homework.class_subject.class_id)
            if not any(student.guardian_id == guardian_id for student in students):
                raise ForbiddenError("Guardian may access only linked students' homework")

    async def _authorize_homework_manage(
        self, actor: Principal, class_subject: ClassSubject
    ) -> None:
        _, teacher_id = await self._homework_scope(actor)
        if teacher_id is not None and class_subject.teacher_id != teacher_id:
            raise ForbiddenError("Teacher may manage only assigned homework")

    async def _authorize_student_homework_read(
        self,
        actor: Principal,
        homework: Homework,
        student: Student,
    ) -> None:
        guardian_id, _ = await self._homework_scope(actor)
        if guardian_id is not None and student.guardian_id != guardian_id:
            raise ForbiddenError("Guardian may access only linked student homework")
        await self._authorize_homework_read(actor, homework)

    @staticmethod
    def _validate_homework_date(class_subject: ClassSubject, homework_date: date) -> None:
        academic_year = class_subject.class_.academic_year
        if not (academic_year.start_date <= homework_date <= academic_year.end_date):
            raise ConflictError(
                "Homework date must fall within the class academic year",
                code="HOMEWORK_DATE_OUTSIDE_ACADEMIC_YEAR",
            )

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
