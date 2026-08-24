"""Persistence queries for teacher, guardian, and student records."""

from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.academic import Class, Enrollment
from app.models.people import Guardian, Student, Teacher
from app.models.user import User


class PeopleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_teacher(
        self,
        teacher_id: int,
        *,
        include_deleted: bool = False,
        for_update: bool = False,
    ) -> Teacher | None:
        statement = (
            select(Teacher)
            .where(Teacher.teacher_id == teacher_id)
            .options(selectinload(Teacher.user).selectinload(User.role))
        )
        if not include_deleted:
            statement = statement.where(
                Teacher.deleted_at.is_(None),
                Teacher.user.has(User.deleted_at.is_(None)),
            )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def get_teacher_by_user(
        self,
        user_id: int,
        *,
        include_deleted: bool = False,
    ) -> Teacher | None:
        statement = (
            select(Teacher)
            .where(Teacher.user_id == user_id)
            .options(selectinload(Teacher.user).selectinload(User.role))
        )
        if not include_deleted:
            statement = statement.where(
                Teacher.deleted_at.is_(None),
                Teacher.user.has(User.deleted_at.is_(None)),
            )
        return await self.session.scalar(statement)

    async def list_teachers(
        self,
        *,
        offset: int,
        limit: int,
        search: str | None,
        include_deleted: bool,
    ) -> tuple[list[Teacher], int]:
        filters = (
            [] if include_deleted else [Teacher.deleted_at.is_(None), User.deleted_at.is_(None)]
        )
        if search:
            pattern = f"%{search.casefold()}%"
            filters.append(
                or_(func.lower(User.name).like(pattern), func.lower(User.email).like(pattern))
            )
        statement = (
            select(Teacher)
            .join(Teacher.user)
            .where(*filters)
            .options(selectinload(Teacher.user).selectinload(User.role))
            .order_by(Teacher.teacher_id)
            .offset(offset)
            .limit(limit)
        )
        count = select(func.count(Teacher.teacher_id)).join(Teacher.user).where(*filters)
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count)) or 0),
        )

    async def add_teacher(self, teacher: Teacher) -> Teacher:
        self.session.add(teacher)
        await self.session.flush()
        await self.session.refresh(teacher, attribute_names=["user"])
        return teacher

    async def get_guardian(
        self,
        guardian_id: int,
        *,
        include_deleted: bool = False,
        for_update: bool = False,
    ) -> Guardian | None:
        statement = (
            select(Guardian)
            .where(Guardian.guardian_id == guardian_id)
            .options(selectinload(Guardian.user).selectinload(User.role))
        )
        if not include_deleted:
            statement = statement.where(
                Guardian.deleted_at.is_(None),
                Guardian.user.has(User.deleted_at.is_(None)),
            )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def get_guardian_by_user(
        self,
        user_id: int,
        *,
        include_deleted: bool = False,
    ) -> Guardian | None:
        statement = (
            select(Guardian)
            .where(Guardian.user_id == user_id)
            .options(selectinload(Guardian.user).selectinload(User.role))
        )
        if not include_deleted:
            statement = statement.where(
                Guardian.deleted_at.is_(None),
                Guardian.user.has(User.deleted_at.is_(None)),
            )
        return await self.session.scalar(statement)

    async def list_guardians(
        self,
        *,
        offset: int,
        limit: int,
        search: str | None,
        include_deleted: bool,
    ) -> tuple[list[Guardian], int]:
        filters = (
            [] if include_deleted else [Guardian.deleted_at.is_(None), User.deleted_at.is_(None)]
        )
        if search:
            pattern = f"%{search.casefold()}%"
            filters.append(
                or_(func.lower(User.name).like(pattern), func.lower(User.email).like(pattern))
            )
        statement = (
            select(Guardian)
            .join(Guardian.user)
            .where(*filters)
            .options(selectinload(Guardian.user).selectinload(User.role))
            .order_by(Guardian.guardian_id)
            .offset(offset)
            .limit(limit)
        )
        count = select(func.count(Guardian.guardian_id)).join(Guardian.user).where(*filters)
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count)) or 0),
        )

    async def add_guardian(self, guardian: Guardian) -> Guardian:
        self.session.add(guardian)
        await self.session.flush()
        await self.session.refresh(guardian, attribute_names=["user"])
        return guardian

    async def get_student(
        self,
        student_id: int,
        *,
        include_deleted: bool = False,
        for_update: bool = False,
    ) -> Student | None:
        statement = select(Student).where(Student.student_id == student_id)
        if not include_deleted:
            statement = statement.where(Student.deleted_at.is_(None))
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_students(
        self,
        *,
        offset: int,
        limit: int,
        search: str | None,
        academic_year_id: int | None,
        class_id: int | None,
        guardian_id: int | None,
        supervisor_id: int | None,
        include_deleted: bool,
    ) -> tuple[list[Student], int]:
        filters = [] if include_deleted else [Student.deleted_at.is_(None)]
        needs_class_join = any(
            value is not None for value in (academic_year_id, class_id, supervisor_id)
        )
        if search:
            filters.append(func.lower(Student.name).like(f"%{search.casefold()}%"))
        if guardian_id is not None:
            filters.append(Student.guardian_id == guardian_id)
        if academic_year_id is not None:
            filters.append(Class.academic_year_id == academic_year_id)
        if class_id is not None:
            filters.append(Enrollment.class_id == class_id)
        if supervisor_id is not None:
            filters.extend([Class.supervisor_id == supervisor_id, Class.deleted_at.is_(None)])

        statement = select(Student).where(*filters)
        count_statement = select(func.count(func.distinct(Student.student_id))).where(*filters)
        if needs_class_join:
            statement = statement.join(Enrollment).join(Enrollment.class_)
            count_statement = count_statement.join(Enrollment).join(Enrollment.class_)
        statement = statement.distinct().order_by(Student.student_id).offset(offset).limit(limit)
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count_statement)) or 0),
        )

    async def list_students_for_guardian(self, guardian_id: int) -> list[Student]:
        return list(
            (
                await self.session.scalars(
                    select(Student)
                    .where(
                        Student.guardian_id == guardian_id,
                        Student.deleted_at.is_(None),
                    )
                    .order_by(Student.student_id)
                )
            ).all()
        )

    async def add_student(self, student: Student) -> Student:
        self.session.add(student)
        await self.session.flush()
        return student

    async def find_active_student_duplicate(
        self, *, guardian_id: int, name: str, date_of_birth: date
    ) -> Student | None:
        return await self.session.scalar(
            select(Student).where(
                Student.guardian_id == guardian_id,
                func.lower(Student.name) == name.casefold(),
                Student.date_of_birth == date_of_birth,
                Student.deleted_at.is_(None),
            )
        )
