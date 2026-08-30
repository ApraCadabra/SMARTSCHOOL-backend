"""Homework assignment and student-completion HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.dependencies.auth import require_permission
from app.dependencies.services import get_homework_service
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.schemas.homework import Homework, HomeworkCreateRequest, HomeworkUpdateRequest
from app.schemas.page import PagedHomeworks, PagedStudentHomeworks
from app.schemas.studentHomework import StudentHomework, StudentHomeworkUpdateRequest
from app.services.auth import Principal
from app.services.homework import HomeworkService

router = APIRouter(responses=COMMON_ERROR_RESPONSES)
HomeworkServiceDependency = Annotated[HomeworkService, Depends(get_homework_service)]
HomeworkReadPrincipal = Annotated[Principal, Depends(require_permission("homework.read"))]
HomeworkManagePrincipal = Annotated[Principal, Depends(require_permission("homework.manage"))]


@router.get("/homework", response_model=PagedHomeworks, tags=["Homework"])
async def list_homework(
    principal: HomeworkReadPrincipal,
    service: HomeworkServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    class_id: Annotated[int | None, Query(gt=0)] = None,
    subject_id: Annotated[int | None, Query(gt=0)] = None,
    semester: Annotated[int | None, Query(ge=1, le=2)] = None,
    include_deleted: bool = False,
) -> PagedHomeworks:
    return await service.list_homework(
        principal,
        page=page,
        page_size=page_size,
        class_id=class_id,
        subject_id=subject_id,
        semester=semester,
        include_deleted=include_deleted,
    )


@router.post(
    "/homework",
    response_model=Homework,
    status_code=status.HTTP_201_CREATED,
    tags=["Homework"],
)
async def create_homework(
    data: HomeworkCreateRequest,
    principal: HomeworkManagePrincipal,
    service: HomeworkServiceDependency,
) -> Homework:
    return await service.create_homework(data, principal)


@router.get("/homework/{homework_id}", response_model=Homework, tags=["Homework"])
async def get_homework(
    principal: HomeworkReadPrincipal,
    service: HomeworkServiceDependency,
    homework_id: Annotated[int, Path(gt=0)],
    include_deleted: bool = False,
) -> Homework:
    return await service.get_homework(principal, homework_id, include_deleted=include_deleted)


@router.patch("/homework/{homework_id}", response_model=Homework, tags=["Homework"])
async def update_homework(
    data: HomeworkUpdateRequest,
    principal: HomeworkManagePrincipal,
    service: HomeworkServiceDependency,
    homework_id: Annotated[int, Path(gt=0)],
) -> Homework:
    return await service.update_homework(homework_id, data, principal)


@router.delete("/homework/{homework_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Homework"])
async def delete_homework(
    principal: HomeworkManagePrincipal,
    service: HomeworkServiceDependency,
    homework_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.soft_delete_homework(homework_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/homework/{homework_id}/restore", response_model=Homework, tags=["Homework"])
async def restore_homework(
    principal: HomeworkManagePrincipal,
    service: HomeworkServiceDependency,
    homework_id: Annotated[int, Path(gt=0)],
) -> Homework:
    return await service.restore_homework(homework_id, principal)


@router.get(
    "/homework/{homework_id}/students",
    response_model=PagedStudentHomeworks,
    tags=["StudentHomework"],
)
async def list_homework_students(
    principal: HomeworkReadPrincipal,
    service: HomeworkServiceDependency,
    homework_id: Annotated[int, Path(gt=0)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> PagedStudentHomeworks:
    return await service.list_homework_students(
        principal,
        homework_id,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/student-homework/{homework_id}/{student_id}",
    response_model=StudentHomework,
    tags=["StudentHomework"],
)
async def get_student_homework(
    principal: HomeworkReadPrincipal,
    service: HomeworkServiceDependency,
    homework_id: Annotated[int, Path(gt=0)],
    student_id: Annotated[int, Path(gt=0)],
) -> StudentHomework:
    return await service.get_student_homework(principal, homework_id, student_id)


@router.patch(
    "/student-homework/{homework_id}/{student_id}",
    response_model=StudentHomework,
    tags=["StudentHomework"],
)
async def update_student_homework(
    data: StudentHomeworkUpdateRequest,
    principal: HomeworkManagePrincipal,
    service: HomeworkServiceDependency,
    homework_id: Annotated[int, Path(gt=0)],
    student_id: Annotated[int, Path(gt=0)],
) -> StudentHomework:
    return await service.update_student_homework(homework_id, student_id, data, principal)
