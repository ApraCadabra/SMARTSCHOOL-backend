"""Business rules for grade definitions, results, and exams."""

from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.grading import Exam, Grade, StudentGrade
from app.repositories.academic import AcademicRepository
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.grading import GradingRepository
from app.repositories.people import PeopleRepository
from app.repositories.teaching import TeachingRepository
from app.schemas.exam import ExamCreateRequest, ExamUpdateRequest
from app.schemas.grade import GradeCreateRequest, GradeUpdateRequest
from app.schemas.page import PagedExams, PagedGrades, PagedStudentGrades
from app.schemas.studentGrade import (
    BulkStudentGradeRequest,
    StudentGradeCreateRequest,
    StudentGradeUpdateRequest,
)
from app.services.auth import Principal
from app.services.notifications import NotificationService
from app.services.pagination import pagination_meta


class GradingService:
    """Apply cross-table validation and row-level grading authorization."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.academic = AcademicRepository(session)
        self.audit_logs = AuditLogRepository(session)
        self.grading = GradingRepository(session)
        self.people = PeopleRepository(session)
        self.teaching = TeachingRepository(session)
        self.notifications = NotificationService(session)

    async def list_grades(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        subject_id: int | None,
        grade_level: int | None,
        search: str | None = None,
        include_deleted: bool,
    ) -> PagedGrades:
        self._require_admin_for_deleted(actor, include_deleted)
        _, teacher = await self._grade_scope(actor)
        rows, total = await self.grading.list_grades(
            offset=(page - 1) * page_size,
            limit=page_size,
            subject_id=subject_id,
            grade_level=grade_level,
            search=search,
            include_deleted=include_deleted,
            teacher_id=teacher,
        )
        return PagedGrades(
            items=rows, meta=pagination_meta(page=page, page_size=page_size, total_items=total)
        )

    async def get_grade(
        self, actor: Principal, grade_id: int, *, include_deleted: bool = False
    ) -> Grade:
        self._require_admin_for_deleted(actor, include_deleted)
        grade = await self.grading.get_grade(grade_id, include_deleted=include_deleted)
        if grade is None or grade.subject.deleted_at is not None:
            raise NotFoundError("Grade not found", code="GRADE_NOT_FOUND")
        await self._authorize_grade_read(actor, grade)
        return grade

    async def create_grade(self, data: GradeCreateRequest, actor: Principal) -> Grade:
        subject = await self._get_active_subject(data.subject_id, for_update=True)
        await self._validate_subject_grade_total(subject.subject_id, Decimal(str(data.value)))
        try:
            grade = await self.grading.add_grade(
                Grade(subject_id=subject.subject_id, name=data.name, value=data.value)
            )
        except IntegrityError as exc:
            raise ConflictError(
                "Grade name already exists for this subject", code="GRADE_NAME_CONFLICT"
            ) from exc
        await self._audit("GRADE_CREATED", actor, "grades", grade.grade_id)
        return grade

    async def update_grade(
        self, grade_id: int, data: GradeUpdateRequest, actor: Principal
    ) -> Grade:
        grade = await self.grading.get_grade(grade_id, for_update=True)
        if grade is None or grade.subject.deleted_at is not None:
            raise NotFoundError("Grade not found", code="GRADE_NOT_FOUND")
        next_subject_id = (
            data.subject_id if "subject_id" in data.model_fields_set else grade.subject_id
        )
        next_subject = await self._get_active_subject(next_subject_id, for_update=True)
        if next_subject_id != grade.subject_id and await self.grading.grade_has_student_grades(
            grade_id
        ):
            raise ConflictError(
                "Grade subject cannot change after student grades exist",
                code="GRADE_SUBJECT_IN_USE",
            )
        next_value = Decimal(str(data.value)) if "value" in data.model_fields_set else grade.value
        if Decimal(str(next_value)) < Decimal(
            str(grade.value)
        ) and await self.grading.grade_has_value_above(grade_id, Decimal(str(next_value))):
            raise ConflictError(
                "Grade maximum cannot be lower than an existing student grade",
                code="GRADE_VALUE_IN_USE",
            )
        await self._validate_subject_grade_total(
            next_subject.subject_id,
            Decimal(str(next_value)),
            exclude_grade_id=grade.grade_id,
        )
        changes: dict[str, object] = {}
        for field_name, value in (
            ("subject_id", next_subject.subject_id),
            ("name", data.name),
            ("value", data.value),
        ):
            if field_name in data.model_fields_set and value != getattr(grade, field_name):
                changes[field_name] = {"old": str(getattr(grade, field_name)), "new": str(value)}
                setattr(grade, field_name, value)
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Grade name already exists for this subject", code="GRADE_NAME_CONFLICT"
            ) from exc
        await self._audit("GRADE_UPDATED", actor, "grades", grade.grade_id, {"changes": changes})
        return grade

    async def soft_delete_grade(self, grade_id: int, actor: Principal) -> None:
        grade = await self.grading.get_grade(grade_id, for_update=True)
        if grade is None:
            raise NotFoundError("Grade not found", code="GRADE_NOT_FOUND")
        grade.deleted_at = datetime.now(UTC)
        grade.deleted_by = actor.user.user_id
        await self._audit("GRADE_SOFT_DELETED", actor, "grades", grade.grade_id)

    async def restore_grade(self, grade_id: int, actor: Principal) -> Grade:
        grade = await self.grading.get_grade(grade_id, include_deleted=True, for_update=True)
        if grade is None:
            raise NotFoundError("Grade not found", code="GRADE_NOT_FOUND")
        if grade.deleted_at is None:
            raise ConflictError("Grade is already active", code="GRADE_ALREADY_ACTIVE")
        await self._get_active_subject(grade.subject_id, for_update=True)
        await self._validate_subject_grade_total(
            grade.subject_id, Decimal(str(grade.value)), exclude_grade_id=grade.grade_id
        )
        grade.deleted_at = None
        grade.deleted_by = None
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Grade name already exists for this subject", code="GRADE_NAME_CONFLICT"
            ) from exc
        await self._audit("GRADE_RESTORED", actor, "grades", grade.grade_id)
        return grade

    async def list_student_grades(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        student_id: int | None,
        subject_id: int | None,
        grade_level: int | None,
        class_id: int | None,
        academic_year_id: int | None,
        semester: int | None,
        include_deleted: bool,
    ) -> PagedStudentGrades:
        self._require_admin_for_deleted(actor, include_deleted)
        guardian, teacher = await self._grade_scope(actor)
        rows, total = await self.grading.list_student_grades(
            offset=(page - 1) * page_size,
            limit=page_size,
            student_id=student_id,
            subject_id=subject_id,
            grade_level=grade_level,
            class_id=class_id,
            academic_year_id=academic_year_id,
            semester=semester,
            grade_id=None,
            include_deleted=include_deleted,
            guardian_id=guardian,
            teacher_id=teacher,
        )
        return PagedStudentGrades(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_student_grade(
        self, actor: Principal, student_grade_id: int, *, include_deleted: bool = False
    ) -> StudentGrade:
        self._require_admin_for_deleted(actor, include_deleted)
        result = await self.grading.get_student_grade(
            student_grade_id, include_deleted=include_deleted
        )
        if result is None:
            raise NotFoundError("Student grade not found", code="STUDENT_GRADE_NOT_FOUND")
        if not include_deleted:
            await self._validate_student_grade_references(result)
        await self._authorize_student_grade(actor, result)
        return result

    async def create_student_grade(
        self, data: StudentGradeCreateRequest, actor: Principal
    ) -> StudentGrade:
        grade, enrollment = await self._student_grade_context(
            grade_id=data.grade_id,
            student_id=data.student_id,
            academic_year_id=data.academic_year_id,
        )
        await self._authorize_grade_write(actor, enrollment.class_id, grade.subject_id)
        self._validate_student_grade_value(data.value, grade.value)
        if await self.grading.find_active_student_grade(
            data.grade_id, data.student_id, data.academic_year_id, data.semester, for_update=True
        ):
            raise ConflictError("Student grade already exists", code="STUDENT_GRADE_CONFLICT")
        try:
            result = await self.grading.add_student_grade(
                StudentGrade(
                    grade_id=data.grade_id,
                    student_id=data.student_id,
                    value=data.value,
                    academic_year_id=data.academic_year_id,
                    semester=data.semester,
                )
            )
        except IntegrityError as exc:
            raise ConflictError(
                "Student grade already exists", code="STUDENT_GRADE_CONFLICT"
            ) from exc
        result.grade = grade
        await self.notifications.notify_student_grade(result, updated=False)
        await self._audit("STUDENT_GRADE_CREATED", actor, "student_grades", result.student_grade_id)
        return result

    async def bulk_save_student_grades(
        self, data: BulkStudentGradeRequest, actor: Principal
    ) -> list[StudentGrade]:
        saved: list[StudentGrade] = []
        for row in data.rows:
            grade, enrollment = await self._student_grade_context(
                grade_id=row.grade_id,
                student_id=row.student_id,
                academic_year_id=row.academic_year_id,
            )
            await self._authorize_grade_write(actor, enrollment.class_id, grade.subject_id)
            self._validate_student_grade_value(row.value, grade.value)
            existing = await self.grading.find_active_student_grade(
                row.grade_id,
                row.student_id,
                row.academic_year_id,
                row.semester,
                for_update=True,
            )
            if existing is None:
                try:
                    existing = await self.grading.add_student_grade(
                        StudentGrade(
                            grade_id=row.grade_id,
                            student_id=row.student_id,
                            value=row.value,
                            academic_year_id=row.academic_year_id,
                            semester=row.semester,
                        )
                    )
                except IntegrityError as exc:
                    raise ConflictError(
                        "Student grade already exists", code="STUDENT_GRADE_CONFLICT"
                    ) from exc
                existing.grade = grade
                await self.notifications.notify_student_grade(existing, updated=False)
                await self._audit(
                    "STUDENT_GRADE_CREATED", actor, "student_grades", existing.student_grade_id
                )
            else:
                previous = existing.value
                existing.value = row.value
                if previous != row.value:
                    await self.session.flush()
                    await self.notifications.notify_student_grade(existing, updated=True)
                    await self._audit(
                        "STUDENT_GRADE_UPDATED",
                        actor,
                        "student_grades",
                        existing.student_grade_id,
                        {"old_value": str(previous), "new_value": str(row.value)},
                    )
            saved.append(existing)
        return saved

    async def update_student_grade(
        self, student_grade_id: int, data: StudentGradeUpdateRequest, actor: Principal
    ) -> StudentGrade:
        result = await self.grading.get_student_grade(student_grade_id, for_update=True)
        if result is None:
            raise NotFoundError("Student grade not found", code="STUDENT_GRADE_NOT_FOUND")
        grade, enrollment = await self._student_grade_context(
            grade_id=result.grade_id,
            student_id=result.student_id,
            academic_year_id=result.academic_year_id,
        )
        await self._authorize_grade_write(actor, enrollment.class_id, grade.subject_id)
        next_value = data.value if "value" in data.model_fields_set else result.value
        next_semester = data.semester if "semester" in data.model_fields_set else result.semester
        self._validate_student_grade_value(next_value, grade.value)
        duplicate = await self.grading.find_active_student_grade(
            result.grade_id,
            result.student_id,
            result.academic_year_id,
            next_semester,
            exclude_student_grade_id=result.student_grade_id,
            for_update=True,
        )
        if duplicate is not None:
            raise ConflictError("Student grade already exists", code="STUDENT_GRADE_CONFLICT")
        changes: dict[str, object] = {}
        for field_name, value in (("value", next_value), ("semester", next_semester)):
            if field_name in data.model_fields_set and value != getattr(result, field_name):
                changes[field_name] = {"old": str(getattr(result, field_name)), "new": str(value)}
                setattr(result, field_name, value)
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Student grade already exists", code="STUDENT_GRADE_CONFLICT"
            ) from exc
        if changes:
            await self.notifications.notify_student_grade(result, updated=True)
        await self._audit(
            "STUDENT_GRADE_UPDATED",
            actor,
            "student_grades",
            result.student_grade_id,
            {"changes": changes},
        )
        return result

    async def soft_delete_student_grade(self, student_grade_id: int, actor: Principal) -> None:
        result = await self.grading.get_student_grade(student_grade_id, for_update=True)
        if result is None:
            raise NotFoundError("Student grade not found", code="STUDENT_GRADE_NOT_FOUND")
        grade, enrollment = await self._student_grade_context(
            grade_id=result.grade_id,
            student_id=result.student_id,
            academic_year_id=result.academic_year_id,
        )
        await self._authorize_grade_write(actor, enrollment.class_id, grade.subject_id)
        result.deleted_at = datetime.now(UTC)
        result.deleted_by = actor.user.user_id
        await self._audit(
            "STUDENT_GRADE_SOFT_DELETED", actor, "student_grades", result.student_grade_id
        )

    async def restore_student_grade(self, student_grade_id: int, actor: Principal) -> StudentGrade:
        result = await self.grading.get_student_grade(
            student_grade_id, include_deleted=True, for_update=True
        )
        if result is None:
            raise NotFoundError("Student grade not found", code="STUDENT_GRADE_NOT_FOUND")
        if result.deleted_at is None:
            raise ConflictError(
                "Student grade is already active", code="STUDENT_GRADE_ALREADY_ACTIVE"
            )
        grade, enrollment = await self._student_grade_context(
            grade_id=result.grade_id,
            student_id=result.student_id,
            academic_year_id=result.academic_year_id,
        )
        await self._authorize_grade_write(actor, enrollment.class_id, grade.subject_id)
        self._validate_student_grade_value(result.value, grade.value)
        if await self.grading.find_active_student_grade(
            result.grade_id,
            result.student_id,
            result.academic_year_id,
            result.semester,
            exclude_student_grade_id=result.student_grade_id,
            for_update=True,
        ):
            raise ConflictError("Student grade already exists", code="STUDENT_GRADE_CONFLICT")
        result.deleted_at = None
        result.deleted_by = None
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Student grade already exists", code="STUDENT_GRADE_CONFLICT"
            ) from exc
        await self._audit(
            "STUDENT_GRADE_RESTORED", actor, "student_grades", result.student_grade_id
        )
        return result

    async def list_exams(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        academic_year_id: int | None,
        semester: int | None,
        subject_id: int | None,
        grade_level: int | None,
        class_id: int | None,
        include_deleted: bool,
    ) -> PagedExams:
        self._require_admin_for_deleted(actor, include_deleted)
        guardian, _ = await self._grade_scope(actor)
        rows, total = await self.grading.list_exams(
            offset=(page - 1) * page_size,
            limit=page_size,
            academic_year_id=academic_year_id,
            semester=semester,
            subject_id=subject_id,
            grade_level=grade_level,
            class_id=class_id,
            include_deleted=include_deleted,
            guardian_id=guardian,
        )
        return PagedExams(
            items=rows, meta=pagination_meta(page=page, page_size=page_size, total_items=total)
        )

    async def get_exam(
        self, actor: Principal, exam_id: int, *, include_deleted: bool = False
    ) -> Exam:
        self._require_admin_for_deleted(actor, include_deleted)
        exam = await self.grading.get_exam(exam_id, include_deleted=include_deleted)
        if exam is None or (not include_deleted and not await self._grade_is_active(exam.grade_id)):
            raise NotFoundError("Exam not found", code="EXAM_NOT_FOUND")
        await self._authorize_exam_read(actor, exam)
        return exam

    async def create_exam(self, data: ExamCreateRequest, actor: Principal) -> Exam:
        grade = await self._get_active_grade(data.grade_id, for_update=True)
        academic_year = await self._get_academic_year(data.academic_year_id, for_update=True)
        self._validate_exam_date(data.date, academic_year.start_date, academic_year.end_date)
        exam = await self.grading.add_exam(
            Exam(
                grade_id=grade.grade_id,
                date=data.date,
                semester=data.semester,
                academic_year_id=academic_year.academic_year_id,
            )
        )
        exam.grade = grade
        await self.notifications.notify_exam(exam, updated=False)
        await self._audit("EXAM_CREATED", actor, "exams", exam.exam_id)
        return exam

    async def update_exam(self, exam_id: int, data: ExamUpdateRequest, actor: Principal) -> Exam:
        exam = await self.grading.get_exam(exam_id, for_update=True)
        if exam is None:
            raise NotFoundError("Exam not found", code="EXAM_NOT_FOUND")
        next_grade_id = data.grade_id if "grade_id" in data.model_fields_set else exam.grade_id
        next_year_id = (
            data.academic_year_id
            if "academic_year_id" in data.model_fields_set
            else exam.academic_year_id
        )
        next_grade = await self._get_active_grade(next_grade_id, for_update=True)
        year = await self._get_academic_year(next_year_id, for_update=True)
        next_date = data.date if "date" in data.model_fields_set else exam.date
        self._validate_exam_date(next_date, year.start_date, year.end_date)
        changes: dict[str, object] = {}
        for field_name, value in (
            ("grade_id", next_grade_id),
            ("date", next_date),
            ("semester", data.semester),
            ("academic_year_id", next_year_id),
        ):
            if field_name in data.model_fields_set and value != getattr(exam, field_name):
                changes[field_name] = {"old": str(getattr(exam, field_name)), "new": str(value)}
                setattr(exam, field_name, value)
        await self.session.flush()
        if changes:
            exam.grade = next_grade
            await self.notifications.notify_exam(exam, updated=True)
        await self._audit("EXAM_UPDATED", actor, "exams", exam.exam_id, {"changes": changes})
        return exam

    async def soft_delete_exam(self, exam_id: int, actor: Principal) -> None:
        exam = await self.grading.get_exam(exam_id, for_update=True)
        if exam is None:
            raise NotFoundError("Exam not found", code="EXAM_NOT_FOUND")
        exam.deleted_at = datetime.now(UTC)
        exam.deleted_by = actor.user.user_id
        await self._audit("EXAM_SOFT_DELETED", actor, "exams", exam.exam_id)

    async def restore_exam(self, exam_id: int, actor: Principal) -> Exam:
        exam = await self.grading.get_exam(exam_id, include_deleted=True, for_update=True)
        if exam is None:
            raise NotFoundError("Exam not found", code="EXAM_NOT_FOUND")
        if exam.deleted_at is None:
            raise ConflictError("Exam is already active", code="EXAM_ALREADY_ACTIVE")
        await self._get_active_grade(exam.grade_id, for_update=True)
        year = await self._get_academic_year(exam.academic_year_id, for_update=True)
        self._validate_exam_date(exam.date, year.start_date, year.end_date)
        exam.deleted_at = None
        exam.deleted_by = None
        await self._audit("EXAM_RESTORED", actor, "exams", exam.exam_id)
        return exam

    async def _get_active_subject(self, subject_id: int, *, for_update: bool = False):
        subject = await self.teaching.get_subject(subject_id, for_update=for_update)
        if subject is None:
            raise NotFoundError("Subject not found", code="SUBJECT_NOT_FOUND")
        return subject

    async def _get_active_grade(self, grade_id: int, *, for_update: bool = False) -> Grade:
        grade = await self.grading.get_grade(grade_id, for_update=for_update)
        if grade is None or grade.subject.deleted_at is not None:
            raise NotFoundError("Grade not found", code="GRADE_NOT_FOUND")
        return grade

    async def _get_academic_year(self, academic_year_id: int, *, for_update: bool = False):
        year = await self.academic.get_academic_year(academic_year_id, for_update=for_update)
        if year is None:
            raise NotFoundError("Academic year not found", code="ACADEMIC_YEAR_NOT_FOUND")
        return year

    async def _student_grade_context(
        self, *, grade_id: int, student_id: int, academic_year_id: int
    ):
        grade = await self._get_active_grade(grade_id, for_update=True)
        student = await self.people.get_student(student_id, for_update=True)
        if student is None:
            raise NotFoundError("Student not found", code="STUDENT_NOT_FOUND")
        await self._get_academic_year(academic_year_id, for_update=True)
        enrollments = await self.grading.list_student_enrollments_in_year(
            student_id, academic_year_id
        )
        if len(enrollments) != 1:
            raise ConflictError(
                "Student must have exactly one enrollment in the academic year",
                code="STUDENT_ENROLLMENT_REQUIRED",
            )
        enrollment = enrollments[0]
        if enrollment.class_.grade_level != grade.subject.grade_level:
            raise ConflictError(
                "Student class grade level does not match the grade subject",
                code="STUDENT_GRADE_LEVEL_MISMATCH",
            )
        return grade, enrollment

    async def _validate_student_grade_references(self, result: StudentGrade) -> None:
        await self._student_grade_context(
            grade_id=result.grade_id,
            student_id=result.student_id,
            academic_year_id=result.academic_year_id,
        )

    async def _authorize_grade_write(
        self, actor: Principal, class_id: int, subject_id: int
    ) -> None:
        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if teacher is None:
            return
        if not await self.grading.teacher_teaches_subject_in_class(
            teacher_id=teacher.teacher_id, class_id=class_id, subject_id=subject_id
        ):
            raise ForbiddenError("Teacher may grade only assigned class subjects")

    async def _authorize_grade_read(self, actor: Principal, grade: Grade) -> None:
        _, teacher = await self._grade_scope(actor)
        if teacher is not None and not await self.grading.teacher_teaches_subject(
            teacher_id=teacher, subject_id=grade.subject_id
        ):
            raise ForbiddenError("Teacher may access only assigned subject grades")

    async def _authorize_student_grade(self, actor: Principal, result: StudentGrade) -> None:
        guardian, teacher = await self._grade_scope(actor)
        if guardian is not None and result.student.guardian_id != guardian:
            raise ForbiddenError("Guardian may access only linked student grades")
        if teacher is not None:
            enrollment = await self.grading.get_student_enrollment_in_year(
                result.student_id, result.academic_year_id
            )
            if enrollment is None or not await self.grading.teacher_teaches_subject_in_class(
                teacher_id=teacher, class_id=enrollment.class_id, subject_id=result.grade.subject_id
            ):
                raise ForbiddenError("Teacher may access only assigned student grades")

    async def _authorize_exam_read(self, actor: Principal, exam: Exam) -> None:
        guardian, _ = await self._grade_scope(actor)
        if guardian is not None and not await self.grading.guardian_has_student_for_exam(
            guardian_id=guardian,
            academic_year_id=exam.academic_year_id,
            grade_level=exam.grade.subject.grade_level,
        ):
            raise ForbiddenError("Guardian may access only exams for linked students")

    async def _grade_scope(self, actor: Principal) -> tuple[int | None, int | None]:
        guardian = await self.people.get_guardian_by_user(actor.user.user_id)
        if guardian is not None:
            return guardian.guardian_id, None
        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if teacher is not None:
            return None, teacher.teacher_id
        return None, None

    async def _validate_subject_grade_total(
        self, subject_id: int, value: Decimal, *, exclude_grade_id: int | None = None
    ) -> None:
        current = await self.grading.grade_value_total(
            subject_id, exclude_grade_id=exclude_grade_id
        )
        if current + value > Decimal(str((await self._get_active_subject(subject_id)).total_grade)):
            raise ConflictError(
                "Grade values exceed the subject total grade", code="GRADE_TOTAL_EXCEEDED"
            )

    @staticmethod
    def _validate_student_grade_value(value: object, maximum: object) -> None:
        if Decimal(str(value)) > Decimal(str(maximum)):
            raise ConflictError(
                "Student grade value exceeds the grade maximum", code="STUDENT_GRADE_VALUE_EXCEEDED"
            )

    @staticmethod
    def _validate_exam_date(exam_date: date, start_date: date, end_date: date) -> None:
        if not start_date <= exam_date <= end_date:
            raise ConflictError(
                "Exam date must fall within the academic year",
                code="EXAM_DATE_OUTSIDE_ACADEMIC_YEAR",
            )

    async def _grade_is_active(self, grade_id: int) -> bool:
        return await self.grading.get_grade(grade_id) is not None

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
