from typing_extensions import Literal

from pydantic import BaseModel, Field


class StudentGrade(BaseModel):
    grade_id: int = Field(gt=0)
    student_id: int = Field(gt=0)
    value: float = Field(ge=0.0, le=100.0)

class StudentGradeCreateRequest(BaseModel):
    student_id: int = Field(gt=0)
    grade_id: int = Field(gt=0)
    value: float = Field(ge=0.0, le=100.0)

class StudentGradeUpdateRequest(BaseModel):
    student_id: int | None = Field(default=None, gt=0)
    grade_id: int | None = Field(default=None, gt=0)
    value: float | None = Field(default=None, ge=0.0, le=100.0)

class BulkStudentGradeCreateRequest(BaseModel):
    rows: list[StudentGradeCreateRequest]
    mode: str = Literal["insert", "update", "upsert"]  # insert: only insert new records, update: only update existing records, upsert: insert new records and update existing records