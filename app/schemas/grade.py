from pydantic import BaseModel, Field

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
