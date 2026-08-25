from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.core.constants import Gender
from app.schemas.common import AtLeastOneFieldModel, PositiveId, SoftDeleteFields


class Student(SoftDeleteFields):
    student_id: PositiveId
    guardian_id: PositiveId
    name: str = Field(max_length=150)
    address: str | None = None
    gender: Gender
    date_of_birth: date
    is_verified: bool


class StudentCreateRequest(BaseModel):
    guardian_id: PositiveId
    name: str = Field(max_length=150)
    address: str | None = None
    gender: Gender
    date_of_birth: date
    initial_class_id: PositiveId | None = None

    @model_validator(mode="after")
    def reject_future_date_of_birth(self) -> "StudentCreateRequest":
        if self.date_of_birth > date.today():
            raise ValueError("date_of_birth may not be in the future")
        return self


class StudentUpdateRequest(AtLeastOneFieldModel):
    guardian_id: PositiveId | None = None
    name: str | None = Field(default=None, max_length=150)
    address: str | None = None
    gender: Gender | None = None
    date_of_birth: date | None = None

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "StudentUpdateRequest":
        for field_name in ("guardian_id", "name", "gender", "date_of_birth"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} may not be null")
        return self

    @model_validator(mode="after")
    def reject_future_date_of_birth(self) -> "StudentUpdateRequest":
        if self.date_of_birth is not None and self.date_of_birth > date.today():
            raise ValueError("date_of_birth may not be in the future")
        return self


class StudentVerifyRequest(BaseModel):
    note: str | None = Field(default=None, max_length=1000)
