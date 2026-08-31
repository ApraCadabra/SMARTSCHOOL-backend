"""Attendance rules for the exception-only daily attendance model."""

from datetime import date, time

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import AttendanceStatus
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.academic import Class
from app.models.attendance import AttendanceException
from app.models.people import Student
from app.repositories.academic import AcademicRepository
from app.repositories.attendance import AttendanceRepository
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.people import PeopleRepository
from app.schemas.absence import (
    AttendanceExceptionCreateRequest,
    AttendanceExceptionUpdateRequest,
    ClassAttendance,
    CompleteAttendanceStatus,
    DailyAttendanceSubmitRequest,
    StudentAttendanceStatus,
    validate_attendance_values,
)
from app.schemas.page import PagedAttendanceExceptions
from app.services.auth import Principal
from app.services.pagination import pagination_meta


class AttendanceService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.academic = AcademicRepository(session)
        self.attendance = AttendanceRepository(session)
        self.audit_logs = AuditLogRepository(session)
        self.people = PeopleRepository(session)

    async def list_exceptions(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        student_id: int | None,
        date_from: date | None,
        date_to: date | None,
    ) -> PagedAttendanceExceptions:
        self._validate_date_range(date_from, date_to)
        guardian_id, supervisor_id = await self._attendance_scope(actor)
        rows, total = await self.attendance.list_exceptions(
            offset=(page - 1) * page_size,
            limit=page_size,
            student_id=student_id,
            date_from=date_from,
            date_to=date_to,
            guardian_id=guardian_id,
            supervisor_id=supervisor_id,
        )
        return PagedAttendanceExceptions(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_exception(
        self,
        actor: Principal,
        attendance_exception_id: int,
    ) -> AttendanceException:
        exception = await self.attendance.get_exception(attendance_exception_id)
        if exception is None or exception.student.deleted_at is not None:
            raise NotFoundError(
                "Attendance exception not found", code="ATTENDANCE_EXCEPTION_NOT_FOUND"
            )
        await self._authorize_student_attendance_read(actor, exception.student, exception.date)
        return exception

    async def create_exception_override(
        self,
        data: AttendanceExceptionCreateRequest,
        actor: Principal,
    ) -> AttendanceException:
        await self._require_attendance_override(actor)
        student = await self.people.get_student(data.student_id, for_update=True)
        if student is None:
            raise NotFoundError("Student not found", code="STUDENT_NOT_FOUND")
        await self._require_student_enrollment_for_date(student.student_id, data.date)
        try:
            exception = await self.attendance.add_exception(
                AttendanceException(
                    student_id=student.student_id,
                    date=data.date,
                    status=data.status,
                    reason=data.reason,
                    arrival_time=data.arrival_time,
                    updated_by_id=actor.user.user_id,
                )
            )
        except IntegrityError as exc:
            raise ConflictError(
                "Attendance exception already exists for this student and date",
                code="ATTENDANCE_EXCEPTION_CONFLICT",
            ) from exc
        await self._audit_exception("ATTENDANCE_EXCEPTION_CREATED", actor, exception)
        return exception

    async def update_exception_override(
        self,
        attendance_exception_id: int,
        data: AttendanceExceptionUpdateRequest,
        actor: Principal,
    ) -> AttendanceException:
        await self._require_attendance_override(actor)
        exception = await self.attendance.get_exception(attendance_exception_id)
        if exception is None or exception.student.deleted_at is not None:
            raise NotFoundError(
                "Attendance exception not found", code="ATTENDANCE_EXCEPTION_NOT_FOUND"
            )
        student = await self.people.get_student(exception.student_id, for_update=True)
        if student is None:
            raise NotFoundError("Student not found", code="STUDENT_NOT_FOUND")
        exception = await self.attendance.get_exception(attendance_exception_id, for_update=True)
        if exception is None:
            raise NotFoundError(
                "Attendance exception not found", code="ATTENDANCE_EXCEPTION_NOT_FOUND"
            )
        await self._require_student_enrollment_for_date(exception.student_id, exception.date)
        next_status = data.status if "status" in data.model_fields_set else exception.status
        next_reason = data.reason if "reason" in data.model_fields_set else exception.reason
        next_arrival_time = (
            data.arrival_time if "arrival_time" in data.model_fields_set else exception.arrival_time
        )
        self._validate_exception_values(next_status, next_reason, next_arrival_time)
        previous = self._exception_values(exception)
        exception.status = next_status
        exception.reason = next_reason
        exception.arrival_time = next_arrival_time
        exception.updated_by_id = actor.user.user_id
        await self.session.flush()
        await self._audit_exception(
            "ATTENDANCE_EXCEPTION_UPDATED",
            actor,
            exception,
            {"old": previous, "new": self._exception_values(exception)},
        )
        return exception

    async def delete_exception_override(
        self,
        attendance_exception_id: int,
        actor: Principal,
    ) -> None:
        await self._require_attendance_override(actor)
        exception = await self.attendance.get_exception(attendance_exception_id)
        if exception is None or exception.student.deleted_at is not None:
            raise NotFoundError(
                "Attendance exception not found", code="ATTENDANCE_EXCEPTION_NOT_FOUND"
            )
        student = await self.people.get_student(exception.student_id, for_update=True)
        if student is None:
            raise NotFoundError("Student not found", code="STUDENT_NOT_FOUND")
        exception = await self.attendance.get_exception(attendance_exception_id, for_update=True)
        if exception is None:
            raise NotFoundError(
                "Attendance exception not found", code="ATTENDANCE_EXCEPTION_NOT_FOUND"
            )
        previous = self._exception_values(exception)
        await self.attendance.delete_exception(exception)
        await self._audit(
            "ATTENDANCE_EXCEPTION_DELETED",
            actor,
            exception.attendance_exception_id,
            {"old": previous, "result": "PRESENT"},
        )

    async def get_class_attendance(
        self,
        actor: Principal,
        class_id: int,
        attendance_date: date,
    ) -> ClassAttendance:
        class_ = await self._require_active_class_for_date(class_id, attendance_date)
        await self._authorize_class_attendance_read(actor, class_)
        students = await self.academic.list_class_students(class_.class_id)
        exceptions = await self.attendance.list_exceptions_for_class_date(
            class_.class_id,
            attendance_date,
        )
        return self._class_attendance_response(class_, attendance_date, students, exceptions)

    async def submit_class_attendance(
        self,
        class_id: int,
        data: DailyAttendanceSubmitRequest,
        actor: Principal,
    ) -> ClassAttendance:
        class_ = await self._require_active_class_for_date(class_id, data.date, for_update=True)
        await self._authorize_class_attendance_write(actor, class_)
        students = await self.academic.list_class_students(class_.class_id, for_update=True)
        students_by_id = {student.student_id: student for student in students}
        requested_by_student = {row.student_id: row for row in data.exceptions}
        invalid_student_ids = set(requested_by_student) - set(students_by_id)
        if invalid_student_ids:
            raise ConflictError(
                "Every attendance exception must belong to a student enrolled in the class",
                code="ATTENDANCE_CLASS_ENROLLMENT_REQUIRED",
            )
        existing = await self.attendance.list_exceptions_for_class_date(
            class_.class_id,
            data.date,
            for_update=True,
        )
        existing_by_student = {row.student_id: row for row in existing}

        for student_id, exception in existing_by_student.items():
            request = requested_by_student.pop(student_id, None)
            if request is None:
                previous = self._exception_values(exception)
                await self.attendance.delete_exception(exception)
                await self._audit(
                    "ATTENDANCE_EXCEPTION_DELETED",
                    actor,
                    exception.attendance_exception_id,
                    {"old": previous, "result": "PRESENT", "source": "DAILY_SUBMISSION"},
                )
                continue
            previous = self._exception_values(exception)
            exception.status = request.status
            exception.reason = request.reason
            exception.arrival_time = request.arrival_time
            exception.updated_by_id = actor.user.user_id
            await self.session.flush()
            await self._audit_exception(
                "ATTENDANCE_EXCEPTION_UPDATED",
                actor,
                exception,
                {
                    "old": previous,
                    "new": self._exception_values(exception),
                    "source": "DAILY_SUBMISSION",
                },
            )

        for student_id, request in requested_by_student.items():
            exception = await self.attendance.add_exception(
                AttendanceException(
                    student_id=student_id,
                    date=data.date,
                    status=request.status,
                    reason=request.reason,
                    arrival_time=request.arrival_time,
                    updated_by_id=actor.user.user_id,
                )
            )
            await self._audit_exception(
                "ATTENDANCE_EXCEPTION_CREATED",
                actor,
                exception,
                {"source": "DAILY_SUBMISSION"},
            )

        current_exceptions = await self.attendance.list_exceptions_for_class_date(
            class_.class_id,
            data.date,
        )
        return self._class_attendance_response(class_, data.date, students, current_exceptions)

    async def list_student_attendance(
        self,
        actor: Principal,
        student_id: int,
        *,
        date_from: date | None,
        date_to: date | None,
    ) -> list[StudentAttendanceStatus]:
        self._validate_date_range(date_from, date_to)
        student = await self.people.get_student(student_id)
        if student is None:
            raise NotFoundError("Student not found", code="STUDENT_NOT_FOUND")
        await self._authorize_student_attendance_read(actor, student, None)
        _, supervisor_id = await self._attendance_scope(actor)
        exceptions = await self.attendance.list_exceptions_for_student(
            student.student_id,
            date_from=date_from,
            date_to=date_to,
            supervisor_id=supervisor_id,
        )
        return [self._status_from_exception(exception) for exception in exceptions]

    async def _require_active_class_for_date(
        self,
        class_id: int,
        attendance_date: date,
        *,
        for_update: bool = False,
    ) -> Class:
        class_ = await self.academic.get_class(class_id, for_update=for_update)
        if class_ is None:
            raise NotFoundError("Class not found", code="CLASS_NOT_FOUND")
        if not (
            class_.academic_year.start_date <= attendance_date <= class_.academic_year.end_date
        ):
            raise ConflictError(
                "Attendance date must fall within the class academic year",
                code="ATTENDANCE_DATE_OUTSIDE_ACADEMIC_YEAR",
            )
        return class_

    async def _require_student_enrollment_for_date(
        self, student_id: int, attendance_date: date
    ) -> None:
        if (
            await self.attendance.find_enrollment_for_student_date(student_id, attendance_date)
            is None
        ):
            raise ConflictError(
                "Student must be enrolled for the attendance date",
                code="ATTENDANCE_ENROLLMENT_REQUIRED",
            )

    async def _attendance_scope(self, actor: Principal) -> tuple[int | None, int | None]:
        guardian = await self.people.get_guardian_by_user(actor.user.user_id)
        if guardian is not None:
            return guardian.guardian_id, None
        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if teacher is not None:
            return None, teacher.teacher_id
        return None, None

    async def _authorize_class_attendance_read(self, actor: Principal, class_: Class) -> None:
        guardian, teacher = await self._attendance_scope(actor)
        if guardian is not None:
            raise ForbiddenError("Guardians cannot access an entire class attendance roster")
        if teacher is not None and class_.supervisor_id != teacher:
            raise ForbiddenError("Teacher may access only supervised class attendance")

    async def _authorize_class_attendance_write(self, actor: Principal, class_: Class) -> None:
        if actor.user.role.name == "Admin":
            return

        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if teacher is None or class_.supervisor_id != teacher.teacher_id:
            raise ForbiddenError(
                "Only the class supervisor or an administrator may submit class attendance"
            )

    async def _authorize_student_attendance_read(
        self,
        actor: Principal,
        student: Student,
        attendance_date: date | None,
    ) -> None:
        guardian, teacher = await self._attendance_scope(actor)
        if guardian is not None and student.guardian_id != guardian:
            raise ForbiddenError("Guardians may access only linked students' attendance")
        if teacher is not None:
            if attendance_date is not None:
                enrollment = await self.attendance.find_enrollment_for_student_date(
                    student.student_id,
                    attendance_date,
                )
                if enrollment is None or enrollment.class_.supervisor_id != teacher:
                    raise ForbiddenError("Teacher may access only supervised students' attendance")
            else:
                rows, _ = await self.academic.list_enrollments(
                    offset=0,
                    limit=1,
                    student_id=student.student_id,
                    class_id=None,
                    academic_year_id=None,
                    supervisor_id=teacher,
                    guardian_id=None,
                )
                if not rows:
                    raise ForbiddenError("Teacher may access only supervised students' attendance")

    async def _require_attendance_override(self, actor: Principal) -> None:
        guardian, teacher = await self._attendance_scope(actor)
        if guardian is not None or teacher is not None:
            raise ForbiddenError(
                "Only administrative callers can use attendance override endpoints"
            )

    @staticmethod
    def _validate_date_range(date_from: date | None, date_to: date | None) -> None:
        if date_from is not None and date_to is not None and date_from > date_to:
            raise ConflictError("date_from must not be after date_to", code="ATTENDANCE_DATE_RANGE")

    @staticmethod
    def _validate_exception_values(
        status: AttendanceStatus,
        reason: str | None,
        arrival_time: time | None,
    ) -> None:
        try:
            validate_attendance_values(status, reason, arrival_time)
        except ValueError as exc:
            raise ConflictError(str(exc), code="ATTENDANCE_EXCEPTION_INVALID") from exc

    @classmethod
    def _class_attendance_response(
        cls,
        class_: Class,
        attendance_date: date,
        students: list[Student],
        exceptions: list[AttendanceException],
    ) -> ClassAttendance:
        exceptions_by_student = {exception.student_id: exception for exception in exceptions}
        return ClassAttendance(
            class_id=class_.class_id,
            date=attendance_date,
            students=[
                cls._status_from_exception(
                    exceptions_by_student.get(student.student_id),
                    student.student_id,
                    attendance_date,
                )
                for student in students
            ],
        )

    @staticmethod
    def _status_from_exception(
        exception: AttendanceException | None,
        student_id: int | None = None,
        attendance_date: date | None = None,
    ) -> StudentAttendanceStatus:
        if exception is None:
            assert student_id is not None and attendance_date is not None
            return StudentAttendanceStatus(
                student_id=student_id,
                date=attendance_date,
                status=CompleteAttendanceStatus.PRESENT,
            )
        return StudentAttendanceStatus(
            student_id=exception.student_id,
            date=exception.date,
            status=exception.status,
            reason=exception.reason,
            arrival_time=exception.arrival_time,
            attendance_exception_id=exception.attendance_exception_id,
        )

    @staticmethod
    def _exception_values(exception: AttendanceException) -> dict[str, object]:
        return {
            "student_id": exception.student_id,
            "date": exception.date.isoformat(),
            "status": exception.status,
            "reason": exception.reason,
            "arrival_time": exception.arrival_time.isoformat() if exception.arrival_time else None,
        }

    async def _audit_exception(
        self,
        action: str,
        actor: Principal,
        exception: AttendanceException,
        details: dict[str, object] | None = None,
    ) -> None:
        payload = {"new": self._exception_values(exception)}
        if details:
            payload.update(details)
        await self._audit(action, actor, exception.attendance_exception_id, payload)

    async def _audit(
        self,
        action: str,
        actor: Principal,
        attendance_exception_id: int,
        details: dict[str, object] | None = None,
    ) -> None:
        await self.audit_logs.add(
            action=action,
            user_id=actor.user.user_id,
            table_name="attendance_exceptions",
            foreign_key_id=attendance_exception_id,
            details=details,
        )
