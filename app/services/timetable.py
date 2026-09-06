"""Current timetable rules and transactional timetable generation."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.teaching import ClassSubject, Session
from app.models.timetable import Timetable as TimetableEntry
from app.repositories.academic import AcademicRepository
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.people import PeopleRepository
from app.repositories.teaching import TeachingRepository
from app.repositories.timetable import TimetableRepository
from app.schemas.page import PagedTimetables
from app.schemas.timetable import (
    Timetable,
    TimetableCommitRequest,
    TimetableCommitResult,
    TimetableConflict,
    TimetableCreateRequest,
    TimetableGenerateRequest,
    TimetableGenerationResult,
    TimetableUpdateRequest,
    TimetableValidationResult,
)
from app.services.auth import Principal
from app.services.notifications import NotificationService
from app.services.pagination import pagination_meta

MAX_SUBJECT_SESSIONS_PER_DAY = 2
MAX_GENERATION_SEARCH_NODES = 100_000


@dataclass(frozen=True, slots=True)
class PlannedEntry:
    session: Session
    class_subject: ClassSubject


class TimetableService:
    """Manage the deliberately history-free current timetable."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.academic = AcademicRepository(session)
        self.audit_logs = AuditLogRepository(session)
        self.people = PeopleRepository(session)
        self.teaching = TeachingRepository(session)
        self.timetable = TimetableRepository(session)
        self.notifications = NotificationService(session)

    async def list_timetable(
        self,
        actor: Principal,
        *,
        page: int,
        page_size: int,
        class_id: int | None,
        teacher_id: int | None,
    ) -> PagedTimetables:
        guardian_id, scoped_teacher_id = await self._read_scope(actor)
        rows, total = await self.timetable.list_timetable(
            offset=(page - 1) * page_size,
            limit=page_size,
            class_id=class_id,
            teacher_id=teacher_id,
            guardian_id=guardian_id,
            scoped_teacher_id=scoped_teacher_id,
        )
        return PagedTimetables(
            items=rows,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_timetable(self, actor: Principal, timetable_id: int) -> TimetableEntry:
        entry = await self.timetable.get_timetable(timetable_id)
        if entry is None or not await self._entry_references_active(entry):
            raise NotFoundError("Timetable entry not found", code="TIMETABLE_NOT_FOUND")
        await self._authorize_read(actor, entry)
        return entry

    async def create_timetable(
        self, data: TimetableCreateRequest, actor: Principal
    ) -> TimetableEntry:
        session, class_subject = await self._active_references(
            data.session_id, data.class_subject_id, for_update=True
        )
        await self._ensure_session_count_can_increase(class_subject)
        await self._validate_entry(session, class_subject)
        try:
            entry = await self.timetable.add_timetable(
                TimetableEntry(
                    session_id=session.session_id, class_subject_id=class_subject.class_subject_id
                )
            )
        except IntegrityError as exc:
            raise ConflictError(
                "Timetable entry already exists", code="TIMETABLE_CONFLICT"
            ) from exc
        await self.notifications.notify_timetable_change(
            {class_subject.class_subject_id},
            actor_user_id=actor.user.user_id,
            operation_key=self._operation_key("created", [entry.timetable_id]),
        )
        await self._audit("TIMETABLE_CREATED", actor, entry.timetable_id)
        return entry

    async def update_timetable(
        self, timetable_id: int, data: TimetableUpdateRequest, actor: Principal
    ) -> TimetableEntry:
        entry = await self.timetable.get_timetable(timetable_id, for_update=True)
        if entry is None:
            raise NotFoundError("Timetable entry not found", code="TIMETABLE_NOT_FOUND")
        next_session_id = (
            data.session_id if "session_id" in data.model_fields_set else entry.session_id
        )
        next_class_subject_id = (
            data.class_subject_id
            if "class_subject_id" in data.model_fields_set
            else entry.class_subject_id
        )
        session, class_subject = await self._active_references(
            next_session_id, next_class_subject_id, for_update=True
        )
        if next_class_subject_id != entry.class_subject_id:
            previous_class_subject = entry.class_subject
            await self._ensure_session_count_can_decrease(previous_class_subject)
            await self._ensure_session_count_can_increase(class_subject)
        await self._validate_entry(session, class_subject, exclude_timetable_id=entry.timetable_id)
        changes: dict[str, object] = {}
        for field_name, value in (
            ("session_id", session.session_id),
            ("class_subject_id", class_subject.class_subject_id),
        ):
            if value != getattr(entry, field_name):
                changes[field_name] = {"old": getattr(entry, field_name), "new": value}
                setattr(entry, field_name, value)
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Timetable entry already exists", code="TIMETABLE_CONFLICT"
            ) from exc
        if changes:
            await self.notifications.notify_timetable_change(
                {class_subject.class_subject_id},
                actor_user_id=actor.user.user_id,
                operation_key=self._operation_key(
                    "updated", [entry.timetable_id, entry.session_id, entry.class_subject_id]
                ),
            )
        await self._audit("TIMETABLE_UPDATED", actor, entry.timetable_id, {"changes": changes})
        return entry

    async def delete_timetable(self, timetable_id: int, actor: Principal) -> None:
        entry = await self.timetable.get_timetable(timetable_id, for_update=True)
        if entry is None:
            raise NotFoundError("Timetable entry not found", code="TIMETABLE_NOT_FOUND")
        await self._ensure_session_count_can_decrease(entry.class_subject)
        class_subject_id = entry.class_subject_id
        await self.timetable.delete_timetable(entry)
        await self.notifications.notify_timetable_change(
            {class_subject_id},
            actor_user_id=actor.user.user_id,
            operation_key=self._operation_key("deleted", [timetable_id]),
        )
        await self._audit("TIMETABLE_DELETED", actor, timetable_id)

    async def commit_timetable_draft(
        self, data: TimetableCommitRequest, actor: Principal
    ) -> TimetableCommitResult:
        entries = await self.timetable.list_timetable_for_update()
        entries_by_id = {entry.timetable_id: entry for entry in entries}
        requested_sessions = {entry.timetable_id: entry.session_id for entry in data.entries}
        if any(timetable_id not in entries_by_id for timetable_id in requested_sessions):
            raise NotFoundError("Timetable entry not found", code="TIMETABLE_NOT_FOUND")

        sessions: dict[int, Session] = {}
        for entry in entries:
            if not await self._entry_references_active(entry):
                raise NotFoundError("Timetable entry not found", code="TIMETABLE_NOT_FOUND")
            next_session_id = requested_sessions.get(entry.timetable_id, entry.session_id)
            if next_session_id not in sessions:
                session = await self.teaching.get_session(next_session_id, for_update=True)
                if session is None:
                    raise NotFoundError("Session not found", code="SESSION_NOT_FOUND")
                sessions[next_session_id] = session

        conflicts = await self._draft_conflicts(entries, requested_sessions)
        if conflicts:
            return TimetableCommitResult(valid=False, entries=[], conflicts=conflicts)

        changed_class_subject_ids = {
            entries_by_id[timetable_id].class_subject_id
            for timetable_id, session_id in requested_sessions.items()
            if entries_by_id[timetable_id].session_id != session_id
        }
        for timetable_id, session_id in requested_sessions.items():
            entries_by_id[timetable_id].session_id = session_id
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Timetable changes conflict with the current timetable",
                code="TIMETABLE_CONFLICT",
            ) from exc
        if changed_class_subject_ids:
            await self.notifications.notify_timetable_change(
                changed_class_subject_ids,
                actor_user_id=actor.user.user_id,
                operation_key=self._operation_key(
                    "draft",
                    [
                        value
                        for timetable_id, session_id in sorted(requested_sessions.items())
                        for value in (timetable_id, session_id)
                    ],
                ),
            )
        await self._audit(
            "TIMETABLE_DRAFT_COMMITTED",
            actor,
            None,
            {"entry_count": len(requested_sessions)},
        )
        return TimetableCommitResult(
            valid=True,
            entries=[entries_by_id[timetable_id] for timetable_id in requested_sessions],
            conflicts=[],
        )

    async def validate_current_timetable(self, actor: Principal) -> TimetableValidationResult:
        """Report persisted timetable conflicts without modifying the timetable."""
        entries = await self.timetable.list_timetable_for_validation()
        conflicts = await self._draft_conflicts(entries, {})
        return TimetableValidationResult(valid=not conflicts, conflicts=conflicts)

    async def generate_timetable(
        self, data: TimetableGenerateRequest, actor: Principal
    ) -> TimetableGenerationResult:
        academic_year = await self.academic.get_latest_academic_year()
        if academic_year is None:
            raise NotFoundError("No academic year found", code="CURRENT_ACADEMIC_YEAR_NOT_FOUND")
        academic_year_id = academic_year.academic_year_id

        class_subjects = await self.timetable.list_active_class_subjects_for_year(academic_year_id)
        sessions = await self.timetable.list_sessions_for_generation()
        available_pairs = await self.timetable.available_teacher_session_pairs()
        planned, conflicts = self._plan(class_subjects, sessions, available_pairs)
        if conflicts:
            return TimetableGenerationResult(valid=False, entries=[], conflicts=conflicts)

        if data.commit:
            entries = await self.timetable.replace_current_timetable(
                [
                    TimetableEntry(
                        session_id=plan.session.session_id,
                        class_subject_id=plan.class_subject.class_subject_id,
                    )
                    for plan in planned
                ]
            )
            await self._audit(
                "TIMETABLE_GENERATED",
                actor,
                None,
                {
                    "academic_year_id": academic_year_id,
                    "entry_count": len(entries),
                    "replacement": True,
                },
            )
            await self.notifications.notify_timetable_change(
                {plan.class_subject.class_subject_id for plan in planned},
                actor_user_id=actor.user.user_id,
                operation_key=self._operation_key(
                    "generated",
                    [
                        value
                        for plan in planned
                        for value in (plan.session.session_id, plan.class_subject.class_subject_id)
                    ],
                ),
            )
            return TimetableGenerationResult(valid=True, entries=entries, conflicts=[])

        # Preview entries have no persisted primary keys. The contract nevertheless requires
        # timetable_id, so their one-based order is returned as an ephemeral projection id.
        return TimetableGenerationResult(
            valid=True,
            entries=[
                Timetable(
                    timetable_id=index,
                    session_id=plan.session.session_id,
                    class_subject_id=plan.class_subject.class_subject_id,
                )
                for index, plan in enumerate(planned, start=1)
            ],
            conflicts=[],
        )

    async def _active_references(
        self, session_id: int, class_subject_id: int, *, for_update: bool
    ) -> tuple[Session, ClassSubject]:
        session = await self.teaching.get_session(session_id, for_update=for_update)
        if session is None:
            raise NotFoundError("Session not found", code="SESSION_NOT_FOUND")
        class_subject = await self.teaching.get_class_subject(
            class_subject_id, for_update=for_update
        )
        if class_subject is None or not await self._class_subject_references_active(class_subject):
            raise NotFoundError("Class subject not found", code="CLASS_SUBJECT_NOT_FOUND")
        return session, class_subject

    async def _validate_entry(
        self,
        session: Session,
        class_subject: ClassSubject,
        *,
        exclude_timetable_id: int | None = None,
        exclude_timetable_ids: set[int] | None = None,
    ) -> None:
        if not await self.timetable.teacher_is_available(
            class_subject.teacher_id, session.session_id
        ):
            raise ConflictError(
                "Teacher is not available for the selected session",
                code="TEACHER_UNAVAILABLE",
            )
        excluded_ids = set(exclude_timetable_ids or ())
        if exclude_timetable_id is not None:
            excluded_ids.add(exclude_timetable_id)
        if await self.timetable.entry_has_conflict(
            session_id=session.session_id,
            class_id=class_subject.class_id,
            teacher_id=class_subject.teacher_id,
            exclude_timetable_ids=excluded_ids,
        ):
            raise ConflictError(
                "The class or teacher is already scheduled in the selected session",
                code="TIMETABLE_SLOT_CONFLICT",
            )

    async def _ensure_session_count_can_increase(self, class_subject: ClassSubject) -> None:
        entries = await self.timetable.list_timetable_for_class_subject(
            class_subject.class_subject_id
        )
        required = class_subject.subject.number_of_sessions
        if len(entries) >= required:
            raise ConflictError(
                "The subject already has its required number of sessions",
                code="SUBJECT_SESSION_COUNT_EXCEEDED",
            )

    async def _ensure_session_count_can_decrease(self, class_subject: ClassSubject) -> None:
        entries = await self.timetable.list_timetable_for_class_subject(
            class_subject.class_subject_id
        )
        required = class_subject.subject.number_of_sessions
        if len(entries) <= required:
            raise ConflictError(
                "The subject must keep its required number of sessions",
                code="SUBJECT_SESSION_COUNT_BELOW_REQUIRED",
            )

    async def _draft_conflicts(
        self,
        entries: list[TimetableEntry],
        requested_sessions: dict[int, int],
    ) -> list[TimetableConflict]:
        """Return every conflict in a proposed draft without modifying the database."""
        by_class_session: dict[tuple[int, int], list[TimetableEntry]] = defaultdict(list)
        by_teacher_session: dict[tuple[int, int], list[TimetableEntry]] = defaultdict(list)
        by_subject_session: dict[tuple[int, int], list[TimetableEntry]] = defaultdict(list)

        for entry in entries:
            session_id = requested_sessions.get(entry.timetable_id, entry.session_id)
            class_subject = entry.class_subject
            by_class_session[(session_id, class_subject.class_id)].append(entry)
            by_teacher_session[(session_id, class_subject.teacher_id)].append(entry)
            by_subject_session[(session_id, class_subject.class_subject_id)].append(entry)

        def conflict(
            session_id: int, conflict_type: str, conflicting_entries: list[TimetableEntry]
        ) -> TimetableConflict:
            return TimetableConflict(
                session_id=session_id,
                conflict_type=conflict_type,
                class_subject_ids=sorted(
                    {entry.class_subject_id for entry in conflicting_entries}
                ),
                teacher_ids=sorted(
                    {entry.class_subject.teacher_id for entry in conflicting_entries}
                ),
            )

        conflicts: list[TimetableConflict] = []
        for (session_id, _), conflicting_entries in by_class_session.items():
            if len(conflicting_entries) > 1:
                conflicts.append(
                    conflict(session_id, "CLASS_SESSION_CONFLICT", conflicting_entries)
                )
        for (session_id, _), conflicting_entries in by_teacher_session.items():
            if len(conflicting_entries) > 1:
                conflicts.append(
                    conflict(session_id, "TEACHER_SESSION_CONFLICT", conflicting_entries)
                )
        for (session_id, _), conflicting_entries in by_subject_session.items():
            if len(conflicting_entries) > 1:
                conflicts.append(
                    conflict(session_id, "DUPLICATE_CLASS_SUBJECT_SESSION", conflicting_entries)
                )
        for (session_id, teacher_id), conflicting_entries in by_teacher_session.items():
            if not await self.timetable.teacher_is_available(teacher_id, session_id):
                conflicts.append(
                    conflict(session_id, "TEACHER_UNAVAILABLE", conflicting_entries)
                )
        return conflicts

    async def _class_subject_references_active(self, class_subject: ClassSubject) -> bool:
        return (
            class_subject.class_.deleted_at is None
            and class_subject.subject.deleted_at is None
            and await self.people.get_teacher(class_subject.teacher_id) is not None
        )

    async def _entry_references_active(self, entry: TimetableEntry) -> bool:
        return await self._class_subject_references_active(entry.class_subject)

    async def _read_scope(self, actor: Principal) -> tuple[int | None, int | None]:
        guardian = await self.people.get_guardian_by_user(actor.user.user_id)
        if guardian is not None:
            return guardian.guardian_id, None
        teacher = await self.people.get_teacher_by_user(actor.user.user_id)
        if teacher is not None:
            return None, teacher.teacher_id
        return None, None

    async def _authorize_read(self, actor: Principal, entry: TimetableEntry) -> None:
        guardian_id, teacher_id = await self._read_scope(actor)
        if teacher_id is not None and teacher_id not in {
            entry.class_subject.teacher_id,
            entry.class_subject.class_.supervisor_id,
        }:
            raise ForbiddenError("Teacher may access only relevant timetable entries")
        if guardian_id is not None:
            students = await self.academic.list_class_students(entry.class_subject.class_id)
            if not any(student.guardian_id == guardian_id for student in students):
                raise ForbiddenError("Guardian may access only linked students' timetable entries")

    def _plan(
        self,
        class_subjects: list[ClassSubject],
        sessions: list[Session],
        available_pairs: set[tuple[int, int]],
    ) -> tuple[list[PlannedEntry], list[str]]:
        sessions_by_teacher: dict[int, list[Session]] = defaultdict(list)
        for class_subject in class_subjects:
            sessions_by_teacher[class_subject.teacher_id] = [
                session
                for session in sessions
                if (class_subject.teacher_id, session.session_id) in available_pairs
            ]

        conflicts: list[str] = []
        tasks: list[ClassSubject] = []
        for class_subject in class_subjects:
            candidates = sessions_by_teacher[class_subject.teacher_id]
            required = class_subject.subject.number_of_sessions
            daily_capacity = sum(
                min(
                    MAX_SUBJECT_SESSIONS_PER_DAY,
                    sum(1 for session in candidates if session.day_id == day_id),
                )
                for day_id in {session.day_id for session in candidates}
            )
            if len(candidates) < required or daily_capacity < required:
                conflicts.append(
                    f"ClassSubject {class_subject.class_subject_id} requires {required} sessions; "
                    "teacher availability cannot meet it with the two-per-day cap."
                )
                continue
            tasks.extend([class_subject] * required)
        if conflicts:
            return [], conflicts

        tasks.sort(
            key=lambda item: (
                len(sessions_by_teacher[item.teacher_id]),
                -item.subject.number_of_sessions,
            )
        )
        class_busy: set[tuple[int, int]] = set()
        teacher_busy: set[tuple[int, int]] = set()
        subject_daily_count: Counter[tuple[int, int]] = Counter()
        planned: list[PlannedEntry] = []
        node_count = 0

        def assign(index: int) -> bool:
            nonlocal node_count
            if index == len(tasks):
                return True
            node_count += 1
            if node_count > MAX_GENERATION_SEARCH_NODES:
                return False
            class_subject = tasks[index]
            candidates = [
                session
                for session in sessions_by_teacher[class_subject.teacher_id]
                if (class_subject.class_id, session.session_id) not in class_busy
                and (class_subject.teacher_id, session.session_id) not in teacher_busy
                and subject_daily_count[(class_subject.class_subject_id, session.day_id)]
                < MAX_SUBJECT_SESSIONS_PER_DAY
            ]
            candidates.sort(
                key=lambda session: (
                    subject_daily_count[(class_subject.class_subject_id, session.day_id)],
                    session.day_id,
                    session.start_time,
                    session.session_id,
                )
            )
            for session in candidates:
                class_key = (class_subject.class_id, session.session_id)
                teacher_key = (class_subject.teacher_id, session.session_id)
                daily_key = (class_subject.class_subject_id, session.day_id)
                class_busy.add(class_key)
                teacher_busy.add(teacher_key)
                subject_daily_count[daily_key] += 1
                planned.append(PlannedEntry(session=session, class_subject=class_subject))
                if assign(index + 1):
                    return True
                planned.pop()
                subject_daily_count[daily_key] -= 1
                class_busy.remove(class_key)
                teacher_busy.remove(teacher_key)
            return False

        if assign(0):
            return planned, []
        if node_count > MAX_GENERATION_SEARCH_NODES:
            return [], ["Timetable generation exceeded the scheduling search limit."]
        return [], ["No timetable can satisfy the teacher, class, and daily subject constraints."]

    async def _audit(
        self,
        action: str,
        actor: Principal,
        foreign_key_id: int | None,
        details: dict[str, object] | None = None,
    ) -> None:
        await self.audit_logs.add(
            action=action,
            user_id=actor.user.user_id,
            table_name="timetables",
            foreign_key_id=foreign_key_id,
            details=details,
        )

    @staticmethod
    def _operation_key(prefix: str, values: list[int]) -> str:
        digest = sha256(",".join(str(value) for value in values).encode()).hexdigest()
        return f"{prefix}:{digest}"
