"""Central notification routing, creation, and recipient-facing operations."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import NotificationType
from app.core.exceptions import NotFoundError
from app.models.grading import Exam, StudentGrade
from app.models.homework import Homework
from app.models.notification import Notification
from app.models.teaching import ClassSubject
from app.repositories.notifications import NotificationRepository
from app.schemas.notification import MarkAllNotificationsReadResponse, UnreadNotificationCount
from app.schemas.page import PagedNotifications
from app.services.auth import Principal
from app.services.pagination import pagination_meta


class NotificationService:
    """Create recipient-specific notifications from completed domain changes.

    The service deliberately accepts domain objects rather than HTTP request
    data.  That keeps recipient resolution in one place and ensures all writes
    use the caller's existing transaction.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.notifications = NotificationRepository(session)

    async def list_mine(
        self, actor: Principal, *, page: int, page_size: int, unread_only: bool
    ) -> PagedNotifications:
        rows, total = await self.notifications.list_for_recipient(
            actor.user.user_id,
            offset=(page - 1) * page_size,
            limit=page_size,
            unread_only=unread_only,
        )
        return PagedNotifications(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def unread_count(self, actor: Principal) -> UnreadNotificationCount:
        return UnreadNotificationCount(
            count=await self.notifications.unread_count(actor.user.user_id)
        )

    async def mark_read(self, actor: Principal, notification_id: int) -> Notification:
        notification = await self.notifications.get_for_recipient(
            notification_id, actor.user.user_id, for_update=True
        )
        # Return the same opaque not-found response for another user's id.
        if notification is None:
            raise NotFoundError("Notification not found", code="NOTIFICATION_NOT_FOUND")
        if notification.read_at is None:
            notification.read_at = datetime.now(UTC)
            await self.session.flush()
        return notification

    async def mark_all_read(self, actor: Principal) -> MarkAllNotificationsReadResponse:
        return MarkAllNotificationsReadResponse(
            updated_count=await self.notifications.mark_all_read(
                actor.user.user_id, datetime.now(UTC)
            )
        )

    async def notify_homework(
        self,
        homework: Homework,
        class_subject: ClassSubject,
        *,
        updated: bool,
    ) -> None:
        event_type = (
            NotificationType.HOMEWORK_UPDATED if updated else NotificationType.HOMEWORK_CREATED
        )
        recipients = await self.notifications.guardian_recipients_for_class(class_subject.class_id)
        for user_id, student_id, student_name in recipients:
            key = f"{event_type}:{homework.homework_id}:{student_id}:{homework.date.isoformat()}"
            await self._create_once(
                user_id=user_id,
                type=event_type,
                payload={
                    "student_name": student_name,
                    "subject_name": class_subject.subject.name,
                    "due_date": homework.date.isoformat(),
                },
                resource_type="homework",
                resource_id=homework.homework_id,
                destination="/homework",
                idempotency_key=key,
            )

    async def notify_student_grade(self, result: StudentGrade, *, updated: bool) -> None:
        recipient = await self.notifications.guardian_recipient_for_student(result.student_id)
        if recipient is None:
            return
        user_id, student_name = recipient
        event_type = (
            NotificationType.STUDENT_GRADE_UPDATED
            if updated
            else NotificationType.STUDENT_GRADE_CREATED
        )
        await self._create_once(
            user_id=user_id,
            type=event_type,
            payload={
                "student_name": student_name,
                "subject_name": result.grade.subject.name,
                "grade_name": result.grade.name,
            },
            resource_type="student_grade",
            resource_id=result.student_grade_id,
            destination="/grading",
            idempotency_key=(
                f"{event_type}:{result.student_grade_id}:{result.value}:{result.semester}"
            ),
        )

    async def notify_exam(self, exam: Exam, *, updated: bool) -> None:
        event_type = NotificationType.EXAM_UPDATED if updated else NotificationType.EXAM_CREATED
        recipients = await self.notifications.guardian_recipients_for_exam(
            exam.academic_year_id, exam.grade.subject.grade_level
        )
        for user_id, student_id, student_name in recipients:
            await self._create_once(
                user_id=user_id,
                type=event_type,
                payload={
                    "student_name": student_name,
                    "subject_name": exam.grade.subject.name,
                    "exam_date": exam.date.isoformat(),
                },
                resource_type="exam",
                resource_id=exam.exam_id,
                destination="/grading",
                idempotency_key=(
                    f"{event_type}:{exam.exam_id}:{student_id}:{exam.date.isoformat()}"
                ),
            )

    async def notify_timetable_change(
        self,
        class_subject_ids: set[int],
        *,
        actor_user_id: int,
        operation_key: str,
    ) -> None:
        """Send at most one aggregate notice per affected user for an operation."""
        guardians, teacher_users = await self.notifications.timetable_recipients(class_subject_ids)
        for user_id, student_names in guardians.items():
            await self._create_once(
                user_id=user_id,
                type=NotificationType.TIMETABLE_CHANGED,
                payload={"student_names": sorted(student_names), "audience": "guardian"},
                resource_type="timetable",
                resource_id=None,
                destination="/timetable",
                idempotency_key=f"TIMETABLE_CHANGED:{operation_key}:{user_id}",
            )
        for user_id in teacher_users - {actor_user_id}:
            await self._create_once(
                user_id=user_id,
                type=NotificationType.TIMETABLE_CHANGED,
                payload={"audience": "teacher"},
                resource_type="timetable",
                resource_id=None,
                destination="/timetable",
                idempotency_key=f"TIMETABLE_CHANGED:{operation_key}:{user_id}",
            )

    async def _create_once(
        self,
        *,
        user_id: int,
        type: NotificationType,
        payload: dict[str, Any],
        resource_type: str | None,
        resource_id: int | None,
        destination: str | None,
        idempotency_key: str,
    ) -> None:
        if await self.notifications.exists_idempotency_key(user_id, idempotency_key):
            return
        await self.notifications.add(
            recipient_user_id=user_id,
            type=type,
            payload=payload,
            resource_type=resource_type,
            resource_id=resource_id,
            destination=destination,
            idempotency_key=idempotency_key,
        )
