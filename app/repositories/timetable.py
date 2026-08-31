"""Current-timetable persistence queries; policy belongs in TimetableService."""

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.academic import Class, Enrollment
from app.models.people import Student, Teacher
from app.models.teaching import ClassSubject, Session, Subject, TeacherAvailability
from app.models.timetable import Timetable
from app.models.user import User


class TimetableRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @staticmethod
    def _entry_options():
        return (
            selectinload(Timetable.session).selectinload(Session.day),
            selectinload(Timetable.class_subject)
            .selectinload(ClassSubject.class_)
            .selectinload(Class.academic_year),
            selectinload(Timetable.class_subject).selectinload(ClassSubject.subject),
            selectinload(Timetable.class_subject).selectinload(ClassSubject.teacher),
        )

    async def get_timetable(
        self, timetable_id: int, *, for_update: bool = False
    ) -> Timetable | None:
        statement = (
            select(Timetable)
            .where(Timetable.timetable_id == timetable_id)
            .options(*self._entry_options())
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_timetable_for_update(self) -> list[Timetable]:
        statement = (
            select(Timetable)
            .options(*self._entry_options())
            .order_by(Timetable.timetable_id)
            .with_for_update()
        )
        return list((await self.session.scalars(statement)).all())

    async def list_timetable_for_validation(self) -> list[Timetable]:
        statement = (
            select(Timetable)
            .options(*self._entry_options())
            .order_by(Timetable.timetable_id)
        )
        return list((await self.session.scalars(statement)).all())

    async def list_timetable(
        self,
        *,
        offset: int,
        limit: int,
        class_id: int | None,
        teacher_id: int | None,
        guardian_id: int | None,
        scoped_teacher_id: int | None,
    ) -> tuple[list[Timetable], int]:
        filters = [
            Class.deleted_at.is_(None),
            Subject.deleted_at.is_(None),
            Teacher.deleted_at.is_(None),
            User.deleted_at.is_(None),
        ]
        if class_id is not None:
            filters.append(ClassSubject.class_id == class_id)
        if teacher_id is not None:
            filters.append(ClassSubject.teacher_id == teacher_id)
        statement = (
            select(Timetable)
            .join(Timetable.class_subject)
            .join(ClassSubject.class_)
            .join(ClassSubject.subject)
            .join(ClassSubject.teacher)
            .join(Teacher.user)
            .join(Timetable.session)
            .where(*filters)
        )
        count = (
            select(func.count(func.distinct(Timetable.timetable_id)))
            .join(Timetable.class_subject)
            .join(ClassSubject.class_)
            .join(ClassSubject.subject)
            .join(ClassSubject.teacher)
            .join(Teacher.user)
            .join(Timetable.session)
            .where(*filters)
        )
        if guardian_id is not None:
            statement = (
                statement.join(Class.enrollments)
                .join(Enrollment.student)
                .where(
                    Student.guardian_id == guardian_id,
                    Student.deleted_at.is_(None),
                )
            )
            count = (
                count.join(Class.enrollments)
                .join(Enrollment.student)
                .where(
                    Student.guardian_id == guardian_id,
                    Student.deleted_at.is_(None),
                )
            )
        if scoped_teacher_id is not None:
            scoped = or_(
                ClassSubject.teacher_id == scoped_teacher_id,
                Class.supervisor_id == scoped_teacher_id,
            )
            statement = statement.where(scoped)
            count = count.where(scoped)
        statement = (
            # Postgres requires SELECT DISTINCT's ORDER BY expressions to appear
            # in the select list; day_id/start_time are functionally dependent on
            # Timetable's own session_id, so adding them as extra columns doesn't
            # change which rows count as distinct — `.scalars()` below still
            # returns just the Timetable entities.
            statement.add_columns(Session.day_id, Session.start_time)
            .distinct()
            .options(*self._entry_options())
            .order_by(Session.day_id, Session.start_time, Timetable.timetable_id)
            .offset(offset)
            .limit(limit)
        )
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count)) or 0),
        )

    async def add_timetable(self, entry: Timetable) -> Timetable:
        self.session.add(entry)
        await self.session.flush()
        return entry

    async def delete_timetable(self, entry: Timetable) -> None:
        await self.session.delete(entry)
        await self.session.flush()

    async def entry_has_conflict(
        self,
        *,
        session_id: int,
        class_id: int,
        teacher_id: int,
        exclude_timetable_ids: set[int] | None = None,
    ) -> bool:
        statement = (
            select(Timetable.timetable_id)
            .join(Timetable.class_subject)
            .where(
                Timetable.session_id == session_id,
                or_(ClassSubject.class_id == class_id, ClassSubject.teacher_id == teacher_id),
            )
            .limit(1)
        )
        if exclude_timetable_ids:
            statement = statement.where(Timetable.timetable_id.not_in(exclude_timetable_ids))
        return await self.session.scalar(statement) is not None

    async def teacher_is_available(self, teacher_id: int, session_id: int) -> bool:
        return (
            await self.session.scalar(
                select(TeacherAvailability.session_id)
                .where(
                    TeacherAvailability.teacher_id == teacher_id,
                    TeacherAvailability.session_id == session_id,
                )
                .limit(1)
            )
        ) is not None

    async def class_subject_has_timetable(self, class_subject_id: int) -> bool:
        return (
            await self.session.scalar(
                select(Timetable.timetable_id)
                .where(Timetable.class_subject_id == class_subject_id)
                .limit(1)
            )
        ) is not None

    async def list_timetable_for_class_subject(self, class_subject_id: int) -> list[Timetable]:
        return list(
            (
                await self.session.scalars(
                    select(Timetable)
                    .where(Timetable.class_subject_id == class_subject_id)
                    .options(*self._entry_options())
                    .order_by(Timetable.timetable_id)
                )
            ).all()
        )

    async def teacher_timetable_session_ids(self, teacher_id: int) -> set[int]:
        return set(
            (
                await self.session.scalars(
                    select(Timetable.session_id)
                    .join(Timetable.class_subject)
                    .where(ClassSubject.teacher_id == teacher_id)
                )
            ).all()
        )

    async def session_has_timetable(self, session_id: int) -> bool:
        return (
            await self.session.scalar(
                select(Timetable.timetable_id).where(Timetable.session_id == session_id).limit(1)
            )
        ) is not None

    async def day_has_timetable(self, day_id: int) -> bool:
        return (
            await self.session.scalar(
                select(Timetable.timetable_id)
                .join(Timetable.session)
                .where(Session.day_id == day_id)
                .limit(1)
            )
        ) is not None

    async def list_active_class_subjects_for_year(
        self, academic_year_id: int
    ) -> list[ClassSubject]:
        return list(
            (
                await self.session.scalars(
                    select(ClassSubject)
                    .join(ClassSubject.class_)
                    .join(ClassSubject.subject)
                    .join(ClassSubject.teacher)
                    .join(Teacher.user)
                    .where(
                        Class.academic_year_id == academic_year_id,
                        Class.deleted_at.is_(None),
                        Subject.deleted_at.is_(None),
                        Teacher.deleted_at.is_(None),
                        User.deleted_at.is_(None),
                    )
                    .options(
                        selectinload(ClassSubject.class_).selectinload(Class.academic_year),
                        selectinload(ClassSubject.subject),
                        selectinload(ClassSubject.teacher),
                    )
                    .order_by(ClassSubject.class_subject_id)
                )
            ).all()
        )

    async def list_sessions_for_generation(self) -> list[Session]:
        return list(
            (
                await self.session.scalars(
                    select(Session)
                    .options(selectinload(Session.day))
                    .order_by(Session.day_id, Session.start_time, Session.session_id)
                )
            ).all()
        )

    async def available_teacher_session_pairs(self) -> set[tuple[int, int]]:
        return set(
            (
                await self.session.execute(
                    select(TeacherAvailability.teacher_id, TeacherAvailability.session_id)
                )
            ).all()
        )

    async def replace_current_timetable(self, entries: list[Timetable]) -> list[Timetable]:
        await self.session.execute(Timetable.__table__.delete())
        self.session.add_all(entries)
        await self.session.flush()
        return entries
