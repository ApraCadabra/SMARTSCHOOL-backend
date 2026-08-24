from datetime import date as Date

from pydantic import BaseModel, model_validator

from app.schemas.common import AtLeastOneFieldModel, PositiveId, Semester, SoftDeleteFields


class Exam(SoftDeleteFields):
    exam_id: PositiveId
    grade_id: PositiveId
    date: Date
    semester: Semester
    academic_year_id: PositiveId


class ExamCreateRequest(BaseModel):
    grade_id: PositiveId
    date: Date
    semester: Semester
    academic_year_id: PositiveId


class ExamUpdateRequest(AtLeastOneFieldModel):
    grade_id: PositiveId | None = None
    date: Date | None = None
    semester: Semester | None = None
    academic_year_id: PositiveId | None = None

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "ExamUpdateRequest":
        for field_name in ("grade_id", "date", "semester", "academic_year_id"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} may not be null")
        return self
