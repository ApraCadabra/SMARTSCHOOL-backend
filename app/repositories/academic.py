"""Persistence queries for academic years, classes, and enrollments."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.academic import AcademicYear, Class, Enrollment
from app.models.people import Student


class AcademicRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_academic_year(
        self,
        academic_year_id: int,
        *,
        for_update: bool = False,
    ) -> AcademicYear | None:
        statement = select(AcademicYear).where(AcademicYear.academic_year_id == academic_year_id)
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_academic_years(
        self,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[AcademicYear], int]:
        statement = (
            select(AcademicYear)
            .order_by(AcademicYear.start_date.desc(), AcademicYear.academic_year_id.desc())
            .offset(offset)
            .limit(limit)
        )
        return (
            list((await self.session.scalars(statement)).all()),
            int(
                (await self.session.scalar(select(func.count(AcademicYear.academic_year_id)))) or 0
            ),
        )

    async def find_overlapping_academic_year(
        self,
        start_date: date,
        end_date: date,
        *,
        exclude_id: int | None = None,
    ) -> AcademicYear | None:
        statement = select(AcademicYear).where(
            AcademicYear.start_date <= end_date,
            AcademicYear.end_date >= start_date,
        )
        if exclude_id is not None:
            statement = statement.where(AcademicYear.academic_year_id != exclude_id)
        return await self.session.scalar(statement)

    async def get_current_academic_year(self, today: date) -> list[AcademicYear]:
        return list(
            (
                await self.session.scalars(
                    select(AcademicYear)
                    .where(AcademicYear.start_date <= today, AcademicYear.end_date >= today)
                    .order_by(AcademicYear.academic_year_id)
                )
            ).all()
        )

    async def get_latest_academic_year(self) -> AcademicYear | None:
        return await self.session.scalar(
            select(AcademicYear)
            .order_by(AcademicYear.start_date.desc(), AcademicYear.academic_year_id.desc())
            .limit(1)
        )

    async def add_academic_year(self, academic_year: AcademicYear) -> AcademicYear:
        self.session.add(academic_year)
        await self.session.flush()
        return academic_year

    async def academic_year_has_classes(self, academic_year_id: int) -> bool:
        return (
            await self.session.scalar(
                select(Class.class_id).where(Class.academic_year_id == academic_year_id).limit(1)
            )
        ) is not None

    async def class_has_enrollments(self, class_id: int) -> bool:
        return (
            await self.session.scalar(
                select(Enrollment.enrollment_id).where(Enrollment.class_id == class_id).limit(1)
            )
        ) is not None

    async def get_class(
        self,
        class_id: int,
        *,
        include_deleted: bool = False,
        for_update: bool = False,
    ) -> Class | None:
        statement = (
            select(Class)
            .where(Class.class_id == class_id)
            .options(selectinload(Class.academic_year), selectinload(Class.supervisor))
        )
        if not include_deleted:
            statement = statement.where(Class.deleted_at.is_(None))
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_classes(
        self,
        *,
        offset: int,
        limit: int,
        academic_year_id: int | None,
        supervisor_id: int | None,
        guardian_id: int | None,
        grade_level: int | None,
        search: str | None,
        include_deleted: bool,
    ) -> tuple[list[Class], int]:
        filters = [] if include_deleted else [Class.deleted_at.is_(None)]
        if academic_year_id is not None:
            filters.append(Class.academic_year_id == academic_year_id)
        if supervisor_id is not None:
            filters.append(Class.supervisor_id == supervisor_id)
        if grade_level is not None:
            filters.append(Class.grade_level == grade_level)
        if search:
            filters.append(func.lower(Class.name).like(f"%{search.casefold()}%"))
        statement = select(Class).where(*filters)
        count_statement = select(func.count(func.distinct(Class.class_id))).where(*filters)
        if guardian_id is not None:
            statement = (
                statement.join(Enrollment)
                .join(Enrollment.student)
                .where(
                    Student.guardian_id == guardian_id,
                    Student.deleted_at.is_(None),
                )
            )
            count_statement = (
                count_statement.join(Enrollment)
                .join(Enrollment.student)
                .where(
                    Student.guardian_id == guardian_id,
                    Student.deleted_at.is_(None),
                )
            )
        statement = (
            statement.distinct()
            .options(selectinload(Class.academic_year), selectinload(Class.supervisor))
            .order_by(Class.class_id)
            .offset(offset)
            .limit(limit)
        )
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count_statement)) or 0),
        )

    async def add_class(self, class_: Class) -> Class:
        self.session.add(class_)
        await self.session.flush()
        return class_

    async def list_class_students(
        self,
        class_id: int,
        *,
        for_update: bool = False,
    ) -> list[Student]:
        statement = (
            select(Student)
            .join(Student.enrollments)
            .where(
                Enrollment.class_id == class_id,
                Student.deleted_at.is_(None),
            )
            .order_by(Student.student_id)
        )
        if for_update:
            statement = statement.with_for_update()
        return list((await self.session.scalars(statement)).all())

    async def get_enrollment(
        self,
        enrollment_id: int,
        *,
        for_update: bool = False,
    ) -> Enrollment | None:
        statement = (
            select(Enrollment)
            .where(Enrollment.enrollment_id == enrollment_id)
            .options(selectinload(Enrollment.student), selectinload(Enrollment.class_))
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_enrollments(
        self,
        *,
        offset: int,
        limit: int,
        student_id: int | None,
        class_id: int | None,
        academic_year_id: int | None,
        supervisor_id: int | None,
        guardian_id: int | None,
    ) -> tuple[list[Enrollment], int]:
        filters = []
        if student_id is not None:
            filters.append(Enrollment.student_id == student_id)
        if class_id is not None:
            filters.append(Enrollment.class_id == class_id)
        if academic_year_id is not None:
            filters.append(Class.academic_year_id == academic_year_id)
        if supervisor_id is not None:
            filters.append(Class.supervisor_id == supervisor_id)
        if guardian_id is not None:
            filters.append(Student.guardian_id == guardian_id)
        statement = select(Enrollment).where(*filters)
        count_statement = select(func.count(Enrollment.enrollment_id)).where(*filters)
        if any(value is not None for value in (academic_year_id, supervisor_id)):
            statement = statement.join(Enrollment.class_)
            count_statement = count_statement.join(Enrollment.class_)
        if guardian_id is not None:
            statement = statement.join(Enrollment.student)
            count_statement = count_statement.join(Enrollment.student)
        statement = (
            statement.options(selectinload(Enrollment.student), selectinload(Enrollment.class_))
            .order_by(Enrollment.enrollment_id)
            .offset(offset)
            .limit(limit)
        )
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count_statement)) or 0),
        )

    async def list_student_enrollments(self, student_id: int) -> list[Enrollment]:
        return list(
            (
                await self.session.scalars(
                    select(Enrollment)
                    .where(Enrollment.student_id == student_id)
                    .options(selectinload(Enrollment.class_))
                    .order_by(Enrollment.enrollment_id)
                )
            ).all()
        )

    async def exists_student_enrollment_in_year(
        self,
        student_id: int,
        academic_year_id: int,
        *,
        exclude_enrollment_id: int | None = None,
    ) -> bool:
        statement = (
            select(Enrollment.enrollment_id)
            .join(Enrollment.class_)
            .where(
                Enrollment.student_id == student_id,
                Class.academic_year_id == academic_year_id,
            )
            .limit(1)
        )
        if exclude_enrollment_id is not None:
            statement = statement.where(Enrollment.enrollment_id != exclude_enrollment_id)
        return await self.session.scalar(statement) is not None

    async def add_enrollment(self, enrollment: Enrollment) -> Enrollment:
        self.session.add(enrollment)
        await self.session.flush()
        return enrollment

    async def delete_enrollment(self, enrollment: Enrollment) -> None:
        await self.session.delete(enrollment)
        await self.session.flush()
