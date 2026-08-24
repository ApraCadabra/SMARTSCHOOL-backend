"""Academic-year request and response schemas."""

from datetime import date

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import AtLeastOneFieldModel, ORMModel, PositiveId


class AcademicYear(ORMModel):
    academic_year_id: PositiveId
    name: str = Field(max_length=20)
    start_date: date
    end_date: date


class AcademicYearCreateRequest(BaseModel):
    name: str = Field(max_length=20)
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def validate_date_order(self) -> "AcademicYearCreateRequest":
        if self.start_date >= self.end_date:
            raise ValueError("start_date must be before end_date")
        return self


class AcademicYearUpdateRequest(AtLeastOneFieldModel):
    name: str | None = Field(default=None, max_length=20)
    start_date: date | None = None
    end_date: date | None = None

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "AcademicYearUpdateRequest":
        for field_name in ("name", "start_date", "end_date"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} may not be null")
        return self

    @model_validator(mode="after")
    def validate_date_order_when_complete(self) -> "AcademicYearUpdateRequest":
        if (
            self.start_date is not None
            and self.end_date is not None
            and self.start_date >= self.end_date
        ):
            raise ValueError("start_date must be before end_date")
        return self
