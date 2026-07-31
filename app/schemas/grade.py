from pydantic import BaseModel, Field


class Grade(BaseModel):
    grade_id: int = Field(gt=0)
    class_subject_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=100)
    value: int = Field(ge=0, le=600)

class GradeCreateRequest(BaseModel):
    class_subject_id: int = Field(gt=0)
    name: str = Field(min_length=1, max_length=100)
    value: int = Field(ge=0, le=600)

class GradeUpdateRequest(BaseModel):
    class_subject_id: int | None = Field(default=None, gt=0)
    name: str | None = Field(default=None, min_length=1, max_length=100)
    value: int | None = Field(default=None, ge=0, le=600)