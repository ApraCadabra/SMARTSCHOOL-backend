"""Business rules for academic years, classes, and enrollments."""

from datetime import UTC, date, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.academic import AcademicYear, Class, Enrollment
from app.repositories.academic import AcademicRepository
from app.repositories.attendance import AttendanceRepository
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.grading import GradingRepository
from app.repositories.homework import HomeworkRepository
from app.repositories.people import PeopleRepository
from app.repositories.teaching import TeachingRepository
from app.schemas.academic_year import AcademicYearCreateRequest, AcademicYearUpdateRequest
from app.schemas.classes import ClassCreateRequest, ClassUpdateRequest
from app.schemas.enrollment import EnrollmentCreateRequest, EnrollmentUpdateRequest
from app.schemas.page import PagedAcademicYears, PagedClasses, PagedEnrollments
from app.services.auth import Principal
from app.services.pagination import pagination_meta


class AcademicService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.academic = AcademicRepository(session)
        self.people = PeopleRepository(session)
        self.teaching = TeachingRepository(session)
        self.attendance = AttendanceRepository(session)
        self.homework = HomeworkRepository(session)
        self.grading = GradingRepository(session)
        self.audit_logs = AuditLogRepository(session)

    async def list_academic_years(self, *, page: int, page_size: int) -> PagedAcademicYears:
        rows, total = await self.academic.list_academic_years(
            offset=(page - 1) * page_size,
            limit=page_size,
        )
        return PagedAcademicYears(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_academic_year(self, academic_year_id: int) -> AcademicYear:
        academic_year = await self.academic.get_academic_year(academic_year_id)
        if academic_year is None:
            raise NotFoundError("Academic year not found", code="ACADEMIC_YEAR_NOT_FOUND")
        return academic_year

    async def get_current_academic_year(self) -> AcademicYear:
        rows = await self.academic.get_current_academic_year(date.today())
        if not rows:
            raise NotFoundError("No current academic year", code="CURRENT_ACADEMIC_YEAR_NOT_FOUND")
        if len(rows) > 1:
            raise ConflictError("Current academic year is ambiguous", code="ACADEMIC_YEAR_OVERLAP")
        return rows[0]

    async def create_academic_year(
        self,
        data: AcademicYearCreateRequest,
        actor: Principal,
    ) -> AcademicYear:
        await self._reject_overlapping_academic_year(data.start_date, data.end_date)
        try:
            academic_year = await self.academic.add_academic_year(
                AcademicYear(
                    name=data.name,
                    start_date=data.start_date,
                    end_date=data.end_date,
                )
            )
        except IntegrityError as exc:
            raise ConflictError("Academic year conflicts with existing data") from exc
        await self._audit(
            "ACADEMIC_YEAR_CREATED", actor, "academic_years", academic_year.academic_year_id
        )
        return academic_year

    async def update_academic_year(
        self,
        academic_year_id: int,
        data: AcademicYearUpdateRequest,
        actor: Principal,
    ) -> AcademicYear:
        academic_year = await self.academic.get_academic_year(academic_year_id, for_update=True)
        if academic_year is None:
            raise NotFoundError("Academic year not found", code="ACADEMIC_YEAR_NOT_FOUND")
        next_start = (
            data.start_date if "start_date" in data.model_fields_set else academic_year.start_date
        )
        next_end = data.end_date if "end_date" in data.model_fields_set else academic_year.end_date
        if next_start >= next_end:
            raise ConflictError(
                "start_date must be before end_date", code="ACADEMIC_YEAR_DATE_ORDER"
            )
        dates_changed = (next_start, next_end) != (academic_year.start_date, academic_year.end_date)
        if dates_changed and await self.academic.academic_year_has_classes(academic_year_id):
            raise ConflictError(
                "Academic year dates cannot change after classes exist",
                code="ACADEMIC_YEAR_IN_USE",
            )
        await self._reject_overlapping_academic_year(
            next_start,
            next_end,
            exclude_id=academic_year_id,
        )
        changes: dict[str, object] = {}
        for field_name, value in (
            ("name", data.name),
            ("start_date", data.start_date),
            ("end_date", data.end_date),
        ):
            if field_name in data.model_fields_set and value != getattr(academic_year, field_name):
                changes[field_name] = {
                    "old": str(getattr(academic_year, field_name)),
                    "new": str(value),
                }
                setattr(academic_year, field_name, value)
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError("Academic year conflicts with existing data") from exc
        await self._audit(
            "ACADEMIC_YEAR_UPDATED",
            actor,
            "academic_years",
            academic_year.academic_year_id,
            {"changes": changes},
        )
        return academic_year

    async def delete_academic_year(self, academic_year_id: int, actor: Principal) -> None:
        academic_year = await self.academic.get_academic_year(academic_year_id, for_update=True)
        if academic_year is None:
            raise NotFoundError("Academic year not found", code="ACADEMIC_YEAR_NOT_FOUND")
        if await self.academic.academic_year_has_classes(academic_year_id):
            raise ConflictError(
                "Academic year is referenced by classes", code="ACADEMIC_YEAR_IN_USE"
            )
        if await self.grading.academic_year_has_student_grades_or_exams(academic_year_id):
            raise ConflictError(
                "Academic year is referenced by grades or exams", code="ACADEMIC_YEAR_IN_USE"
            )
        await self.session.delete(academic_year)
        await self._audit("ACADEMIC_YEAR_DELETED", actor, "academic_years", academic_year_id)

    async def list_classes(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        academic_year_id: int | None,
        teacher_id: int | None,
        grade_level: int | None,
        search: str | None,
        include_deleted: bool,
    ) -> PagedClasses:
        self._require_admin_for_deleted(actor, include_deleted)
        guardian_id, scoped_teacher_id = await self._class_scope(actor)
        rows, total = await self.academic.list_classes(
            offset=(page - 1) * page_size,
            limit=page_size,
            academic_year_id=academic_year_id,
            supervisor_id=scoped_teacher_id if scoped_teacher_id is not None else teacher_id,
            guardian_id=guardian_id,
            grade_level=grade_level,
            search=search,
            include_deleted=include_deleted,
        )
        return PagedClasses(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_class(
        self,
        actor: Principal,
        class_id: int,
        *,
        include_deleted: bool = False,
    ) -> Class:
        self._require_admin_for_deleted(actor, include_deleted)
        class_ = await self.academic.get_class(class_id, include_deleted=include_deleted)
        if class_ is None:
            raise NotFoundError("Class not found", code="CLASS_NOT_FOUND")
        await self._authorize_class_read(actor, class_)
        return class_

    async def create_class(self, data: ClassCreateRequest, actor: Principal) -> Class:
        academic_year = await self.academic.get_academic_year(data.academic_year_id)
        if academic_year is None:
            raise NotFoundError("Academic year not found", code="ACADEMIC_YEAR_NOT_FOUND")
        supervisor = await self.people.get_teacher(data.supervisor_id)
        if supervisor is None:
            raise NotFoundError("Teacher not found", code="TEACHER_NOT_FOUND")
        try:
            class_ = await self.academic.add_class(
                Class(
                    academic_year_id=academic_year.academic_year_id,
                    name=data.name,
                    grade_level=data.grade_level,
                    supervisor_id=supervisor.teacher_id,
                )
            )
        except IntegrityError as exc:
            raise ConflictError(
                "Class name already exists in this academic year", code="CLASS_NAME_CONFLICT"
            ) from exc
        await self._audit("CLASS_CREATED", actor, "classes", class_.class_id)
        return class_

    async def update_class(
        self,
        class_id: int,
        data: ClassUpdateRequest,
        actor: Principal,
    ) -> Class:
        class_ = await self.academic.get_class(class_id, for_update=True)
        if class_ is None:
            raise NotFoundError("Class not found", code="CLASS_NOT_FOUND")
        if "academic_year_id" in data.model_fields_set:
            academic_year = await self.academic.get_academic_year(data.academic_year_id or 0)
            if academic_year is None:
                raise NotFoundError("Academic year not found", code="ACADEMIC_YEAR_NOT_FOUND")
        if "supervisor_id" in data.model_fields_set:
            teacher = await self.people.get_teacher(data.supervisor_id or 0)
            if teacher is None:
                raise NotFoundError("Teacher not found", code="TEACHER_NOT_FOUND")
        if (
            "academic_year_id" in data.model_fields_set
            and data.academic_year_id != class_.academic_year_id
            and await self.academic.class_has_enrollments(class_id)
        ):
            raise ConflictError(
                "Class academic year cannot change after enrollments exist",
                code="CLASS_ACADEMIC_YEAR_IN_USE",
            )
        if (
            "grade_level" in data.model_fields_set
            and data.grade_level != class_.grade_level
            and await self.teaching.class_has_assignments(class_id)
        ):
            raise ConflictError(
                "Class grade level cannot change while assignments exist",
                code="CLASS_GRADE_LEVEL_IN_USE",
            )
        changes: dict[str, object] = {}
        for field_name in ("academic_year_id", "name", "grade_level", "supervisor_id"):
            if field_name in data.model_fields_set:
                value = getattr(data, field_name)
                if value != getattr(class_, field_name):
                    changes[field_name] = {"old": getattr(class_, field_name), "new": value}
                    setattr(class_, field_name, value)
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Class name already exists in this academic year", code="CLASS_NAME_CONFLICT"
            ) from exc
        await self._audit("CLASS_UPDATED", actor, "classes", class_.class_id, {"changes": changes})
        return class_

    async def soft_delete_class(self, class_id: int, actor: Principal) -> None:
        class_ = await self.academic.get_class(class_id, for_update=True)
        if class_ is None:
            raise NotFoundError("Class not found", code="CLASS_NOT_FOUND")
        class_.deleted_at = datetime.now(UTC)
        class_.deleted_by = actor.user.user_id
        await self._audit("CLASS_SOFT_DELETED", actor, "classes", class_.class_id)

    async def restore_class(self, class_id: int, actor: Principal) -> Class:
        class_ = await self.academic.get_class(class_id, include_deleted=True, for_update=True)
        if class_ is None:
            raise NotFoundError("Class not found", code="CLASS_NOT_FOUND")
        if class_.deleted_at is None:
            raise ConflictError("Class is already active", code="CLASS_ALREADY_ACTIVE")
        academic_year = await self.academic.get_academic_year(class_.academic_year_id)
        supervisor = await self.people.get_teacher(class_.supervisor_id)
        if academic_year is None or supervisor is None:
            raise ConflictError(
                "Class dependencies are not active", code="CLASS_DEPENDENCY_INACTIVE"
            )
        class_.deleted_at = None
        class_.deleted_by = None
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Class name already exists in this academic year", code="CLASS_NAME_CONFLICT"
            ) from exc
        await self._audit("CLASS_RESTORED", actor, "classes", class_.class_id)
        return class_

    async def list_class_students(self, actor: Principal, class_id: int):
        class_ = await self.get_class(actor, class_id)
        students = await self.academic.list_class_students(class_.class_id)
        guardian, _ = await self._class_scope(actor)
        if guardian is not None:
            students = [student for student in students if student.guardian_id == guardian]
        return students

    async def list_enrollments(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        student_id: int | None,
        class_id: int | None,
        academic_year_id: int | None,
    ) -> PagedEnrollments:
        guardian_id, teacher_id = await self._class_scope(actor)
        rows, total = await self.academic.list_enrollments(
            offset=(page - 1) * page_size,
            limit=page_size,
            student_id=student_id,
            class_id=class_id,
            academic_year_id=academic_year_id,
            supervisor_id=teacher_id,
            guardian_id=guardian_id,
        )
        return PagedEnrollments(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_enrollment(self, actor: Principal, enrollment_id: int) -> Enrollment:
        enrollment = await self.academic.get_enrollment(enrollment_id)
        if enrollment is None:
            raise NotFoundError("Enrollment not found", code="ENROLLMENT_NOT_FOUND")
        await self._authorize_enrollment_read(actor, enrollment)
        return enrollment

    async def list_student_enrollments(self, actor: Principal, student_id: int) -> list[Enrollment]:
        student = await self.people.get_student(student_id)
        if student is None:
            raise NotFoundError("Student not found", code="STUDENT_NOT_FOUND")
        await self._authorize_student_for_enrollment_read(actor, student)
        return await self.academic.list_student_enrollments(student.student_id)

    async def create_enrollment(
        self,
        data: EnrollmentCreateRequest,
        actor: Principal,
    ) -> Enrollment:
        return await self._create_enrollment(data.student_id, data.class_id, actor)

    async def update_enrollment(
        self,
        enrollment_id: int,
        data: EnrollmentUpdateRequest,
        actor: Principal,
    ) -> Enrollment:
        enrollment = await self.academic.get_enrollment(enrollment_id, for_update=True)
        if enrollment is None:
            raise NotFoundError("Enrollment not found", code="ENROLLMENT_NOT_FOUND")
        student = await self.people.get_student(enrollment.student_id, for_update=True)
        new_class = await self.academic.get_class(data.class_id)
        current_class = await self.academic.get_class(enrollment.class_id)
        if student is None:
            raise ConflictError("Enrollment student is not active", code="STUDENT_INACTIVE")
        if new_class is None or current_class is None:
            raise ConflictError("Enrollment class is not active", code="CLASS_INACTIVE")
        if new_class.academic_year_id != current_class.academic_year_id:
            raise ConflictError(
                "A transfer must stay within the same academic year",
                code="ENROLLMENT_TRANSFER_YEAR_CONFLICT",
            )
        if new_class.class_id == enrollment.class_id:
            return enrollment
        if await self.homework.student_has_homework_for_class(
            student.student_id,
            current_class.class_id,
        ):
            raise ConflictError(
                "Student has homework tracking in the current class",
                code="ENROLLMENT_HOMEWORK_IN_USE",
            )
        enrollment.class_id = new_class.class_id
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Student is already enrolled in this class", code="ENROLLMENT_CONFLICT"
            ) from exc
        await self._audit(
            "ENROLLMENT_TRANSFERRED",
            actor,
            "enrollments",
            enrollment.enrollment_id,
            {"old_class_id": current_class.class_id, "new_class_id": new_class.class_id},
        )
        return enrollment

    async def delete_enrollment(self, enrollment_id: int, actor: Principal) -> None:
        enrollment = await self.academic.get_enrollment(enrollment_id, for_update=True)
        if enrollment is None:
            raise NotFoundError("Enrollment not found", code="ENROLLMENT_NOT_FOUND")
        academic_year = await self.academic.get_academic_year(enrollment.class_.academic_year_id)
        has_attendance = (
            academic_year is not None
            and await self.attendance.has_exception_for_student_academic_year(
                enrollment.student_id,
                academic_year.start_date,
                academic_year.end_date,
            )
        )
        if has_attendance:
            raise ConflictError(
                "Enrollment is referenced by attendance records",
                code="ENROLLMENT_ATTENDANCE_IN_USE",
            )
        if await self.homework.student_has_homework_for_class(
            enrollment.student_id,
            enrollment.class_.class_id,
        ):
            raise ConflictError(
                "Enrollment is referenced by homework tracking",
                code="ENROLLMENT_HOMEWORK_IN_USE",
            )
        await self.academic.delete_enrollment(enrollment)
        await self._audit("ENROLLMENT_DELETED", actor, "enrollments", enrollment_id)

    async def _create_enrollment(
        self, student_id: int, class_id: int, actor: Principal
    ) -> Enrollment:
        student = await self.people.get_student(student_id, for_update=True)
        class_ = await self.academic.get_class(class_id)
        if student is None:
            raise NotFoundError("Student not found", code="STUDENT_NOT_FOUND")
        if class_ is None:
            raise NotFoundError("Class not found", code="CLASS_NOT_FOUND")
        if await self.academic.exists_student_enrollment_in_year(
            student.student_id,
            class_.academic_year_id,
        ):
            raise ConflictError(
                "Student already has an enrollment in this academic year",
                code="ENROLLMENT_ACADEMIC_YEAR_CONFLICT",
            )
        try:
            enrollment = await self.academic.add_enrollment(
                Enrollment(student_id=student.student_id, class_id=class_.class_id)
            )
        except IntegrityError as exc:
            raise ConflictError(
                "Student is already enrolled in this class", code="ENROLLMENT_CONFLICT"
            ) from exc
        await self._audit(
            "ENROLLMENT_CREATED",
            actor,
            "enrollments",
            enrollment.enrollment_id,
            {"student_id": student.student_id, "class_id": class_.class_id},
        )
        return enrollment

    async def _reject_overlapping_academic_year(
        self,
        start_date: date,
        end_date: date,
        *,
        exclude_id: int | None = None,
    ) -> None:
        if await self.academic.find_overlapping_academic_year(
            start_date,
            end_date,
            exclude_id=exclude_id,
        ):
            raise ConflictError(
                "Academic year dates overlap an existing year", code="ACADEMIC_YEAR_OVERLAP"
            )

    async def _class_scope(self, actor: Principal) -> tuple[int | None, int | None]:
        if "classes.manage" in actor.permissions or "enrollments.manage" in actor.permissions:
            return None, None
        guardian = await self.people.get_guardian_by_user(actor.user.user_id)
        if guardian is not None:
            return guardian.guardian_id, None
        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if teacher is not None:
            return None, teacher.teacher_id
        return None, None

    async def _authorize_class_read(self, actor: Principal, class_: Class) -> None:
        guardian_id, teacher_id = await self._class_scope(actor)
        if teacher_id is not None and class_.supervisor_id != teacher_id:
            raise ForbiddenError("Teacher may access only supervised classes")
        if guardian_id is not None:
            students = await self.academic.list_class_students(class_.class_id)
            if not any(student.guardian_id == guardian_id for student in students):
                raise ForbiddenError("Guardian may access only linked students' classes")

    async def _authorize_enrollment_read(self, actor: Principal, enrollment: Enrollment) -> None:
        guardian_id, teacher_id = await self._class_scope(actor)
        if guardian_id is not None and enrollment.student.guardian_id != guardian_id:
            raise ForbiddenError("Guardian may access only linked enrollments")
        if teacher_id is not None and enrollment.class_.supervisor_id != teacher_id:
            raise ForbiddenError("Teacher may access only supervised enrollments")

    async def _authorize_student_for_enrollment_read(self, actor: Principal, student) -> None:
        guardian_id, teacher_id = await self._class_scope(actor)
        if guardian_id is not None and student.guardian_id != guardian_id:
            raise ForbiddenError("Guardian may access only linked enrollments")
        if teacher_id is not None:
            rows, _ = await self.academic.list_enrollments(
                offset=0,
                limit=1,
                student_id=student.student_id,
                class_id=None,
                academic_year_id=None,
                supervisor_id=teacher_id,
                guardian_id=None,
            )
            if not rows:
                raise ForbiddenError("Teacher may access only supervised enrollments")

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
