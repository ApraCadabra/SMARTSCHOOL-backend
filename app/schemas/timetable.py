from pydantic import BaseModel, Field

class Timetable(BaseModel):
    timetable_id: int = Field(gt=0)
    class_subject_id: int = Field(gt=0)
    session_id: int = Field(gt=0)

class TimetableCreateRequest(BaseModel):
    class_subject_id: int = Field(gt=0)
    session_id: int = Field(gt=0) 

class TimetableUpdateRequest(BaseModel):
    class_subject_id: int | None = Field(default=None, gt=0)
    session_id: int | None = Field(default=None, gt=0)