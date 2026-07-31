from pydantic import BaseModel, Field

class Teacher(BaseModel):
    teacher_id: int = Field(gt=0)
    user_id: int = Field(gt=0)

class TeacherCreateRequest(BaseModel):
    user_id: int = Field(gt=0)

class TeacherUpdateRequest(BaseModel):
    user_id: int | None = Field(default=None, gt=0)
    
