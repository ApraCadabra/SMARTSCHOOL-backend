from pydantic import BaseModel, Field, model_validator

from app.schemas.common import AtLeastOneFieldModel, PositiveId, SoftDeleteFields


class Subject(SoftDeleteFields):
    subject_id: PositiveId
    grade_level: int = Field(ge=1)
    name: str = Field(max_length=100)
    total_grade: float = Field(gt=0)
    number_of_sessions: int = Field(ge=1)


class SubjectCreateRequest(BaseModel):
    grade_level: int = Field(ge=1)
    name: str = Field(max_length=100)
    total_grade: float = Field(gt=0)
    number_of_sessions: int = Field(ge=1)


class SubjectUpdateRequest(AtLeastOneFieldModel):
    grade_level: int | None = Field(default=None, ge=1)
    name: str | None = Field(default=None, max_length=100)
    total_grade: float | None = Field(default=None, gt=0)
    number_of_sessions: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "SubjectUpdateRequest":
        for field_name in ("grade_level", "name", "total_grade", "number_of_sessions"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} may not be null")
        return self
