"""Attendance exception and complete daily attendance endpoints."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.dependencies.auth import require_permission
from app.dependencies.services import get_attendance_service
from app.schemas.absence import (
    AttendanceException,
    AttendanceExceptionCreateRequest,
    AttendanceExceptionUpdateRequest,
    ClassAttendance,
    DailyAttendanceSubmitRequest,
    StudentAttendanceStatus,
)
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.schemas.page import PagedAttendanceExceptions
from app.services.attendance import AttendanceService
from app.services.auth import Principal

router = APIRouter(responses=COMMON_ERROR_RESPONSES)
AttendanceServiceDependency = Annotated[AttendanceService, Depends(get_attendance_service)]
AttendanceReadPrincipal = Annotated[Principal, Depends(require_permission("attendance.read"))]
AttendanceMarkPrincipal = Annotated[Principal, Depends(require_permission("attendance.mark"))]
AttendanceOverridePrincipal = Annotated[
    Principal, Depends(require_permission("attendance.override"))
]


@router.get(
    "/classes/{class_id}/attendance",
    response_model=ClassAttendance,
    tags=["Attendance"],
)
async def get_class_attendance(
    principal: AttendanceReadPrincipal,
    service: AttendanceServiceDependency,
    class_id: Annotated[int, Path(gt=0)],
    attendance_date: Annotated[date, Query(alias="date")],
) -> ClassAttendance:
    return await service.get_class_attendance(principal, class_id, attendance_date)


@router.put(
    "/classes/{class_id}/attendance",
    response_model=ClassAttendance,
    tags=["Attendance"],
)
async def submit_class_attendance(
    data: DailyAttendanceSubmitRequest,
    principal: AttendanceMarkPrincipal,
    service: AttendanceServiceDependency,
    class_id: Annotated[int, Path(gt=0)],
) -> ClassAttendance:
    return await service.submit_class_attendance(class_id, data, principal)


@router.get(
    "/students/{student_id}/attendance",
    response_model=list[StudentAttendanceStatus],
    tags=["Attendance"],
)
async def list_student_attendance(
    principal: AttendanceReadPrincipal,
    service: AttendanceServiceDependency,
    student_id: Annotated[int, Path(gt=0)],
    date_from: date | None = None,
    date_to: date | None = None,
) -> list[StudentAttendanceStatus]:
    return await service.list_student_attendance(
        principal,
        student_id,
        date_from=date_from,
        date_to=date_to,
    )


@router.get(
    "/attendance-exceptions",
    response_model=PagedAttendanceExceptions,
    tags=["Attendance"],
)
async def list_attendance_exceptions(
    principal: AttendanceReadPrincipal,
    service: AttendanceServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    student_id: Annotated[int | None, Query(gt=0)] = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> PagedAttendanceExceptions:
    return await service.list_exceptions(
        principal,
        page=page,
        page_size=page_size,
        student_id=student_id,
        date_from=date_from,
        date_to=date_to,
    )


@router.post(
    "/attendance-exceptions",
    response_model=AttendanceException,
    status_code=status.HTTP_201_CREATED,
    tags=["Attendance"],
)
async def create_attendance_exception(
    data: AttendanceExceptionCreateRequest,
    principal: AttendanceOverridePrincipal,
    service: AttendanceServiceDependency,
) -> AttendanceException:
    return await service.create_exception_override(data, principal)


@router.get(
    "/attendance-exceptions/{attendance_exception_id}",
    response_model=AttendanceException,
    tags=["Attendance"],
)
async def get_attendance_exception(
    principal: AttendanceReadPrincipal,
    service: AttendanceServiceDependency,
    attendance_exception_id: Annotated[int, Path(gt=0)],
) -> AttendanceException:
    return await service.get_exception(principal, attendance_exception_id)


@router.patch(
    "/attendance-exceptions/{attendance_exception_id}",
    response_model=AttendanceException,
    tags=["Attendance"],
)
async def update_attendance_exception(
    data: AttendanceExceptionUpdateRequest,
    principal: AttendanceOverridePrincipal,
    service: AttendanceServiceDependency,
    attendance_exception_id: Annotated[int, Path(gt=0)],
) -> AttendanceException:
    return await service.update_exception_override(attendance_exception_id, data, principal)


@router.delete(
    "/attendance-exceptions/{attendance_exception_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Attendance"],
)
async def delete_attendance_exception(
    principal: AttendanceOverridePrincipal,
    service: AttendanceServiceDependency,
    attendance_exception_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.delete_exception_override(attendance_exception_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
