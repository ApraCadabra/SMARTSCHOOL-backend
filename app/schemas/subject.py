from pydantic import BaseModel, Field

class Subject(BaseModel):
    subject_id: int = Field(gt=0)
    name: str = Field(max_length=150)
    year: int = Field(min_number=1, max_number=6)
    total_grade: int | None = Field(default=None, gt=0, description="Total grade for the subject")
    number_of_sessions: int | None = Field(default=None, min_number=1, max_number=8, description="Number of sessions for the subject")

class SubjectCreateRequest(BaseModel):
    name: str = Field(max_length=150)
    year: int = Field(min_number=1, max_number=6)
    total_grade: int | None = Field(default=None, gt=0, description="Total grade for the subject")
    number_of_sessions: int | None = Field(default=None, min_number=1, max_number=8, description="Number of sessions for the subject")

class SubjectUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=150)
    year: int | None = Field(default=None, min_number=1, max_number=6)
    total_grade: int | None = Field(default=None, gt=0, description="Total grade for the subject")
    number_of_sessions: int | None = Field(default=None, min_number=1, max_number=8, description="Number of sessions for the subject")