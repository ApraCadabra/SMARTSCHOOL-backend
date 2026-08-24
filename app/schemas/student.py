from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field

from app.schemas.common import AtLeastOneFieldModel, PositiveId, SoftDeleteFields


class Gender(StrEnum):
    MALE = "MALE"
    FEMALE = "FEMALE"


class Student(SoftDeleteFields):
    student_id: PositiveId
    guardian_id: PositiveId
    name: str = Field(max_length=150)
    address: str | None = None
    gender: Gender
    date_of_birth: date
    is_verified: bool


class StudentCreateRequest(BaseModel):
    guardian_id: PositiveId
    name: str = Field(max_length=150)
    address: str | None = None
    gender: Gender
    date_of_birth: date
    initial_class_id: PositiveId | None = None


class StudentUpdateRequest(AtLeastOneFieldModel):
    guardian_id: PositiveId | None = None
    name: str | None = Field(default=None, max_length=150)
    address: str | None = None
    gender: Gender | None = None
    date_of_birth: date | None = None


class StudentVerifyRequest(BaseModel):
    note: str | None = Field(default=None, max_length=1000)
