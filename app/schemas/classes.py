from pydantic import BaseModel, Field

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
