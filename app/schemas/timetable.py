from typing import Literal

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import AtLeastOneFieldModel, ORMModel, PositiveId


class Timetable(ORMModel):
    timetable_id: PositiveId
    session_id: PositiveId
    class_subject_id: PositiveId


class TimetableCreateRequest(BaseModel):
    session_id: PositiveId
    class_subject_id: PositiveId


class TimetableUpdateRequest(AtLeastOneFieldModel):
    session_id: PositiveId | None = None
    class_subject_id: PositiveId | None = None

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "TimetableUpdateRequest":
        for field_name in ("session_id", "class_subject_id"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} may not be null")
        return self


class TimetableGenerateRequest(BaseModel):
    commit: bool = False


class TimetableGenerationResult(BaseModel):
    valid: bool
    entries: list[Timetable]
    conflicts: list[str]


class TimetableDraftEntry(BaseModel):
    timetable_id: PositiveId
    session_id: PositiveId


class TimetableCommitRequest(BaseModel):
    entries: list[TimetableDraftEntry] = Field(min_length=1)

    @model_validator(mode="after")
    def require_unique_entries(self) -> "TimetableCommitRequest":
        entry_ids = [entry.timetable_id for entry in self.entries]
        if len(entry_ids) != len(set(entry_ids)):
            raise ValueError("Each timetable entry may be submitted only once")
        return self


class TimetableConflict(BaseModel):
    session_id: PositiveId
    conflict_type: Literal[
        "CLASS_SESSION_CONFLICT",
        "TEACHER_SESSION_CONFLICT",
        "TEACHER_UNAVAILABLE",
        "DUPLICATE_CLASS_SUBJECT_SESSION",
    ]
    class_subject_ids: list[PositiveId]
    teacher_ids: list[PositiveId]


class TimetableCommitResult(BaseModel):
    valid: bool
    entries: list[Timetable]
    conflicts: list[TimetableConflict]


class TimetableValidationResult(BaseModel):
    """Validation result for the persisted timetable, without changing it."""

    valid: bool
    conflicts: list[TimetableConflict]
