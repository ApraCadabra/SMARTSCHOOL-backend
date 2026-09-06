"""Legacy CSV student-import validation and atomic commit rules."""

import csv
from datetime import UTC, date, datetime
from io import StringIO
from uuid import uuid4

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import Gender
from app.core.exceptions import ApplicationError, ConflictError, NotFoundError
from app.models.academic import Enrollment
from app.models.import_job import ImportJob
from app.models.people import Student
from app.repositories.academic import AcademicRepository
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.import_jobs import ImportJobRepository
from app.repositories.people import PeopleRepository
from app.schemas.job import JobAcceptedResponse, JobState, JobStatus
from app.services.auth import Principal

REQUIRED_COLUMNS = {"guardian_id", "name", "gender", "date_of_birth"}
OPTIONAL_COLUMNS = {"address", "class_id"}


class ImportService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.academic = AcademicRepository(session)
        self.audit_logs = AuditLogRepository(session)
        self.jobs = ImportJobRepository(session)
        self.people = PeopleRepository(session)

    async def validate_student_import(
        self,
        *,
        content: bytes,
        academic_year_id: int,
        dry_run: bool,
        actor: Principal,
    ) -> JobAcceptedResponse:
        if await self.academic.get_academic_year(academic_year_id) is None:
            raise NotFoundError("Academic year not found", code="ACADEMIC_YEAR_NOT_FOUND")
        rows = self._parse_csv(content)
        normalized, errors, duplicates = await self._validate_rows(rows, academic_year_id)
        summary = {
            "total_rows": len(rows),
            "valid_rows": len(normalized),
            "duplicate_rows": len(duplicates),
            "dry_run": dry_run,
        }
        job = await self.jobs.add(
            ImportJob(
                job_id=str(uuid4()),
                academic_year_id=academic_year_id,
                submitted_by_id=actor.user.user_id,
                status=JobState.VALIDATED.value,
                rows=normalized,
                summary={**summary, "duplicates": duplicates},
                errors=errors,
                created_at=datetime.now(UTC),
            )
        )
        await self.audit_logs.add(
            action="STUDENT_IMPORT_VALIDATED",
            user_id=actor.user.user_id,
            table_name="import_jobs",
            foreign_key_id=None,
            details={"job_id": job.job_id, **summary},
        )
        if not dry_run and not errors and not duplicates:
            await self._commit(job, actor)
        return JobAcceptedResponse(job_id=job.job_id, status=JobState(job.status))

    async def get_job(self, job_id: str, actor: Principal) -> JobStatus:
        job = await self.jobs.get(job_id)
        if job is None:
            raise NotFoundError("Import job not found", code="IMPORT_JOB_NOT_FOUND")
        return self._job_status(job)

    async def commit_student_import(self, job_id: str, actor: Principal) -> JobStatus:
        job = await self.jobs.get(job_id, for_update=True)
        if job is None:
            raise NotFoundError("Import job not found", code="IMPORT_JOB_NOT_FOUND")
        if job.status != JobState.VALIDATED.value:
            raise ConflictError(
                "Import job is not ready to commit", code="IMPORT_JOB_NOT_VALIDATED"
            )
        if job.errors or (job.summary or {}).get("duplicates"):
            raise ConflictError(
                "Import job has validation issues requiring review",
                code="IMPORT_REVIEW_REQUIRED",
            )
        await self._commit(job, actor)
        return self._job_status(job)

    async def _commit(self, job: ImportJob, actor: Principal) -> None:
        academic_year = await self.academic.get_academic_year(job.academic_year_id, for_update=True)
        if academic_year is None:
            raise NotFoundError("Academic year not found", code="ACADEMIC_YEAR_NOT_FOUND")
        created = 0
        try:
            for row in job.rows:
                await self._revalidate_row(row, job.academic_year_id)
                duplicate = await self.people.find_active_student_duplicate(
                    guardian_id=int(row["guardian_id"]),
                    name=str(row["name"]),
                    date_of_birth=date.fromisoformat(str(row["date_of_birth"])),
                )
                if duplicate is not None:
                    raise ConflictError(
                        "Import conflicts with an existing student", code="IMPORT_CONFLICT"
                    )
                student = await self.people.add_student(
                    Student(
                        guardian_id=row["guardian_id"],
                        name=row["name"],
                        address=row.get("address"),
                        gender=Gender(row["gender"]),
                        date_of_birth=date.fromisoformat(row["date_of_birth"]),
                        is_verified=False,
                    )
                )
                if row.get("class_id") is not None:
                    await self.academic.add_enrollment(
                        Enrollment(student_id=student.student_id, class_id=row["class_id"])
                    )
                await self.audit_logs.add(
                    action="STUDENT_IMPORTED",
                    user_id=actor.user.user_id,
                    table_name="students",
                    foreign_key_id=student.student_id,
                    details={"job_id": job.job_id, "is_verified": False},
                )
                created += 1
            job.status = JobState.COMPLETED.value
            job.completed_at = datetime.now(UTC)
            job.summary = {**(job.summary or {}), "created_students": created}
            await self.audit_logs.add(
                action="STUDENT_IMPORT_COMPLETED",
                user_id=actor.user.user_id,
                table_name="import_jobs",
                details={"job_id": job.job_id, "created_students": created},
            )
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Import conflicts with current data", code="IMPORT_CONFLICT"
            ) from exc

    @staticmethod
    def _parse_csv(content: bytes) -> list[dict[str, str]]:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ApplicationError(
                "Import file must be UTF-8 CSV", code="IMPORT_INVALID_ENCODING"
            ) from exc
        reader = csv.DictReader(StringIO(text))
        headers = set(reader.fieldnames or [])
        if not REQUIRED_COLUMNS.issubset(headers):
            missing = ", ".join(sorted(REQUIRED_COLUMNS - headers))
            raise ApplicationError(
                f"Import CSV is missing required columns: {missing}", code="IMPORT_INVALID_COLUMNS"
            )
        unexpected = headers - REQUIRED_COLUMNS - OPTIONAL_COLUMNS
        if unexpected:
            raise ApplicationError(
                f"Import CSV has unsupported columns: {', '.join(sorted(unexpected))}",
                code="IMPORT_INVALID_COLUMNS",
            )
        rows = list(reader)
        if not rows:
            raise ApplicationError("Import CSV has no data rows", code="IMPORT_EMPTY")
        return rows

    async def _validate_rows(
        self, rows: list[dict[str, str]], academic_year_id: int
    ) -> tuple[list[dict[str, object]], list[str], list[dict[str, object]]]:
        normalized: list[dict[str, object]] = []
        errors: list[str] = []
        duplicates: list[dict[str, object]] = []
        seen: set[tuple[int, str, str]] = set()
        for line, raw in enumerate(rows, start=2):
            try:
                row = self._normalize_row(raw)
                row["source_line"] = line
                key = (row["guardian_id"], row["name"].casefold(), row["date_of_birth"])
                if key in seen:
                    duplicates.append({"line": line, "reason": "duplicate row in file"})
                    continue
                seen.add(key)
                await self._revalidate_row(row, academic_year_id)
                normalized.append(row)
            except (ValueError, ApplicationError, NotFoundError, ConflictError) as exc:
                errors.append(f"line {line}: {getattr(exc, 'message', str(exc))}")
        for row in normalized:
            existing = await self.people.find_active_student_duplicate(
                guardian_id=row["guardian_id"],
                name=row["name"],
                date_of_birth=date.fromisoformat(row["date_of_birth"]),
            )
            if existing is not None:
                duplicates.append(
                    {
                        "line": row["source_line"],
                        "reason": "likely existing student",
                        "student_id": existing.student_id,
                    }
                )
        return normalized, errors, duplicates

    @staticmethod
    def _normalize_row(raw: dict[str, str]) -> dict[str, object]:
        try:
            guardian_id = int((raw.get("guardian_id") or "").strip())
            if guardian_id <= 0:
                raise ValueError
        except ValueError as exc:
            raise ApplicationError("guardian_id must be a positive integer") from exc
        name = (raw.get("name") or "").strip()
        if not name or len(name) > 150:
            raise ApplicationError("name is required and may not exceed 150 characters")
        try:
            gender = Gender((raw.get("gender") or "").strip().upper()).value
        except ValueError as exc:
            raise ApplicationError("gender must be MALE or FEMALE") from exc
        try:
            date_of_birth = date.fromisoformat((raw.get("date_of_birth") or "").strip()).isoformat()
        except ValueError as exc:
            raise ApplicationError("date_of_birth must use YYYY-MM-DD") from exc
        class_value = (raw.get("class_id") or "").strip()
        try:
            class_id = int(class_value) if class_value else None
            if class_id is not None and class_id <= 0:
                raise ValueError
        except ValueError as exc:
            raise ApplicationError("class_id must be a positive integer when present") from exc
        address = (raw.get("address") or "").strip() or None
        return {
            "guardian_id": guardian_id,
            "name": name,
            "address": address,
            "gender": gender,
            "date_of_birth": date_of_birth,
            "class_id": class_id,
            "source_line": 0,
        }

    async def _revalidate_row(self, row: dict[str, object], academic_year_id: int) -> None:
        guardian = await self.people.get_guardian(int(row["guardian_id"]))
        if guardian is None:
            raise NotFoundError("guardian is not active")
        class_id = row.get("class_id")
        if class_id is not None:
            class_ = await self.academic.get_class(int(class_id), for_update=True)
            if class_ is None:
                raise NotFoundError("class is not active")
            if class_.academic_year_id != academic_year_id:
                raise ConflictError("class does not belong to requested academic year")

    @staticmethod
    def _job_status(job: ImportJob) -> JobStatus:
        return JobStatus(
            job_id=job.job_id,
            status=JobState(job.status),
            progress_percent=100 if job.status in {JobState.VALIDATED, JobState.COMPLETED} else 0,
            summary=job.summary,
            errors=job.errors or [],
        )
