
from pydantic import BaseModel, Field
from datetime import date

class Absence(BaseModel):
    absence_id: int = Field(gt=0)
    student_id: int = Field(gt=0)
    date: date
    excuse: str = Field(max_length=255)

class AbsenceCreateRequest(BaseModel):
    student_id: int = Field(gt=0)
    date: date
    excuse: str = Field(max_length=255)

class AbsenceUpdateRequest(BaseModel):
    student_id: int | None = Field(default=None, gt=0)
    date: date | None = Field(default=None)
    excuse: str | None = Field(default=None, max_length=255)

class AbsenceCreateBulkRequest(BaseModel):
    student_id: int = Field(gt=0)
    excuse: str = Field(max_length=255)

class BulkAbsenceRequest(BaseModel):
    date: date
    rows: list[AbsenceCreateBulkRequest]
    override_existing: bool = Field(default=False)