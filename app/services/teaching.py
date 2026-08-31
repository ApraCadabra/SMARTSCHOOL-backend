"""Business rules for subjects, assignments, schedule slots, and availability."""

from datetime import UTC, datetime, time

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.academic import Class
from app.models.people import Teacher
from app.models.teaching import ClassSubject, Day, Session, Subject, TeacherAvailability
from app.repositories.academic import AcademicRepository
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.grading import GradingRepository
from app.repositories.homework import HomeworkRepository
from app.repositories.people import PeopleRepository
from app.repositories.teaching import TeachingRepository
from app.repositories.timetable import TimetableRepository
from app.schemas.classSubject import ClassSubjectCreateRequest, ClassSubjectUpdateRequest
from app.schemas.day import DayCreateRequest, DayUpdateRequest
from app.schemas.page import PagedClassSubjects, PagedSessions, PagedSubjects
from app.schemas.session import SessionCreateRequest, SessionUpdateRequest
from app.schemas.subject import SubjectCreateRequest, SubjectUpdateRequest
from app.schemas.teacherAvailability import TeacherAvailabilityReplaceRequest
from app.services.auth import Principal
from app.services.pagination import pagination_meta


class TeachingService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.teaching = TeachingRepository(session)
        self.academic = AcademicRepository(session)
        self.people = PeopleRepository(session)
        self.homework = HomeworkRepository(session)
        self.grading = GradingRepository(session)
        self.timetable = TimetableRepository(session)
        self.audit_logs = AuditLogRepository(session)

    async def list_subjects(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        grade_level: int | None,
        search: str | None,
        include_deleted: bool,
    ) -> PagedSubjects:
        self._require_admin_for_deleted(actor, include_deleted)
        rows, total = await self.teaching.list_subjects(
            offset=(page - 1) * page_size,
            limit=page_size,
            grade_level=grade_level,
            search=search,
            include_deleted=include_deleted,
        )
        return PagedSubjects(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_subject(
        self,
        actor: Principal,
        subject_id: int,
        *,
        include_deleted: bool = False,
    ) -> Subject:
        self._require_admin_for_deleted(actor, include_deleted)
        subject = await self.teaching.get_subject(subject_id, include_deleted=include_deleted)
        if subject is None:
            raise NotFoundError("Subject not found", code="SUBJECT_NOT_FOUND")
        return subject

    async def create_subject(self, data: SubjectCreateRequest, actor: Principal) -> Subject:
        try:
            subject = await self.teaching.add_subject(
                Subject(
                    grade_level=data.grade_level,
                    name=data.name,
                    total_grade=data.total_grade,
                    number_of_sessions=data.number_of_sessions,
                )
            )
        except IntegrityError as exc:
            raise ConflictError(
                "Subject name already exists for this grade level",
                code="SUBJECT_NAME_CONFLICT",
            ) from exc
        await self._audit("SUBJECT_CREATED", actor, "subjects", subject.subject_id)
        return subject

    async def update_subject(
        self,
        subject_id: int,
        data: SubjectUpdateRequest,
        actor: Principal,
    ) -> Subject:
        subject = await self.teaching.get_subject(subject_id, for_update=True)
        if subject is None:
            raise NotFoundError("Subject not found", code="SUBJECT_NOT_FOUND")
        if (
            "grade_level" in data.model_fields_set
            and data.grade_level != subject.grade_level
            and await self.teaching.subject_has_assignments(subject_id)
        ):
            raise ConflictError(
                "Subject grade level cannot change while assignments exist",
                code="SUBJECT_GRADE_LEVEL_IN_USE",
            )
        if "total_grade" in data.model_fields_set:
            configured_total = await self.grading.grade_value_total(subject_id)
            if configured_total > data.total_grade:
                raise ConflictError(
                    "Subject total grade cannot be below configured grade values",
                    code="SUBJECT_TOTAL_GRADE_IN_USE",
                )
        changes: dict[str, object] = {}
        for field_name in ("grade_level", "name", "total_grade", "number_of_sessions"):
            if field_name in data.model_fields_set:
                value = getattr(data, field_name)
                if value != getattr(subject, field_name):
                    changes[field_name] = {
                        "old": str(getattr(subject, field_name)),
                        "new": str(value),
                    }
                    setattr(subject, field_name, value)
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Subject name already exists for this grade level",
                code="SUBJECT_NAME_CONFLICT",
            ) from exc
        await self._audit(
            "SUBJECT_UPDATED",
            actor,
            "subjects",
            subject.subject_id,
            {"changes": changes},
        )
        return subject

    async def soft_delete_subject(self, subject_id: int, actor: Principal) -> None:
        subject = await self.teaching.get_subject(subject_id, for_update=True)
        if subject is None:
            raise NotFoundError("Subject not found", code="SUBJECT_NOT_FOUND")
        subject.deleted_at = datetime.now(UTC)
        subject.deleted_by = actor.user.user_id
        await self._audit("SUBJECT_SOFT_DELETED", actor, "subjects", subject.subject_id)

    async def restore_subject(self, subject_id: int, actor: Principal) -> Subject:
        subject = await self.teaching.get_subject(
            subject_id,
            include_deleted=True,
            for_update=True,
        )
        if subject is None:
            raise NotFoundError("Subject not found", code="SUBJECT_NOT_FOUND")
        if subject.deleted_at is None:
            raise ConflictError("Subject is already active", code="SUBJECT_ALREADY_ACTIVE")
        subject.deleted_at = None
        subject.deleted_by = None
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Subject name already exists for this grade level",
                code="SUBJECT_NAME_CONFLICT",
            ) from exc
        await self._audit("SUBJECT_RESTORED", actor, "subjects", subject.subject_id)
        return subject

    async def list_class_subjects(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        class_id: int | None,
        subject_id: int | None,
        teacher_id: int | None,
    ) -> PagedClassSubjects:
        guardian_id, scoped_teacher_id = await self._class_scope(actor)
        rows, total = await self.teaching.list_class_subjects(
            offset=(page - 1) * page_size,
            limit=page_size,
            class_id=class_id,
            subject_id=subject_id,
            teacher_id=teacher_id,
            guardian_id=guardian_id,
            scoped_teacher_id=scoped_teacher_id,
        )
        return PagedClassSubjects(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_class_subject(self, actor: Principal, class_subject_id: int) -> ClassSubject:
        class_subject = await self.teaching.get_class_subject(class_subject_id)
        if class_subject is None:
            raise NotFoundError("Class subject not found", code="CLASS_SUBJECT_NOT_FOUND")
        if (
            class_subject.class_.deleted_at is not None
            or class_subject.subject.deleted_at is not None
        ):
            raise NotFoundError("Class subject not found", code="CLASS_SUBJECT_NOT_FOUND")
        teacher = await self.people.get_teacher(class_subject.teacher_id)
        if teacher is None:
            raise NotFoundError("Class subject not found", code="CLASS_SUBJECT_NOT_FOUND")
        await self._authorize_class_subject_read(actor, class_subject)
        return class_subject

    async def create_class_subject(
        self,
        data: ClassSubjectCreateRequest,
        actor: Principal,
    ) -> ClassSubject:
        class_, subject, teacher = await self._active_assignment_references(
            data.class_id,
            data.subject_id,
            data.teacher_id,
            for_update=True,
        )
        self._validate_assignment_grade_level(class_.grade_level, subject.grade_level)
        try:
            class_subject = await self.teaching.add_class_subject(
                ClassSubject(
                    class_id=class_.class_id,
                    subject_id=subject.subject_id,
                    teacher_id=teacher.teacher_id,
                )
            )
        except IntegrityError as exc:
            raise ConflictError(
                "Subject is already assigned to this class",
                code="CLASS_SUBJECT_CONFLICT",
            ) from exc
        await self._audit(
            "CLASS_SUBJECT_CREATED",
            actor,
            "class_subjects",
            class_subject.class_subject_id,
        )
        return class_subject

    async def update_class_subject(
        self,
        class_subject_id: int,
        data: ClassSubjectUpdateRequest,
        actor: Principal,
    ) -> ClassSubject:
        class_subject = await self.teaching.get_class_subject(class_subject_id, for_update=True)
        if class_subject is None:
            raise NotFoundError("Class subject not found", code="CLASS_SUBJECT_NOT_FOUND")
        next_class_id = (
            data.class_id if "class_id" in data.model_fields_set else class_subject.class_id
        )
        next_subject_id = (
            data.subject_id if "subject_id" in data.model_fields_set else class_subject.subject_id
        )
        next_teacher_id = (
            data.teacher_id if "teacher_id" in data.model_fields_set else class_subject.teacher_id
        )
        class_, subject, teacher = await self._active_assignment_references(
            next_class_id,
            next_subject_id,
            next_teacher_id,
            for_update=True,
        )
        self._validate_assignment_grade_level(class_.grade_level, subject.grade_level)
        for timetable_entry in await self.timetable.list_timetable_for_class_subject(
            class_subject.class_subject_id
        ):
            if not await self.timetable.teacher_is_available(
                teacher.teacher_id, timetable_entry.session_id
            ):
                raise ConflictError(
                    "Updated teacher is not available for a current timetable session",
                    code="TEACHER_UNAVAILABLE",
                )
            if await self.timetable.entry_has_conflict(
                session_id=timetable_entry.session_id,
                class_id=class_.class_id,
                teacher_id=teacher.teacher_id,
                exclude_timetable_ids={timetable_entry.timetable_id},
            ):
                raise ConflictError(
                    "Updated assignment conflicts with the current timetable",
                    code="TIMETABLE_SLOT_CONFLICT",
                )
        changes: dict[str, object] = {}
        for field_name, value in (
            ("class_id", class_.class_id),
            ("subject_id", subject.subject_id),
            ("teacher_id", teacher.teacher_id),
        ):
            if value != getattr(class_subject, field_name):
                changes[field_name] = {"old": getattr(class_subject, field_name), "new": value}
                setattr(class_subject, field_name, value)
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Subject is already assigned to this class",
                code="CLASS_SUBJECT_CONFLICT",
            ) from exc
        await self._audit(
            "CLASS_SUBJECT_UPDATED",
            actor,
            "class_subjects",
            class_subject.class_subject_id,
            {"changes": changes},
        )
        return class_subject

    async def delete_class_subject(self, class_subject_id: int, actor: Principal) -> None:
        class_subject = await self.teaching.get_class_subject(class_subject_id, for_update=True)
        if class_subject is None:
            raise NotFoundError("Class subject not found", code="CLASS_SUBJECT_NOT_FOUND")
        if await self.homework.has_homework_for_class_subject(class_subject_id):
            raise ConflictError(
                "Class subject is referenced by homework",
                code="CLASS_SUBJECT_HOMEWORK_IN_USE",
            )
        if await self.timetable.class_subject_has_timetable(class_subject_id):
            raise ConflictError(
                "Class subject is used by the current timetable",
                code="CLASS_SUBJECT_TIMETABLE_IN_USE",
            )
        await self.teaching.delete_class_subject(class_subject)
        await self._audit("CLASS_SUBJECT_DELETED", actor, "class_subjects", class_subject_id)

    async def list_days(self) -> list[Day]:
        return await self.teaching.list_days()

    async def get_day(self, day_id: int) -> Day:
        day = await self.teaching.get_day(day_id)
        if day is None:
            raise NotFoundError("Day not found", code="DAY_NOT_FOUND")
        return day

    async def create_day(self, data: DayCreateRequest, actor: Principal) -> Day:
        try:
            day = await self.teaching.add_day(Day(day=data.day))
        except IntegrityError as exc:
            raise ConflictError("Day already exists", code="DAY_CONFLICT") from exc
        await self._audit("DAY_CREATED", actor, "days", day.day_id)
        return day

    async def update_day(self, day_id: int, data: DayUpdateRequest, actor: Principal) -> Day:
        day = await self.teaching.get_day(day_id, for_update=True)
        if day is None:
            raise NotFoundError("Day not found", code="DAY_NOT_FOUND")
        day.day = data.day
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError("Day already exists", code="DAY_CONFLICT") from exc
        await self._audit("DAY_UPDATED", actor, "days", day.day_id)
        return day

    async def delete_day(self, day_id: int, actor: Principal) -> None:
        day = await self.teaching.get_day(day_id, for_update=True)
        if day is None:
            raise NotFoundError("Day not found", code="DAY_NOT_FOUND")
        if await self.timetable.day_has_timetable(day_id):
            raise ConflictError("Day is used by the current timetable", code="DAY_TIMETABLE_IN_USE")
        await self.teaching.delete_day(day)
        await self._audit("DAY_DELETED", actor, "days", day_id)

    async def list_sessions(self, *, page: int, page_size: int) -> PagedSessions:
        rows, total = await self.teaching.list_sessions(
            offset=(page - 1) * page_size,
            limit=page_size,
        )
        return PagedSessions(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_session(self, session_id: int) -> Session:
        session = await self.teaching.get_session(session_id)
        if session is None:
            raise NotFoundError("Session not found", code="SESSION_NOT_FOUND")
        return session

    async def create_session(self, data: SessionCreateRequest, actor: Principal) -> Session:
        await self._require_day(data.day_id, for_update=True)
        await self._reject_overlapping_session(data.day_id, data.start_time, data.end_time)
        try:
            session = await self.teaching.add_session(
                Session(
                    day_id=data.day_id,
                    start_time=data.start_time,
                    end_time=data.end_time,
                )
            )
        except IntegrityError as exc:
            raise ConflictError(
                "Session conflicts with an existing slot", code="SESSION_CONFLICT"
            ) from exc
        await self._audit("SESSION_CREATED", actor, "sessions", session.session_id)
        return session

    async def update_session(
        self,
        session_id: int,
        data: SessionUpdateRequest,
        actor: Principal,
    ) -> Session:
        session = await self.teaching.get_session(session_id)
        if session is None:
            raise NotFoundError("Session not found", code="SESSION_NOT_FOUND")
        initial_day_id = data.day_id if "day_id" in data.model_fields_set else session.day_id
        await self._require_day(initial_day_id, for_update=True)
        session = await self.teaching.get_session(session_id, for_update=True)
        if session is None:
            raise NotFoundError("Session not found", code="SESSION_NOT_FOUND")
        next_day_id = data.day_id if "day_id" in data.model_fields_set else session.day_id
        next_start = (
            data.start_time if "start_time" in data.model_fields_set else session.start_time
        )
        next_end = data.end_time if "end_time" in data.model_fields_set else session.end_time
        if next_start >= next_end:
            raise ConflictError("start_time must be before end_time", code="SESSION_TIME_ORDER")
        if next_day_id != initial_day_id:
            await self._require_day(next_day_id, for_update=True)
        await self._reject_overlapping_session(
            next_day_id,
            next_start,
            next_end,
            exclude_id=session.session_id,
        )
        changes: dict[str, object] = {}
        for field_name, value in (
            ("day_id", next_day_id),
            ("start_time", next_start),
            ("end_time", next_end),
        ):
            if value != getattr(session, field_name):
                changes[field_name] = {"old": str(getattr(session, field_name)), "new": str(value)}
                setattr(session, field_name, value)
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Session conflicts with an existing slot", code="SESSION_CONFLICT"
            ) from exc
        await self._audit(
            "SESSION_UPDATED",
            actor,
            "sessions",
            session.session_id,
            {"changes": changes},
        )
        return session

    async def delete_session(self, session_id: int, actor: Principal) -> None:
        session = await self.teaching.get_session(session_id, for_update=True)
        if session is None:
            raise NotFoundError("Session not found", code="SESSION_NOT_FOUND")
        if await self.timetable.session_has_timetable(session_id):
            raise ConflictError(
                "Session is used by the current timetable", code="SESSION_TIMETABLE_IN_USE"
            )
        await self.teaching.delete_session(session)
        await self._audit("SESSION_DELETED", actor, "sessions", session_id)

    async def get_teacher_availability(
        self,
        teacher_id: int,
        actor: Principal,
        *,
        day_id: int | None = None,
    ) -> list[TeacherAvailability]:
        teacher = await self.people.get_teacher(teacher_id)
        if teacher is None:
            raise NotFoundError("Teacher not found", code="TEACHER_NOT_FOUND")
        await self._authorize_availability_read(actor, teacher.teacher_id)
        return await self.teaching.list_teacher_availability(teacher.teacher_id, day_id=day_id)

    async def get_my_teacher_availability(
        self,
        actor: Principal,
        *,
        day_id: int | None = None,
    ) -> list[TeacherAvailability]:
        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if teacher is None:
            raise ForbiddenError("Only teachers may access their availability")
        return await self.teaching.list_teacher_availability(teacher.teacher_id, day_id=day_id)

    async def replace_my_teacher_availability(
        self,
        data: TeacherAvailabilityReplaceRequest,
        actor: Principal,
    ) -> list[TeacherAvailability]:
        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if teacher is None:
            raise ForbiddenError("Only teachers may update their availability")
        return await self.replace_teacher_availability(teacher.teacher_id, data, actor)

    async def replace_teacher_availability(
        self,
        teacher_id: int,
        data: TeacherAvailabilityReplaceRequest,
        actor: Principal,
    ) -> list[TeacherAvailability]:
        teacher = await self.people.get_teacher(teacher_id, for_update=True)
        if teacher is None:
            raise NotFoundError("Teacher not found", code="TEACHER_NOT_FOUND")
        await self._authorize_availability_write(actor, teacher.teacher_id)
        sessions = await self.teaching.get_sessions_by_ids(data.session_ids)
        if len(sessions) != len(data.session_ids):
            raise NotFoundError("One or more sessions were not found", code="SESSION_NOT_FOUND")
        current_timetable_sessions = await self.timetable.teacher_timetable_session_ids(
            teacher.teacher_id
        )
        if not current_timetable_sessions.issubset(set(data.session_ids)):
            raise ConflictError(
                "Teacher availability cannot remove a current timetable session",
                code="TEACHER_AVAILABILITY_TIMETABLE_CONFLICT",
            )
        availability = await self.teaching.replace_teacher_availability(
            teacher.teacher_id, sessions
        )
        await self._audit(
            "TEACHER_AVAILABILITY_REPLACED",
            actor,
            "teachers",
            teacher.teacher_id,
            {"session_ids": sorted(data.session_ids)},
        )
        return availability

    async def _active_assignment_references(
        self,
        class_id: int,
        subject_id: int,
        teacher_id: int,
        *,
        for_update: bool = False,
    ) -> tuple[Class, Subject, Teacher]:
        class_ = await self.academic.get_class(class_id, for_update=for_update)
        if class_ is None:
            raise NotFoundError("Class not found", code="CLASS_NOT_FOUND")
        subject = await self.teaching.get_subject(subject_id, for_update=for_update)
        if subject is None:
            raise NotFoundError("Subject not found", code="SUBJECT_NOT_FOUND")
        teacher = await self.people.get_teacher(teacher_id, for_update=for_update)
        if teacher is None:
            raise NotFoundError("Teacher not found", code="TEACHER_NOT_FOUND")
        return class_, subject, teacher

    @staticmethod
    def _validate_assignment_grade_level(class_grade_level: int, subject_grade_level: int) -> None:
        if class_grade_level != subject_grade_level:
            raise ConflictError(
                "Class and subject grade levels must match",
                code="CLASS_SUBJECT_GRADE_LEVEL_MISMATCH",
            )

    async def _class_scope(self, actor: Principal) -> tuple[int | None, int | None]:
        if "classes.manage" in actor.permissions:
            return None, None
        guardian = await self.people.get_guardian_by_user(actor.user.user_id)
        if guardian is not None:
            return guardian.guardian_id, None
        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if teacher is not None:
            return None, teacher.teacher_id
        return None, None

    async def _authorize_class_subject_read(
        self,
        actor: Principal,
        class_subject: ClassSubject,
    ) -> None:
        guardian_id, teacher_id = await self._class_scope(actor)
        if teacher_id is not None and teacher_id not in {
            class_subject.teacher_id,
            class_subject.class_.supervisor_id,
        }:
            raise ForbiddenError("Teacher may access only relevant class assignments")
        if guardian_id is not None:
            students = await self.academic.list_class_students(class_subject.class_id)
            if not any(student.guardian_id == guardian_id for student in students):
                raise ForbiddenError("Guardian may access only linked students' assignments")

    async def _require_day(self, day_id: int, *, for_update: bool = False) -> Day:
        day = await self.teaching.get_day(day_id, for_update=for_update)
        if day is None:
            raise NotFoundError("Day not found", code="DAY_NOT_FOUND")
        return day

    async def _reject_overlapping_session(
        self,
        day_id: int,
        start_time: time,
        end_time: time,
        *,
        exclude_id: int | None = None,
    ) -> None:
        if await self.teaching.find_overlapping_session(
            day_id,
            start_time,
            end_time,
            exclude_id=exclude_id,
        ):
            raise ConflictError("Session overlaps an existing slot", code="SESSION_OVERLAP")

    async def _authorize_availability_write(self, actor: Principal, teacher_id: int) -> None:
        actor_teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if actor_teacher is not None and actor_teacher.teacher_id != teacher_id:
            raise ForbiddenError("Teachers may update only their own availability")

    async def _authorize_availability_read(self, actor: Principal, teacher_id: int) -> None:
        if actor.user.role.name == "Admin":
            return
        actor_teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if actor_teacher is None or actor_teacher.teacher_id != teacher_id:
            raise ForbiddenError("Teachers may view only their own availability")

    @staticmethod
    def _require_admin_for_deleted(actor: Principal, include_deleted: bool) -> None:
        if include_deleted and actor.user.role.name != "Admin":
            raise ForbiddenError("Only administrators may include deleted records")

    async def _audit(
        self,
        action: str,
        actor: Principal,
        table_name: str,
        foreign_key_id: int,
        details: dict[str, object] | None = None,
    ) -> None:
        await self.audit_logs.add(
            action=action,
            user_id=actor.user.user_id,
            table_name=table_name,
            foreign_key_id=foreign_key_id,
            details=details,
        )
