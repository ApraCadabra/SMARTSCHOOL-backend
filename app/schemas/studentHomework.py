from pydantic import BaseModel, Field


class StudentHomework(BaseModel):
    student_id: int = Field(gt=0)
    homework_id: int = Field(gt=0)
    is_completed: bool = Field(default=False)

class StudentHomeworkCreateRequest(BaseModel):
    student_id: int = Field(gt=0)
    homework_id: int = Field(gt=0)
    is_completed: bool = Field(default=False)

class StudentHomeworkUpdateRequest(BaseModel):
    student_id: int | None = Field(default=None, gt=0)
    homework_id: int | None = Field(default=None, gt=0)
    is_completed: bool | None = Field(default=None)