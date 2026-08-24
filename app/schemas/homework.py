from datetime import date as Date

from pydantic import BaseModel, Field

from app.schemas.common import AtLeastOneFieldModel, PositiveId, Semester, SoftDeleteFields


class Homework(SoftDeleteFields):
    homework_id: PositiveId
    class_subject_id: PositiveId
    details: str
    semester: Semester
    date: Date


class HomeworkCreateRequest(BaseModel):
    class_subject_id: PositiveId
    details: str = Field(min_length=1)
    semester: Semester
    date: Date


class HomeworkUpdateRequest(AtLeastOneFieldModel):
    class_subject_id: PositiveId | None = None
    details: str | None = Field(default=None, min_length=1)
    semester: Semester | None = None
    date: Date | None = None
