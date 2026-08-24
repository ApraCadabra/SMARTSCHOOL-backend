from datetime import date as Date

from pydantic import BaseModel, Field, model_validator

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

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "HomeworkUpdateRequest":
        for field_name in ("class_subject_id", "details", "semester", "date"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} may not be null")
        return self
