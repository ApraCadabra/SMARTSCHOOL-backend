"""Request-local contract validation tests."""

from datetime import date, time, timedelta

import pytest
from pydantic import ValidationError

from app.schemas.absence import (
    AttendanceExceptionCreateRequest,
    AttendanceStatus,
    DailyAttendanceExceptionInput,
    DailyAttendanceSubmitRequest,
)
from app.schemas.academic_year import AcademicYearUpdateRequest
from app.schemas.classes import ClassUpdateRequest
from app.schemas.classSubject import ClassSubjectUpdateRequest
from app.schemas.homework import HomeworkUpdateRequest
from app.schemas.session import SessionUpdateRequest
from app.schemas.student import Gender, StudentCreateRequest, StudentUpdateRequest
from app.schemas.studentGrade import StudentGradeCreateRequest
from app.schemas.subject import SubjectUpdateRequest
from app.schemas.user import UserUpdateRequest


def test_student_create_uses_enrollment_convenience_field_not_class_id() -> None:
    request = StudentCreateRequest(
        guardian_id=1,
        name="Student",
        gender=Gender.FEMALE,
        date_of_birth=date(2015, 1, 1),
        initial_class_id=2,
    )

    assert request.initial_class_id == 2
    assert "class_id" not in StudentCreateRequest.model_fields


def test_student_create_rejects_future_date_of_birth() -> None:
    with pytest.raises(ValidationError, match="date_of_birth may not be in the future"):
        StudentCreateRequest(
            guardian_id=1,
            name="Student",
            gender=Gender.FEMALE,
            date_of_birth=date.today() + timedelta(days=1),
        )


def test_student_update_rejects_future_date_of_birth() -> None:
    with pytest.raises(ValidationError, match="date_of_birth may not be in the future"):
        StudentUpdateRequest(date_of_birth=date.today() + timedelta(days=1))


def test_empty_patch_is_rejected() -> None:
    with pytest.raises(ValidationError, match="at least one field"):
        ClassUpdateRequest()


def test_user_patch_rejects_null_non_nullable_field() -> None:
    with pytest.raises(ValidationError, match="name may not be null"):
        UserUpdateRequest(name=None)


@pytest.mark.parametrize(
    ("schema", "payload"),
    [
        (AcademicYearUpdateRequest, {"name": None}),
        (ClassUpdateRequest, {"supervisor_id": None}),
        (StudentUpdateRequest, {"guardian_id": None}),
    ],
)
def test_people_academic_patch_schemas_reject_null_non_nullable_fields(
    schema: type,
    payload: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        schema.model_validate(payload)


@pytest.mark.parametrize(
    ("schema", "payload"),
    [
        (SubjectUpdateRequest, {"name": None}),
        (ClassSubjectUpdateRequest, {"teacher_id": None}),
        (SessionUpdateRequest, {"start_time": None}),
    ],
)
def test_teaching_patch_schemas_reject_null_non_nullable_fields(
    schema: type,
    payload: dict[str, object],
) -> None:
    with pytest.raises(ValidationError):
        schema.model_validate(payload)


def test_homework_patch_rejects_null_non_nullable_fields() -> None:
    with pytest.raises(ValidationError, match="details may not be null"):
        HomeworkUpdateRequest(details=None)


def test_late_requires_arrival_time() -> None:
    with pytest.raises(ValidationError, match="arrival_time"):
        AttendanceExceptionCreateRequest(
            student_id=1,
            date=date(2026, 8, 24),
            status=AttendanceStatus.LATE,
        )


def test_excused_absence_requires_reason() -> None:
    with pytest.raises(ValidationError, match="reason"):
        AttendanceExceptionCreateRequest(
            student_id=1,
            date=date(2026, 8, 24),
            status=AttendanceStatus.EXCUSED_ABSENCE,
        )


def test_attendance_patch_rejects_null_status() -> None:
    with pytest.raises(ValidationError, match="status may not be null"):
        from app.schemas.absence import AttendanceExceptionUpdateRequest

        AttendanceExceptionUpdateRequest(status=None)


def test_daily_attendance_rejects_duplicate_students() -> None:
    with pytest.raises(ValidationError, match="unique student_id"):
        DailyAttendanceSubmitRequest(
            date=date(2026, 8, 24),
            exceptions=[
                DailyAttendanceExceptionInput(
                    student_id=1,
                    status=AttendanceStatus.LATE,
                    arrival_time=time(8, 5),
                ),
                DailyAttendanceExceptionInput(
                    student_id=1,
                    status=AttendanceStatus.ABSENT,
                ),
            ],
        )


def test_student_grade_semester_is_limited_to_two_values() -> None:
    with pytest.raises(ValidationError):
        StudentGradeCreateRequest(
            grade_id=1,
            student_id=1,
            value=10,
            academic_year_id=1,
            semester=3,
        )
