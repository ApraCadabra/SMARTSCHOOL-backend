"""Current timetable CRUD and automatic-generation HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.dependencies.auth import require_permission
from app.dependencies.services import get_timetable_service
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.schemas.page import PagedTimetables
from app.schemas.timetable import (
    Timetable,
    TimetableCommitRequest,
    TimetableCommitResult,
    TimetableCreateRequest,
    TimetableGenerateRequest,
    TimetableGenerationResult,
    TimetableUpdateRequest,
    TimetableValidationResult,
)
from app.services.auth import Principal
from app.services.timetable import TimetableService

router = APIRouter(responses=COMMON_ERROR_RESPONSES)
TimetableServiceDependency = Annotated[TimetableService, Depends(get_timetable_service)]
TimetableReadPrincipal = Annotated[Principal, Depends(require_permission("timetable.read"))]
TimetableManagePrincipal = Annotated[Principal, Depends(require_permission("timetable.manage"))]


@router.get("/timetable", response_model=PagedTimetables, tags=["Timetable"])
async def list_timetable(
    principal: TimetableReadPrincipal,
    service: TimetableServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    class_id: Annotated[int | None, Query(gt=0)] = None,
    teacher_id: Annotated[int | None, Query(gt=0)] = None,
) -> PagedTimetables:
    return await service.list_timetable(
        principal,
        page=page,
        page_size=page_size,
        class_id=class_id,
        teacher_id=teacher_id,
    )


@router.post(
    "/timetable",
    response_model=Timetable,
    status_code=status.HTTP_201_CREATED,
    tags=["Timetable"],
)
async def create_timetable(
    data: TimetableCreateRequest,
    principal: TimetableManagePrincipal,
    service: TimetableServiceDependency,
) -> Timetable:
    return await service.create_timetable(data, principal)


@router.put("/timetable/commit", response_model=TimetableCommitResult, tags=["Timetable"])
async def commit_timetable_draft(
    data: TimetableCommitRequest,
    principal: TimetableManagePrincipal,
    service: TimetableServiceDependency,
) -> TimetableCommitResult:
    return await service.commit_timetable_draft(data, principal)


@router.get(
    "/timetable/validation",
    response_model=TimetableValidationResult,
    tags=["Timetable"],
)
async def validate_current_timetable(
    principal: TimetableManagePrincipal,
    service: TimetableServiceDependency,
) -> TimetableValidationResult:
    return await service.validate_current_timetable(principal)


@router.post("/timetable/generate", response_model=TimetableGenerationResult, tags=["Timetable"])
async def generate_timetable(
    data: TimetableGenerateRequest,
    principal: TimetableManagePrincipal,
    service: TimetableServiceDependency,
) -> TimetableGenerationResult:
    return await service.generate_timetable(data, principal)


@router.get("/timetable/{timetable_id}", response_model=Timetable, tags=["Timetable"])
async def get_timetable(
    principal: TimetableReadPrincipal,
    service: TimetableServiceDependency,
    timetable_id: Annotated[int, Path(gt=0)],
) -> Timetable:
    return await service.get_timetable(principal, timetable_id)


@router.patch("/timetable/{timetable_id}", response_model=Timetable, tags=["Timetable"])
async def update_timetable(
    data: TimetableUpdateRequest,
    principal: TimetableManagePrincipal,
    service: TimetableServiceDependency,
    timetable_id: Annotated[int, Path(gt=0)],
) -> Timetable:
    return await service.update_timetable(timetable_id, data, principal)


@router.delete(
    "/timetable/{timetable_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Timetable"]
)
async def delete_timetable(
    principal: TimetableManagePrincipal,
    service: TimetableServiceDependency,
    timetable_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.delete_timetable(timetable_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
