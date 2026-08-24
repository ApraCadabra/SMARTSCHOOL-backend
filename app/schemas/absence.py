from datetime import date as Date
from datetime import time as Time
from enum import StrEnum

from pydantic import BaseModel, model_validator

from app.schemas.common import AtLeastOneFieldModel, ORMModel, PositiveId


class AttendanceStatus(StrEnum):
    ABSENT = "ABSENT"
    EXCUSED_ABSENCE = "EXCUSED_ABSENCE"
    LATE = "LATE"


class CompleteAttendanceStatus(StrEnum):
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    EXCUSED_ABSENCE = "EXCUSED_ABSENCE"
    LATE = "LATE"


class AttendanceFields(BaseModel):
    status: AttendanceStatus
    reason: str | None = None
    arrival_time: Time | None = None

    @model_validator(mode="after")
    def validate_status_fields(self) -> "AttendanceFields":
        if self.status is AttendanceStatus.LATE and self.arrival_time is None:
            raise ValueError("arrival_time is required when status is LATE")
        if self.status is AttendanceStatus.EXCUSED_ABSENCE and not (
            self.reason and self.reason.strip()
        ):
            raise ValueError("reason is required when status is EXCUSED_ABSENCE")
        return self


class AttendanceException(AttendanceFields, ORMModel):
    attendance_exception_id: PositiveId
    student_id: PositiveId
    date: Date
    updated_by_id: PositiveId


class AttendanceExceptionCreateRequest(AttendanceFields):
    student_id: PositiveId
    date: Date


class AttendanceExceptionUpdateRequest(AtLeastOneFieldModel):
    status: AttendanceStatus | None = None
    reason: str | None = None
    arrival_time: Time | None = None

    @model_validator(mode="after")
    def validate_supplied_status(self) -> "AttendanceExceptionUpdateRequest":
        if self.status is AttendanceStatus.LATE and self.arrival_time is None:
            raise ValueError("arrival_time is required when setting status to LATE")
        if self.status is AttendanceStatus.EXCUSED_ABSENCE and not (
            self.reason and self.reason.strip()
        ):
            raise ValueError("reason is required when setting status to EXCUSED_ABSENCE")
        return self


class DailyAttendanceExceptionInput(AttendanceFields):
    student_id: PositiveId


class DailyAttendanceSubmitRequest(BaseModel):
    date: Date
    exceptions: list[DailyAttendanceExceptionInput]

    @model_validator(mode="after")
    def reject_duplicate_students(self) -> "DailyAttendanceSubmitRequest":
        student_ids = [row.student_id for row in self.exceptions]
        if len(student_ids) != len(set(student_ids)):
            raise ValueError("exceptions must contain unique student_id values")
        return self


class StudentAttendanceStatus(ORMModel):
    student_id: PositiveId
    date: Date
    status: CompleteAttendanceStatus
    reason: str | None = None
    arrival_time: Time | None = None
    attendance_exception_id: PositiveId | None = None


class ClassAttendance(ORMModel):
    class_id: PositiveId
    date: Date
    students: list[StudentAttendanceStatus]
