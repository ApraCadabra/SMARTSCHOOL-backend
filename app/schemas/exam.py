
from pydantic import BaseModel, Field
from datetime import date

class Exam(BaseModel):
    exam_id: int = Field(gt=0)
    grade_id: int = Field(gt=0)
    date: date

class ExamCreateRequest(BaseModel):
    grade_id: int = Field(gt=0)
    date: date

class ExamUpdateRequest(BaseModel):
    grade_id: int | None = Field(default=None, gt=0)
    date: date | None = Field(default=None)