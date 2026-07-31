from pydantic import BaseModel, Field

class TeacherAvailability(BaseModel):
    teacher_availability_id: int = Field(gt=0)
    teacher_id: int = Field(gt=0)
    session_id: int = Field(gt=0)

class TeacherAvailabilityCreateRequest(BaseModel):
    teacher_id: int = Field(gt=0)
    session_id: int = Field(gt=0)

class TeacherAvailabilityUpdateRequest(BaseModel):
    teacher_id: int | None = Field(default=None, gt=0)
    session_id: int | None = Field(default=None, gt=0)