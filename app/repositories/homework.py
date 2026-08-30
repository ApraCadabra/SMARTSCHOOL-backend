"""Homework persistence queries; domain policy is enforced in HomeworkService."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.academic import Class, Enrollment
from app.models.homework import Homework, StudentHomework
from app.models.people import Student, Teacher
from app.models.teaching import ClassSubject, Subject
from app.models.user import User


class HomeworkRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def _homework_options():
        return (
            selectinload(Homework.class_subject)
            .selectinload(ClassSubject.class_)
            .selectinload(Class.academic_year),
            selectinload(Homework.class_subject).selectinload(ClassSubject.subject),
            selectinload(Homework.class_subject).selectinload(ClassSubject.teacher),
        )

    async def get_homework(
        self,
        homework_id: int,
        *,
        include_deleted: bool = False,
        for_update: bool = False,
    ) -> Homework | None:
        statement = select(Homework).where(Homework.homework_id == homework_id)
        if not include_deleted:
            statement = statement.where(Homework.deleted_at.is_(None))
        statement = statement.options(*self._homework_options())
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_homework(
        self,
        *,
        offset: int,
        limit: int,
        class_id: int | None,
        subject_id: int | None,
        semester: int | None,
        include_deleted: bool,
        guardian_id: int | None,
        teacher_id: int | None,
    ) -> tuple[list[Homework], int]:
        filters = [] if include_deleted else [Homework.deleted_at.is_(None)]
        filters.extend(
            [
                Class.deleted_at.is_(None),
                Subject.deleted_at.is_(None),
                Teacher.deleted_at.is_(None),
                User.deleted_at.is_(None),
            ]
        )
        if class_id is not None:
            filters.append(ClassSubject.class_id == class_id)
        if subject_id is not None:
            filters.append(ClassSubject.subject_id == subject_id)
        if semester is not None:
            filters.append(Homework.semester == semester)
        if guardian_id is not None:
            filters.extend([Student.guardian_id == guardian_id, Student.deleted_at.is_(None)])
        if teacher_id is not None:
            filters.append(ClassSubject.teacher_id == teacher_id)

        statement = (
            select(Homework)
            .join(Homework.class_subject)
            .join(ClassSubject.class_)
            .join(ClassSubject.subject)
            .join(ClassSubject.teacher)
            .join(Teacher.user)
            .where(*filters)
        )
        count_statement = (
            select(func.count(func.distinct(Homework.homework_id)))
            .join(Homework.class_subject)
            .join(ClassSubject.class_)
            .join(ClassSubject.subject)
            .join(ClassSubject.teacher)
            .join(Teacher.user)
            .where(*filters)
        )
        if guardian_id is not None:
            statement = statement.join(Class.enrollments).join(Enrollment.student)
            count_statement = count_statement.join(Class.enrollments).join(Enrollment.student)
        statement = (
            statement.distinct()
            .options(*self._homework_options())
            .order_by(Homework.date.desc(), Homework.homework_id.desc())
            .offset(offset)
            .limit(limit)
        )
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count_statement)) or 0),
        )

    async def add_homework(self, homework: Homework) -> Homework:
        self.session.add(homework)
        await self.session.flush()
        return homework

    async def has_student_homework(self, homework_id: int) -> bool:
        return (
            await self.session.scalar(
                select(StudentHomework.homework_id)
                .where(StudentHomework.homework_id == homework_id)
                .limit(1)
            )
        ) is not None

    async def add_student_homeworks(self, homework_id: int, student_ids: list[int]) -> None:
        self.session.add_all(
            StudentHomework(homework_id=homework_id, student_id=student_id)
            for student_id in student_ids
        )
        await self.session.flush()

    async def list_student_homeworks(
        self,
        homework: Homework,
        *,
        offset: int,
        limit: int,
    ) -> tuple[list[StudentHomework], int]:
        filters = (
            StudentHomework.homework_id == homework.homework_id,
            Enrollment.class_id == homework.class_subject.class_id,
            Student.deleted_at.is_(None),
        )
        rows = list(
            (
                await self.session.scalars(
                    select(StudentHomework)
                    .join(StudentHomework.student)
                    .join(Student.enrollments)
                    .where(*filters)
                    .options(selectinload(StudentHomework.student))
                    .order_by(StudentHomework.student_id)
                    .offset(offset)
                    .limit(limit)
                )
            ).all()
        )
        total = int(
            (
                await self.session.scalar(
                    select(func.count(StudentHomework.student_homework_id))
                    .join(StudentHomework.student)
                    .join(Student.enrollments)
                    .where(*filters)
                )
            )
            or 0
        )
        return rows, total

    async def get_student_homework_by_id(
        self,
        student_homework_id: int,
        *,
        for_update: bool = False,
    ) -> StudentHomework | None:
        statement = (
            select(StudentHomework)
            .where(StudentHomework.student_homework_id == student_homework_id)
            .options(
                selectinload(StudentHomework.student),
                selectinload(StudentHomework.homework).options(*self._homework_options()),
            )
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def get_student_homework(
        self,
        homework_id: int,
        student_id: int,
        *,
        for_update: bool = False,
    ) -> StudentHomework | None:
        statement = (
            select(StudentHomework)
            .where(
                StudentHomework.homework_id == homework_id,
                StudentHomework.student_id == student_id,
            )
            .options(selectinload(StudentHomework.student))
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def student_is_enrolled_in_homework_class(
        self, homework: Homework, student_id: int
    ) -> bool:
        return (
            await self.session.scalar(
                select(Enrollment.enrollment_id)
                .join(Enrollment.student)
                .where(
                    Enrollment.student_id == student_id,
                    Enrollment.class_id == homework.class_subject.class_id,
                    Student.deleted_at.is_(None),
                )
                .limit(1)
            )
        ) is not None

    async def has_homework_for_class_subject(self, class_subject_id: int) -> bool:
        return (
            await self.session.scalar(
                select(Homework.homework_id)
                .where(Homework.class_subject_id == class_subject_id)
                .limit(1)
            )
        ) is not None

    async def student_has_homework_for_class(self, student_id: int, class_id: int) -> bool:
        return (
            await self.session.scalar(
                select(StudentHomework.homework_id)
                .join(StudentHomework.homework)
                .join(Homework.class_subject)
                .where(
                    StudentHomework.student_id == student_id,
                    ClassSubject.class_id == class_id,
                )
                .limit(1)
            )
        ) is not None
