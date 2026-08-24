from pydantic import BaseModel, Field, model_validator

from app.schemas.common import AtLeastOneFieldModel, PositiveId, SoftDeleteFields


class Class(SoftDeleteFields):
    class_id: PositiveId
    academic_year_id: PositiveId
    name: str = Field(max_length=50)
    grade_level: int = Field(ge=1)
    supervisor_id: PositiveId


class ClassCreateRequest(BaseModel):
    academic_year_id: PositiveId
    name: str = Field(max_length=50)
    grade_level: int = Field(ge=1)
    supervisor_id: PositiveId


class ClassUpdateRequest(AtLeastOneFieldModel):
    academic_year_id: PositiveId | None = None
    name: str | None = Field(default=None, max_length=50)
    grade_level: int | None = Field(default=None, ge=1)
    supervisor_id: PositiveId | None = None

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "ClassUpdateRequest":
        for field_name in ("academic_year_id", "name", "grade_level", "supervisor_id"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} may not be null")
        return self
