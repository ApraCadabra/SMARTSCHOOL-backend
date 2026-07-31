from pydantic import BaseModel, Field

class Student(BaseModel):
    student_id: int = Field(gt=0)
    guardian_id: int = Field(gt=0)
    class_id: int = Field(gt=0)
    first_name: str = Field(max_length=150)
    last_name: str = Field(max_length=150)
    address: str = Field(max_length=255)

class StudentCreateRequest(BaseModel):
    guardian_id: int = Field(gt=0)
    class_id: int = Field(gt=0)
    first_name: str = Field(max_length=150)
    last_name: str = Field(max_length=150)
    address: str = Field(max_length=255)
    

class StudentUpdateRequest(BaseModel):
    guardian_id: int | None = Field(default=None, gt=0)
    class_id: int | None = Field(default=None, gt=0)
    first_name: str | None = Field(default=None, max_length=150)
    last_name: str | None = Field(default=None, max_length=150)
    address: str | None = Field(default=None, max_length=255)
    
