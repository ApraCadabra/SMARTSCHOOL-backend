"""Attendance persistence queries; policy is handled by AttendanceService."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.academic import AcademicYear, Class, Enrollment
from app.models.attendance import AttendanceException
from app.models.people import Student


class AttendanceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_exception(
        self,
        attendance_exception_id: int,
        *,
        for_update: bool = False,
    ) -> AttendanceException | None:
        statement = (
            select(AttendanceException)
            .where(AttendanceException.attendance_exception_id == attendance_exception_id)
            .options(selectinload(AttendanceException.student))
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def get_exception_for_student_date(
        self,
        student_id: int,
        attendance_date: date,
        *,
        for_update: bool = False,
    ) -> AttendanceException | None:
        statement = (
            select(AttendanceException)
            .where(
                AttendanceException.student_id == student_id,
                AttendanceException.date == attendance_date,
            )
            .options(selectinload(AttendanceException.student))
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_exceptions(
        self,
        *,
        offset: int,
        limit: int,
        student_id: int | None,
        date_from: date | None,
        date_to: date | None,
        guardian_id: int | None,
        supervisor_id: int | None,
    ) -> tuple[list[AttendanceException], int]:
        filters = [Student.deleted_at.is_(None)]
        if student_id is not None:
            filters.append(AttendanceException.student_id == student_id)
        if date_from is not None:
            filters.append(AttendanceException.date >= date_from)
        if date_to is not None:
            filters.append(AttendanceException.date <= date_to)
        if guardian_id is not None:
            filters.append(Student.guardian_id == guardian_id)
        statement = select(AttendanceException).join(AttendanceException.student).where(*filters)
        count_statement = (
            select(func.count(func.distinct(AttendanceException.attendance_exception_id)))
            .join(AttendanceException.student)
            .where(*filters)
        )
        if supervisor_id is not None:
            scope_filters = [
                Class.supervisor_id == supervisor_id,
                Class.deleted_at.is_(None),
                AcademicYear.start_date <= AttendanceException.date,
                AcademicYear.end_date >= AttendanceException.date,
            ]
            statement = (
                statement.join(Student.enrollments)
                .join(Enrollment.class_)
                .join(Class.academic_year)
                .where(*scope_filters)
            )
            count_statement = (
                count_statement.join(Student.enrollments)
                .join(Enrollment.class_)
                .join(Class.academic_year)
                .where(*scope_filters)
            )

        statement = (
            statement.distinct()
            .options(selectinload(AttendanceException.student))
            .order_by(
                AttendanceException.date.desc(), AttendanceException.attendance_exception_id.desc()
            )
            .offset(offset)
            .limit(limit)
        )
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count_statement)) or 0),
        )

    async def list_exceptions_for_class_date(
        self,
        class_id: int,
        attendance_date: date,
        *,
        for_update: bool = False,
    ) -> list[AttendanceException]:
        statement = (
            select(AttendanceException)
            .join(AttendanceException.student)
            .join(Student.enrollments)
            .where(
                Enrollment.class_id == class_id,
                AttendanceException.date == attendance_date,
            )
            .options(selectinload(AttendanceException.student))
            .order_by(AttendanceException.student_id)
        )
        if for_update:
            statement = statement.with_for_update()
        return list((await self.session.scalars(statement)).all())

    async def list_exceptions_for_student(
        self,
        student_id: int,
        *,
        date_from: date | None,
        date_to: date | None,
        supervisor_id: int | None = None,
    ) -> list[AttendanceException]:
        filters = [AttendanceException.student_id == student_id]
        if date_from is not None:
            filters.append(AttendanceException.date >= date_from)
        if date_to is not None:
            filters.append(AttendanceException.date <= date_to)
        statement = select(AttendanceException).where(*filters)
        if supervisor_id is not None:
            statement = (
                statement.join(AttendanceException.student)
                .join(Student.enrollments)
                .join(Enrollment.class_)
                .join(Class.academic_year)
                .where(
                    Class.supervisor_id == supervisor_id,
                    Class.deleted_at.is_(None),
                    AcademicYear.start_date <= AttendanceException.date,
                    AcademicYear.end_date >= AttendanceException.date,
                )
            )
        statement = statement.order_by(
            AttendanceException.date.desc(),
            AttendanceException.attendance_exception_id.desc(),
        )
        return list((await self.session.scalars(statement)).all())

    async def find_enrollment_for_student_date(
        self,
        student_id: int,
        attendance_date: date,
    ) -> Enrollment | None:
        return await self.session.scalar(
            select(Enrollment)
            .join(Enrollment.class_)
            .join(Class.academic_year)
            .join(Enrollment.student)
            .where(
                Enrollment.student_id == student_id,
                AcademicYear.start_date <= attendance_date,
                AcademicYear.end_date >= attendance_date,
                Class.deleted_at.is_(None),
                Student.deleted_at.is_(None),
            )
            .options(selectinload(Enrollment.class_), selectinload(Enrollment.student))
        )

    async def has_exception_for_student_academic_year(
        self,
        student_id: int,
        start_date: date,
        end_date: date,
    ) -> bool:
        return (
            await self.session.scalar(
                select(AttendanceException.attendance_exception_id)
                .where(
                    AttendanceException.student_id == student_id,
                    AttendanceException.date >= start_date,
                    AttendanceException.date <= end_date,
                )
                .limit(1)
            )
        ) is not None

    async def add_exception(self, attendance_exception: AttendanceException) -> AttendanceException:
        self.session.add(attendance_exception)
        await self.session.flush()
        return attendance_exception

    async def delete_exception(self, attendance_exception: AttendanceException) -> None:
        await self.session.delete(attendance_exception)
        await self.session.flush()
