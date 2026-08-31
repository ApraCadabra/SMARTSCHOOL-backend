"""Persistence queries for subjects, assignments, slots, and availability."""

from datetime import time

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.academic import Class, Enrollment
from app.models.people import Student
from app.models.teaching import ClassSubject, Day, Session, Subject, TeacherAvailability


class TeachingRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_subject(
        self,
        subject_id: int,
        *,
        include_deleted: bool = False,
        for_update: bool = False,
    ) -> Subject | None:
        statement = select(Subject).where(Subject.subject_id == subject_id)
        if not include_deleted:
            statement = statement.where(Subject.deleted_at.is_(None))
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_subjects(
        self,
        *,
        offset: int,
        limit: int,
        grade_level: int | None,
        search: str | None,
        include_deleted: bool,
    ) -> tuple[list[Subject], int]:
        filters = [] if include_deleted else [Subject.deleted_at.is_(None)]
        if grade_level is not None:
            filters.append(Subject.grade_level == grade_level)
        if search:
            filters.append(func.lower(Subject.name).like(f"%{search.casefold()}%"))
        statement = (
            select(Subject)
            .where(*filters)
            .order_by(Subject.grade_level, Subject.name, Subject.subject_id)
            .offset(offset)
            .limit(limit)
        )
        count = select(func.count(Subject.subject_id)).where(*filters)
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count)) or 0),
        )

    async def add_subject(self, subject: Subject) -> Subject:
        self.session.add(subject)
        await self.session.flush()
        return subject

    async def subject_has_assignments(self, subject_id: int) -> bool:
        return (
            await self.session.scalar(
                select(ClassSubject.class_subject_id)
                .where(ClassSubject.subject_id == subject_id)
                .limit(1)
            )
        ) is not None

    async def get_class_subject(
        self,
        class_subject_id: int,
        *,
        for_update: bool = False,
    ) -> ClassSubject | None:
        statement = (
            select(ClassSubject)
            .where(ClassSubject.class_subject_id == class_subject_id)
            .options(
                selectinload(ClassSubject.class_),
                selectinload(ClassSubject.subject),
                selectinload(ClassSubject.teacher),
            )
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_class_subjects(
        self,
        *,
        offset: int,
        limit: int,
        class_id: int | None,
        subject_id: int | None,
        teacher_id: int | None,
        guardian_id: int | None,
        scoped_teacher_id: int | None,
    ) -> tuple[list[ClassSubject], int]:
        filters = []
        if class_id is not None:
            filters.append(ClassSubject.class_id == class_id)
        if subject_id is not None:
            filters.append(ClassSubject.subject_id == subject_id)
        if teacher_id is not None:
            filters.append(ClassSubject.teacher_id == teacher_id)
        statement = select(ClassSubject).where(*filters)
        count = select(func.count(func.distinct(ClassSubject.class_subject_id))).where(*filters)
        if guardian_id is not None:
            visibility_filters = [
                Student.guardian_id == guardian_id,
                Student.deleted_at.is_(None),
                Class.deleted_at.is_(None),
            ]
            statement = (
                statement.join(ClassSubject.class_)
                .join(Class.enrollments)
                .join(Enrollment.student)
                .where(*visibility_filters)
            )
            count = (
                count.join(ClassSubject.class_)
                .join(Class.enrollments)
                .join(Enrollment.student)
                .where(*visibility_filters)
            )
        if scoped_teacher_id is not None:
            statement = statement.join(ClassSubject.class_).where(
                or_(
                    ClassSubject.teacher_id == scoped_teacher_id,
                    Class.supervisor_id == scoped_teacher_id,
                ),
                Class.deleted_at.is_(None),
            )
            count = count.join(ClassSubject.class_).where(
                or_(
                    ClassSubject.teacher_id == scoped_teacher_id,
                    Class.supervisor_id == scoped_teacher_id,
                ),
                Class.deleted_at.is_(None),
            )
        statement = (
            statement.distinct()
            .options(
                selectinload(ClassSubject.class_),
                selectinload(ClassSubject.subject),
                selectinload(ClassSubject.teacher),
            )
            .order_by(ClassSubject.class_subject_id)
            .offset(offset)
            .limit(limit)
        )
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count)) or 0),
        )

    async def add_class_subject(self, class_subject: ClassSubject) -> ClassSubject:
        self.session.add(class_subject)
        await self.session.flush()
        return class_subject

    async def delete_class_subject(self, class_subject: ClassSubject) -> None:
        await self.session.delete(class_subject)
        await self.session.flush()

    async def class_has_assignments(self, class_id: int) -> bool:
        return (
            await self.session.scalar(
                select(ClassSubject.class_subject_id)
                .where(ClassSubject.class_id == class_id)
                .limit(1)
            )
        ) is not None

    async def list_days(self) -> list[Day]:
        return list((await self.session.scalars(select(Day).order_by(Day.day_id))).all())

    async def get_day(self, day_id: int, *, for_update: bool = False) -> Day | None:
        statement = select(Day).where(Day.day_id == day_id)
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def get_day_by_value(self, value: str) -> Day | None:
        return await self.session.scalar(select(Day).where(Day.day == value))

    async def add_day(self, day: Day) -> Day:
        self.session.add(day)
        await self.session.flush()
        return day

    async def delete_day(self, day: Day) -> None:
        await self.session.delete(day)
        await self.session.flush()

    async def get_session(self, session_id: int, *, for_update: bool = False) -> Session | None:
        statement = (
            select(Session)
            .where(Session.session_id == session_id)
            .options(selectinload(Session.day))
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_sessions(self, *, offset: int, limit: int) -> tuple[list[Session], int]:
        statement = (
            select(Session)
            .options(selectinload(Session.day))
            .order_by(Session.day_id, Session.start_time, Session.session_id)
            .offset(offset)
            .limit(limit)
        )
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(select(func.count(Session.session_id)))) or 0),
        )

    async def get_sessions_by_ids(self, session_ids: list[int]) -> list[Session]:
        if not session_ids:
            return []
        return list(
            (
                await self.session.scalars(
                    select(Session)
                    .where(Session.session_id.in_(session_ids))
                    .options(selectinload(Session.day))
                )
            ).all()
        )

    async def find_overlapping_session(
        self,
        day_id: int,
        start_time: time,
        end_time: time,
        *,
        exclude_id: int | None = None,
    ) -> Session | None:
        statement = select(Session).where(
            Session.day_id == day_id,
            Session.start_time < end_time,
            Session.end_time > start_time,
        )
        if exclude_id is not None:
            statement = statement.where(Session.session_id != exclude_id)
        return await self.session.scalar(statement)

    async def add_session(self, session: Session) -> Session:
        self.session.add(session)
        await self.session.flush()
        return session

    async def delete_session(self, session: Session) -> None:
        await self.session.delete(session)
        await self.session.flush()

    async def list_teacher_availability(
        self,
        teacher_id: int,
        *,
        day_id: int | None = None,
    ) -> list[TeacherAvailability]:
        statement = (
            select(TeacherAvailability)
            .join(TeacherAvailability.session)
            .where(TeacherAvailability.teacher_id == teacher_id)
            .options(selectinload(TeacherAvailability.session))
            .order_by(Session.day_id, Session.start_time, TeacherAvailability.session_id)
        )
        if day_id is not None:
            statement = statement.where(Session.day_id == day_id)
        return list((await self.session.scalars(statement)).all())

    async def replace_teacher_availability(
        self,
        teacher_id: int,
        sessions: list[Session],
    ) -> list[TeacherAvailability]:
        existing = await self.list_teacher_availability(teacher_id)
        for row in existing:
            await self.session.delete(row)
        self.session.add_all(
            TeacherAvailability(teacher_id=teacher_id, session_id=session.session_id)
            for session in sessions
        )
        await self.session.flush()
        return await self.list_teacher_availability(teacher_id)
