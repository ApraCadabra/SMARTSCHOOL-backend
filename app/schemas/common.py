"""Shared Pydantic schema primitives."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

PositiveId = Annotated[int, Field(gt=0)]
Semester = Literal[1, 2]


class ORMModel(BaseModel):
    """Base for schemas that may be built from SQLAlchemy objects."""

    model_config = ConfigDict(from_attributes=True)


class AtLeastOneFieldModel(BaseModel):
    """Implement OpenAPI `minProperties: 1` for PATCH bodies."""

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> "AtLeastOneFieldModel":
        if not self.model_fields_set:
            raise ValueError("at least one field must be provided")
        return self


class SoftDeleteFields(ORMModel):
    """Public soft-delete metadata shared by long-lived resources."""

    deleted_at: datetime | None = None
    deleted_by: PositiveId | None = None
