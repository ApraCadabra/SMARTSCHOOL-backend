from pydantic import BaseModel, model_validator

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
    academic_year_id: PositiveId | None = None
    commit: bool = False


class TimetableGenerationResult(BaseModel):
    valid: bool
    entries: list[Timetable]
    conflicts: list[str]
