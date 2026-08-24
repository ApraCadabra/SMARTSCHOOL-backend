from pydantic import BaseModel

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


class TimetableGenerateRequest(BaseModel):
    academic_year_id: PositiveId | None = None
    commit: bool = False


class TimetableGenerationResult(BaseModel):
    valid: bool
    entries: list[Timetable]
    conflicts: list[str]
