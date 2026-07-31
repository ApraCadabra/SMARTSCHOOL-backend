from pydantic import BaseModel, Field
from datetime import date

class Homework(BaseModel):
    homework_id: int = Field(gt=0)
    class_subject_id: int = Field(gt=0)
    session_id: int = Field(gt=0)
    details: str = Field(min_length=1, max_length=255)
    date: date

class HomeworkCreateRequest(BaseModel):
    class_subject_id: int = Field(gt=0)
    session_id: int = Field(gt=0)
    details: str = Field(min_length=1, max_length=255)
    date: date

class HomeworkUpdateRequest(BaseModel):
    class_subject_id: int | None = Field(default=None, gt=0)
    session_id: int | None = Field(default=None, gt=0)
    details: str | None = Field(default=None, min_length=1, max_length=255)
    date: date | None = Field(default=None)
