from pydantic import BaseModel, Field, model_validator

from app.schemas.common import AtLeastOneFieldModel, PositiveId, SoftDeleteFields


class Grade(SoftDeleteFields):
    grade_id: PositiveId
    subject_id: PositiveId
    name: str = Field(max_length=100)
    value: float = Field(gt=0)


class GradeCreateRequest(BaseModel):
    subject_id: PositiveId
    name: str = Field(max_length=100)
    value: float = Field(gt=0)


class GradeUpdateRequest(AtLeastOneFieldModel):
    subject_id: PositiveId | None = None
    name: str | None = Field(default=None, max_length=100)
    value: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "GradeUpdateRequest":
        for field_name in ("subject_id", "name", "value"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} may not be null")
        return self
