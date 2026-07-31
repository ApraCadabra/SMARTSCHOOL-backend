from pydantic import BaseModel, Field


class Class(BaseModel):
    class_id: int = Field(gt=0)
    year: int = Field(min_number=1, max_number=6)
    name: str = Field(max_length=150)
    supervisor_id: int = Field(gt=0, description="ID of the teacher who is the supervisor of the class")

class ClassCreateRequest(BaseModel):
    year: int = Field(min_number=1, max_number=6)
    name: str = Field(max_length=150)
    supervisor_id: int = Field(gt=0, description="ID of the teacher who is the supervisor of the class")

class ClassUpdateRequest(BaseModel):
    year: int | None = Field(default=None, min_number=1, max_number=6)
    name: str | None = Field(default=None, max_length=150)
    supervisor_id: int | None = Field(default=None, gt=0, description="ID of the teacher who is the supervisor of the class")