"""Notification persistence and recipient-resolution queries."""

from datetime import datetime
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import NotificationType
from app.models.academic import Class, Enrollment
from app.models.notification import Notification
from app.models.people import Guardian, Student, Teacher
from app.models.teaching import ClassSubject
from app.models.user import User


class NotificationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(
        self,
        *,
        recipient_user_id: int,
        type: NotificationType,
        payload: dict[str, Any],
        resource_type: str | None,
        resource_id: int | None,
        destination: str | None,
        idempotency_key: str | None = None,
    ) -> Notification:
        notification = Notification(
            recipient_user_id=recipient_user_id,
            type=type,
            payload=payload,
            resource_type=resource_type,
            resource_id=resource_id,
            destination=destination,
            idempotency_key=idempotency_key,
        )
        self.session.add(notification)
        await self.session.flush()
        return notification

    async def exists_idempotency_key(self, recipient_user_id: int, key: str) -> bool:
        return (
            await self.session.scalar(
                select(Notification.notification_id)
                .where(
                    Notification.recipient_user_id == recipient_user_id,
                    Notification.idempotency_key == key,
                )
                .limit(1)
            )
        ) is not None

    async def list_for_recipient(
        self, recipient_user_id: int, *, offset: int, limit: int, unread_only: bool
    ) -> tuple[list[Notification], int]:
        filters = [Notification.recipient_user_id == recipient_user_id]
        if unread_only:
            filters.append(Notification.read_at.is_(None))
        statement = (
            select(Notification)
            .where(*filters)
            .order_by(Notification.created_at.desc(), Notification.notification_id.desc())
            .offset(offset)
            .limit(limit)
        )
        count = select(func.count(Notification.notification_id)).where(*filters)
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count)) or 0),
        )

    async def unread_count(self, recipient_user_id: int) -> int:
        return int(
            (
                await self.session.scalar(
                    select(func.count(Notification.notification_id)).where(
                        Notification.recipient_user_id == recipient_user_id,
                        Notification.read_at.is_(None),
                    )
                )
            )
            or 0
        )

    async def get_for_recipient(
        self, notification_id: int, recipient_user_id: int, *, for_update: bool = False
    ) -> Notification | None:
        statement = select(Notification).where(
            Notification.notification_id == notification_id,
            Notification.recipient_user_id == recipient_user_id,
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def mark_all_read(self, recipient_user_id: int, read_at: datetime) -> int:
        result = await self.session.execute(
            update(Notification)
            .where(
                Notification.recipient_user_id == recipient_user_id,
                Notification.read_at.is_(None),
            )
            .values(read_at=read_at)
        )
        return int(result.rowcount or 0)

    async def guardian_recipients_for_class(self, class_id: int) -> list[tuple[int, int, str]]:
        """Return ``(user_id, student_id, student_name)`` for active class members."""
        rows = await self.session.execute(
            select(Guardian.user_id, Student.student_id, Student.name)
            .join(Student, Student.guardian_id == Guardian.guardian_id)
            .join(Enrollment, Enrollment.student_id == Student.student_id)
            .join(User, User.user_id == Guardian.user_id)
            .where(
                Enrollment.class_id == class_id,
                Student.deleted_at.is_(None),
                Guardian.deleted_at.is_(None),
                User.deleted_at.is_(None),
            )
            .order_by(Student.student_id)
        )
        return [(int(user_id), int(student_id), name) for user_id, student_id, name in rows]

    async def guardian_recipient_for_student(self, student_id: int) -> tuple[int, str] | None:
        row = await self.session.execute(
            select(Guardian.user_id, Student.name)
            .join(Student, Student.guardian_id == Guardian.guardian_id)
            .join(User, User.user_id == Guardian.user_id)
            .where(
                Student.student_id == student_id,
                Student.deleted_at.is_(None),
                Guardian.deleted_at.is_(None),
                User.deleted_at.is_(None),
            )
        )
        result = row.one_or_none()
        return None if result is None else (int(result[0]), result[1])

    async def guardian_recipients_for_exam(
        self, academic_year_id: int, grade_level: int
    ) -> list[tuple[int, int, str]]:
        rows = await self.session.execute(
            select(Guardian.user_id, Student.student_id, Student.name)
            .join(Student, Student.guardian_id == Guardian.guardian_id)
            .join(Enrollment, Enrollment.student_id == Student.student_id)
            .join(Class, Class.class_id == Enrollment.class_id)
            .join(User, User.user_id == Guardian.user_id)
            .where(
                Class.academic_year_id == academic_year_id,
                Class.grade_level == grade_level,
                Class.deleted_at.is_(None),
                Student.deleted_at.is_(None),
                Guardian.deleted_at.is_(None),
                User.deleted_at.is_(None),
            )
            .order_by(Student.student_id)
        )
        return [(int(user_id), int(student_id), name) for user_id, student_id, name in rows]

    async def timetable_recipients(
        self, class_subject_ids: set[int]
    ) -> tuple[dict[int, set[str]], set[int]]:
        """Aggregate guardian student names and affected teacher users by class subject."""
        if not class_subject_ids:
            return {}, set()
        guardian_rows = await self.session.execute(
            select(Guardian.user_id, Student.name)
            .join(Student, Student.guardian_id == Guardian.guardian_id)
            .join(Enrollment, Enrollment.student_id == Student.student_id)
            .join(ClassSubject, ClassSubject.class_id == Enrollment.class_id)
            .join(User, User.user_id == Guardian.user_id)
            .where(
                ClassSubject.class_subject_id.in_(class_subject_ids),
                Student.deleted_at.is_(None),
                Guardian.deleted_at.is_(None),
                User.deleted_at.is_(None),
            )
        )
        guardians: dict[int, set[str]] = {}
        for user_id, student_name in guardian_rows:
            guardians.setdefault(int(user_id), set()).add(student_name)
        teacher_rows = await self.session.scalars(
            select(Teacher.user_id)
            .join(User, User.user_id == Teacher.user_id)
            .join(ClassSubject, ClassSubject.teacher_id == Teacher.teacher_id)
            .where(
                ClassSubject.class_subject_id.in_(class_subject_ids),
                Teacher.deleted_at.is_(None),
                User.deleted_at.is_(None),
            )
        )
        return guardians, {int(user_id) for user_id in teacher_rows}
