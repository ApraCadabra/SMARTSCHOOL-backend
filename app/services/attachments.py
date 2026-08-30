"""Protected polymorphic attachment rules and private-storage coordination."""

from dataclasses import dataclass
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.attachment_storage import AttachmentStorage
from app.core.config import Settings
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.attachment import Attachment
from app.models.attendance import AttendanceException
from app.models.grading import Exam, StudentGrade
from app.models.homework import Homework, StudentHomework
from app.models.people import Student
from app.repositories.academic import AcademicRepository
from app.repositories.attachments import AttachmentRepository
from app.repositories.attendance import AttendanceRepository
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.grading import GradingRepository
from app.repositories.homework import HomeworkRepository
from app.repositories.people import PeopleRepository
from app.repositories.teaching import TeachingRepository
from app.schemas.attachment import AttachmentTable
from app.schemas.page import PagedAttachments
from app.services.auth import Principal
from app.services.pagination import pagination_meta


@dataclass(frozen=True, slots=True)
class AttachmentContent:
    path: Path
    mime_type: str
    original_name: str


class AttachmentService:
    """Authorize polymorphic targets before metadata or bytes are exposed."""

    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.academic = AcademicRepository(session)
        self.attachments = AttachmentRepository(session)
        self.attendance = AttendanceRepository(session)
        self.audit_logs = AuditLogRepository(session)
        self.grading = GradingRepository(session)
        self.homework = HomeworkRepository(session)
        self.people = PeopleRepository(session)
        self.storage = AttachmentStorage(settings)
        self.teaching = TeachingRepository(session)

    @property
    def max_upload_size_bytes(self) -> int:
        return self.storage.max_size_bytes

    async def list_attachments(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        table_name: AttachmentTable | None,
        foreign_key_id: int | None,
    ) -> PagedAttachments:
        rows = await self.attachments.list(
            table_name=table_name.value if table_name is not None else None,
            foreign_key_id=foreign_key_id,
        )
        visible: list[Attachment] = []
        for attachment in rows:
            try:
                target = await self._get_active_target(
                    attachment.table_name, attachment.foreign_key_id
                )
            except NotFoundError:
                continue
            try:
                await self._authorize_target_read(actor, attachment.table_name, target)
            except ForbiddenError:
                continue
            visible.append(attachment)
        start = (page - 1) * page_size
        return PagedAttachments(
            items=visible[start : start + page_size],
            meta=pagination_meta(page=page, page_size=page_size, total_items=len(visible)),
        )

    async def get_attachment(self, actor: Principal, attachment_id: int) -> Attachment:
        attachment = await self.attachments.get(attachment_id)
        if attachment is None:
            raise NotFoundError("Attachment not found", code="ATTACHMENT_NOT_FOUND")
        target = await self._get_active_target(attachment.table_name, attachment.foreign_key_id)
        await self._authorize_target_read(actor, attachment.table_name, target)
        return attachment

    async def upload_attachment(
        self,
        *,
        table_name: AttachmentTable,
        foreign_key_id: int,
        content: bytes,
        original_name: str | None,
        actor: Principal,
    ) -> Attachment:
        target = await self._get_active_target(table_name.value, foreign_key_id)
        await self._authorize_target_write(actor, table_name.value, target)
        validated = self.storage.validate(content)
        safe_original_name = self._safe_original_name(original_name)
        stored_name, path = self.storage.save(validated)
        try:
            attachment = await self.attachments.add(
                Attachment(
                    table_name=table_name.value,
                    foreign_key_id=foreign_key_id,
                    path=path,
                    original_name=safe_original_name,
                    stored_name=stored_name,
                    mime_type=validated.mime_type,
                    size=len(validated.content),
                    user_id=actor.user.user_id,
                    created_at=self._utc_now(),
                )
            )
            await self._audit("ATTACHMENT_UPLOADED", actor, attachment)
            # The physical object exists before metadata is exposed. Commit here so a
            # failed metadata transaction can remove the object deterministically.
            await self.session.commit()
            return attachment
        except Exception:
            await self.session.rollback()
            self.storage.delete(stored_name)
            raise

    async def delete_attachment(self, attachment_id: int, actor: Principal) -> None:
        attachment = await self.attachments.get(attachment_id, for_update=True)
        if attachment is None:
            raise NotFoundError("Attachment not found", code="ATTACHMENT_NOT_FOUND")
        target = await self._get_active_target(attachment.table_name, attachment.foreign_key_id)
        await self._authorize_target_write(actor, attachment.table_name, target)
        staged = self.storage.stage_delete(attachment.stored_name)
        try:
            await self.attachments.delete(attachment)
            await self._audit("ATTACHMENT_DELETED", actor, attachment)
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            self.storage.restore_staged_delete(attachment.stored_name, staged)
            raise
        self.storage.finalize_staged_delete(staged)

    async def get_content(self, actor: Principal, attachment_id: int) -> AttachmentContent:
        attachment = await self.get_attachment(actor, attachment_id)
        path = self.storage.path_for(attachment.stored_name)
        if not path.is_file():
            raise NotFoundError("Attachment content not found", code="ATTACHMENT_CONTENT_NOT_FOUND")
        return AttachmentContent(
            path=path,
            mime_type=attachment.mime_type,
            original_name=attachment.original_name,
        )

    async def _get_active_target(self, table_name: str, foreign_key_id: int):
        try:
            target_table = AttachmentTable(table_name)
        except ValueError as exc:
            raise NotFoundError(
                "Attachment target not found", code="ATTACHMENT_TARGET_NOT_FOUND"
            ) from exc
        if target_table is AttachmentTable.STUDENTS:
            target = await self.people.get_student(foreign_key_id)
        elif target_table is AttachmentTable.HOMEWORKS:
            target = await self.homework.get_homework(foreign_key_id)
            if target is not None and not await self._homework_references_active(target):
                target = None
        elif target_table is AttachmentTable.STUDENT_HOMEWORKS:
            target = await self.homework.get_student_homework_by_id(foreign_key_id)
            if target is not None and not await self._student_homework_references_active(target):
                target = None
        elif target_table is AttachmentTable.EXAMS:
            target = await self.grading.get_exam(foreign_key_id)
            if target is not None and not await self._exam_references_active(target):
                target = None
        elif target_table is AttachmentTable.STUDENT_GRADES:
            target = await self.grading.get_student_grade(foreign_key_id)
            if target is not None and not await self._student_grade_references_active(target):
                target = None
        else:
            target = await self.attendance.get_exception(foreign_key_id)
            if target is not None and target.student.deleted_at is not None:
                target = None
        if target is None:
            raise NotFoundError("Attachment target not found", code="ATTACHMENT_TARGET_NOT_FOUND")
        return target

    async def _authorize_target_read(
        self, actor: Principal, table_name: str, target: object
    ) -> None:
        guardian, teacher = await self._profiles(actor)
        if table_name == AttachmentTable.STUDENTS.value:
            await self._authorize_student(actor, target, guardian, teacher)
        elif table_name == AttachmentTable.HOMEWORKS.value:
            await self._authorize_homework(target, guardian, teacher, write=False)
        elif table_name == AttachmentTable.STUDENT_HOMEWORKS.value:
            await self._authorize_student_homework(target, guardian, teacher, write=False)
        elif table_name == AttachmentTable.STUDENT_GRADES.value:
            if guardian is not None:
                raise ForbiddenError("Guardians cannot download student grade attachments")
            await self._authorize_student_grade(target, guardian, teacher, write=False)
        elif table_name == AttachmentTable.EXAMS.value and guardian is not None:
            raise ForbiddenError("Guardians cannot download exam attachments")
        elif table_name == AttachmentTable.ATTENDANCE_EXCEPTIONS.value:
            await self._authorize_attendance(target, guardian, teacher, write=False)

    async def _authorize_target_write(
        self, actor: Principal, table_name: str, target: object
    ) -> None:
        guardian, teacher = await self._profiles(actor)
        if guardian is not None:
            raise ForbiddenError("Guardians cannot manage attachments")
        if table_name == AttachmentTable.STUDENTS.value:
            await self._authorize_student(actor, target, guardian, teacher)
        elif table_name == AttachmentTable.HOMEWORKS.value:
            await self._authorize_homework(target, guardian, teacher, write=True)
        elif table_name == AttachmentTable.STUDENT_HOMEWORKS.value:
            await self._authorize_student_homework(target, guardian, teacher, write=True)
        elif table_name == AttachmentTable.STUDENT_GRADES.value:
            await self._authorize_student_grade(target, guardian, teacher, write=True)
        elif table_name == AttachmentTable.ATTENDANCE_EXCEPTIONS.value:
            await self._authorize_attendance(target, guardian, teacher, write=True)
        elif teacher is not None:
            raise ForbiddenError("Teachers cannot manage exam attachments")

    async def _authorize_student(self, actor: Principal, target: object, guardian, teacher) -> None:
        student = self._as(Student, target)
        if guardian is not None and student.guardian_id != guardian.guardian_id:
            raise ForbiddenError("Guardian may access only linked student attachments")
        if teacher is not None:
            rows, _ = await self.academic.list_enrollments(
                offset=0,
                limit=1,
                student_id=student.student_id,
                class_id=None,
                academic_year_id=None,
                supervisor_id=teacher.teacher_id,
                guardian_id=None,
            )
            if not rows:
                raise ForbiddenError("Teacher may access only supervised student attachments")

    async def _authorize_homework(self, target: object, guardian, teacher, *, write: bool) -> None:
        homework = self._as(Homework, target)
        if teacher is not None and homework.class_subject.teacher_id != teacher.teacher_id:
            raise ForbiddenError("Teacher may access only assigned homework attachments")
        if guardian is not None:
            if write:
                raise ForbiddenError("Guardians cannot manage homework attachments")
            students = await self.academic.list_class_students(homework.class_subject.class_id)
            if not any(student.guardian_id == guardian.guardian_id for student in students):
                raise ForbiddenError("Guardian may access only linked homework attachments")

    async def _authorize_student_homework(
        self, target: object, guardian, teacher, *, write: bool
    ) -> None:
        submission = self._as(StudentHomework, target)
        if guardian is not None and (
            write or submission.student.guardian_id != guardian.guardian_id
        ):
            raise ForbiddenError("Guardian may access only linked student homework attachments")
        await self._authorize_homework(submission.homework, guardian, teacher, write=write)

    async def _authorize_student_grade(
        self, target: object, guardian, teacher, *, write: bool
    ) -> None:
        result = self._as(StudentGrade, target)
        if guardian is not None and (write or result.student.guardian_id != guardian.guardian_id):
            raise ForbiddenError("Guardian may access only linked student grade attachments")
        if teacher is not None:
            enrollment = await self.grading.get_student_enrollment_in_year(
                result.student_id, result.academic_year_id
            )
            if enrollment is None or not await self.grading.teacher_teaches_subject_in_class(
                teacher_id=teacher.teacher_id,
                class_id=enrollment.class_id,
                subject_id=result.grade.subject_id,
            ):
                raise ForbiddenError("Teacher may access only assigned student grade attachments")

    async def _authorize_attendance(
        self, target: object, guardian, teacher, *, write: bool
    ) -> None:
        exception = self._as(AttendanceException, target)
        if guardian is not None and (
            write or exception.student.guardian_id != guardian.guardian_id
        ):
            raise ForbiddenError("Guardian may access only linked attendance attachments")
        if teacher is not None:
            enrollment = await self.attendance.find_enrollment_for_student_date(
                exception.student_id, exception.date
            )
            if enrollment is None or enrollment.class_.supervisor_id != teacher.teacher_id:
                raise ForbiddenError("Teacher may access only supervised attendance attachments")

    async def _profiles(self, actor: Principal):
        guardian = await self.people.get_guardian_by_user(actor.user.user_id)
        if guardian is not None:
            return guardian, None
        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        return None, teacher

    async def _homework_references_active(self, homework: Homework) -> bool:
        return (
            homework.deleted_at is None
            and (await self.academic.get_class(homework.class_subject.class_id)) is not None
            and (await self.teaching.get_subject(homework.class_subject.subject_id)) is not None
            and (await self.people.get_teacher(homework.class_subject.teacher_id)) is not None
        )

    async def _student_homework_references_active(self, submission: StudentHomework) -> bool:
        return (
            submission.student.deleted_at is None
            and await self._homework_references_active(submission.homework)
            and await self.homework.student_is_enrolled_in_homework_class(
                submission.homework,
                submission.student_id,
            )
        )

    async def _exam_references_active(self, exam: Exam) -> bool:
        grade = await self.grading.get_grade(exam.grade_id)
        return grade is not None and grade.subject.deleted_at is None

    async def _student_grade_references_active(self, result: StudentGrade) -> bool:
        return (
            result.grade.deleted_at is None
            and result.grade.subject.deleted_at is None
            and result.student.deleted_at is None
            and await self.grading.get_student_enrollment_in_year(
                result.student_id, result.academic_year_id
            )
            is not None
        )

    @staticmethod
    def _safe_original_name(value: str | None) -> str:
        name = Path(value or "upload").name.replace("\x00", "").strip()
        if not name:
            name = "upload"
        return name[:255]

    @staticmethod
    def _as(expected_type, value):
        if not isinstance(value, expected_type):
            raise RuntimeError("Unexpected attachment target type")
        return value

    @staticmethod
    def _utc_now():
        from datetime import UTC, datetime

        return datetime.now(UTC)

    async def _audit(self, action: str, actor: Principal, attachment: Attachment) -> None:
        await self.audit_logs.add(
            action=action,
            user_id=actor.user.user_id,
            table_name="attachments",
            foreign_key_id=attachment.attachment_id,
            details={
                "target_table": attachment.table_name,
                "target_id": attachment.foreign_key_id,
                "mime_type": attachment.mime_type,
                "size": attachment.size,
            },
        )
