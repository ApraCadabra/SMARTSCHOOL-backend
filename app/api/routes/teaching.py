"""Subject, teaching-assignment, scheduling-slot, and availability endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.dependencies.auth import require_permission
from app.dependencies.services import get_teaching_service
from app.schemas.classSubject import (
    ClassSubject,
    ClassSubjectCreateRequest,
    ClassSubjectUpdateRequest,
)
from app.schemas.day import Day, DayCreateRequest, DayUpdateRequest
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.schemas.page import PagedClassSubjects, PagedSessions, PagedSubjects
from app.schemas.session import Session, SessionCreateRequest, SessionUpdateRequest
from app.schemas.subject import Subject, SubjectCreateRequest, SubjectUpdateRequest
from app.schemas.teacherAvailability import (
    TeacherAvailability,
    TeacherAvailabilityReplaceRequest,
)
from app.services.auth import Principal
from app.services.teaching import TeachingService

router = APIRouter(responses=COMMON_ERROR_RESPONSES)
TeachingServiceDependency = Annotated[TeachingService, Depends(get_teaching_service)]
SubjectsReadPrincipal = Annotated[Principal, Depends(require_permission("subjects.read"))]
SubjectsManagePrincipal = Annotated[Principal, Depends(require_permission("subjects.manage"))]
ClassesReadPrincipal = Annotated[Principal, Depends(require_permission("classes.read"))]
ClassesManagePrincipal = Annotated[Principal, Depends(require_permission("classes.manage"))]
TimetableReadPrincipal = Annotated[Principal, Depends(require_permission("timetable.read"))]
TimetableManagePrincipal = Annotated[Principal, Depends(require_permission("timetable.manage"))]


@router.get("/subjects", response_model=PagedSubjects, tags=["Subjects"])
async def list_subjects(
    principal: SubjectsReadPrincipal,
    service: TeachingServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    grade_level: Annotated[int | None, Query(ge=1)] = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    include_deleted: bool = False,
) -> PagedSubjects:
    return await service.list_subjects(
        principal,
        page=page,
        page_size=page_size,
        grade_level=grade_level,
        search=search,
        include_deleted=include_deleted,
    )


@router.post(
    "/subjects", response_model=Subject, status_code=status.HTTP_201_CREATED, tags=["Subjects"]
)
async def create_subject(
    data: SubjectCreateRequest,
    principal: SubjectsManagePrincipal,
    service: TeachingServiceDependency,
) -> Subject:
    return await service.create_subject(data, principal)


@router.get("/subjects/{subject_id}", response_model=Subject, tags=["Subjects"])
async def get_subject(
    principal: SubjectsReadPrincipal,
    service: TeachingServiceDependency,
    subject_id: Annotated[int, Path(gt=0)],
    include_deleted: bool = False,
) -> Subject:
    return await service.get_subject(principal, subject_id, include_deleted=include_deleted)


@router.patch("/subjects/{subject_id}", response_model=Subject, tags=["Subjects"])
async def update_subject(
    data: SubjectUpdateRequest,
    principal: SubjectsManagePrincipal,
    service: TeachingServiceDependency,
    subject_id: Annotated[int, Path(gt=0)],
) -> Subject:
    return await service.update_subject(subject_id, data, principal)


@router.delete("/subjects/{subject_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Subjects"])
async def delete_subject(
    principal: SubjectsManagePrincipal,
    service: TeachingServiceDependency,
    subject_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.soft_delete_subject(subject_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/subjects/{subject_id}/restore", response_model=Subject, tags=["Subjects"])
async def restore_subject(
    principal: SubjectsManagePrincipal,
    service: TeachingServiceDependency,
    subject_id: Annotated[int, Path(gt=0)],
) -> Subject:
    return await service.restore_subject(subject_id, principal)


@router.get("/class-subjects", response_model=PagedClassSubjects, tags=["ClassSubjects"])
async def list_class_subjects(
    principal: ClassesReadPrincipal,
    service: TeachingServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    class_id: Annotated[int | None, Query(gt=0)] = None,
    subject_id: Annotated[int | None, Query(gt=0)] = None,
    teacher_id: Annotated[int | None, Query(gt=0)] = None,
) -> PagedClassSubjects:
    return await service.list_class_subjects(
        principal,
        page=page,
        page_size=page_size,
        class_id=class_id,
        subject_id=subject_id,
        teacher_id=teacher_id,
    )


@router.post(
    "/class-subjects",
    response_model=ClassSubject,
    status_code=status.HTTP_201_CREATED,
    tags=["ClassSubjects"],
)
async def create_class_subject(
    data: ClassSubjectCreateRequest,
    principal: ClassesManagePrincipal,
    service: TeachingServiceDependency,
) -> ClassSubject:
    return await service.create_class_subject(data, principal)


@router.get(
    "/class-subjects/{class_subject_id}", response_model=ClassSubject, tags=["ClassSubjects"]
)
async def get_class_subject(
    principal: ClassesReadPrincipal,
    service: TeachingServiceDependency,
    class_subject_id: Annotated[int, Path(gt=0)],
) -> ClassSubject:
    return await service.get_class_subject(principal, class_subject_id)


@router.patch(
    "/class-subjects/{class_subject_id}", response_model=ClassSubject, tags=["ClassSubjects"]
)
async def update_class_subject(
    data: ClassSubjectUpdateRequest,
    principal: ClassesManagePrincipal,
    service: TeachingServiceDependency,
    class_subject_id: Annotated[int, Path(gt=0)],
) -> ClassSubject:
    return await service.update_class_subject(class_subject_id, data, principal)


@router.delete(
    "/class-subjects/{class_subject_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["ClassSubjects"],
)
async def delete_class_subject(
    principal: ClassesManagePrincipal,
    service: TeachingServiceDependency,
    class_subject_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.delete_class_subject(class_subject_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/days", response_model=list[Day], tags=["Days"])
async def list_days(
    _: TimetableReadPrincipal,
    service: TeachingServiceDependency,
) -> list[Day]:
    return await service.list_days()


@router.post("/days", response_model=Day, status_code=status.HTTP_201_CREATED, tags=["Days"])
async def create_day(
    data: DayCreateRequest,
    principal: TimetableManagePrincipal,
    service: TeachingServiceDependency,
) -> Day:
    return await service.create_day(data, principal)


@router.get("/days/{day_id}", response_model=Day, tags=["Days"])
async def get_day(
    _: TimetableReadPrincipal,
    service: TeachingServiceDependency,
    day_id: Annotated[int, Path(gt=0)],
) -> Day:
    return await service.get_day(day_id)


@router.patch("/days/{day_id}", response_model=Day, tags=["Days"])
async def update_day(
    data: DayUpdateRequest,
    principal: TimetableManagePrincipal,
    service: TeachingServiceDependency,
    day_id: Annotated[int, Path(gt=0)],
) -> Day:
    return await service.update_day(day_id, data, principal)


@router.delete("/days/{day_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Days"])
async def delete_day(
    principal: TimetableManagePrincipal,
    service: TeachingServiceDependency,
    day_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.delete_day(day_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/sessions", response_model=PagedSessions, tags=["Sessions"])
async def list_sessions(
    _: TimetableReadPrincipal,
    service: TeachingServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> PagedSessions:
    return await service.list_sessions(page=page, page_size=page_size)


@router.post(
    "/sessions", response_model=Session, status_code=status.HTTP_201_CREATED, tags=["Sessions"]
)
async def create_session(
    data: SessionCreateRequest,
    principal: TimetableManagePrincipal,
    service: TeachingServiceDependency,
) -> Session:
    return await service.create_session(data, principal)


@router.get("/sessions/{session_id}", response_model=Session, tags=["Sessions"])
async def get_session(
    _: TimetableReadPrincipal,
    service: TeachingServiceDependency,
    session_id: Annotated[int, Path(gt=0)],
) -> Session:
    return await service.get_session(session_id)


@router.patch("/sessions/{session_id}", response_model=Session, tags=["Sessions"])
async def update_session(
    data: SessionUpdateRequest,
    principal: TimetableManagePrincipal,
    service: TeachingServiceDependency,
    session_id: Annotated[int, Path(gt=0)],
) -> Session:
    return await service.update_session(session_id, data, principal)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Sessions"])
async def delete_session(
    principal: TimetableManagePrincipal,
    service: TeachingServiceDependency,
    session_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.delete_session(session_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/teachers/me/availability",
    response_model=list[TeacherAvailability],
    tags=["TeacherAvailability"],
)
async def get_my_teacher_availability(
    principal: TimetableReadPrincipal,
    service: TeachingServiceDependency,
    day_id: Annotated[int | None, Query(gt=0)] = None,
) -> list[TeacherAvailability]:
    return await service.get_my_teacher_availability(principal, day_id=day_id)


@router.put(
    "/teachers/me/availability",
    response_model=list[TeacherAvailability],
    tags=["TeacherAvailability"],
)
async def replace_my_teacher_availability(
    data: TeacherAvailabilityReplaceRequest,
    principal: TimetableManagePrincipal,
    service: TeachingServiceDependency,
) -> list[TeacherAvailability]:
    return await service.replace_my_teacher_availability(data, principal)


@router.get(
    "/teachers/{teacher_id}/availability",
    response_model=list[TeacherAvailability],
    tags=["TeacherAvailability"],
)
async def get_teacher_availability(
    principal: TimetableReadPrincipal,
    service: TeachingServiceDependency,
    teacher_id: Annotated[int, Path(gt=0)],
    day_id: Annotated[int | None, Query(gt=0)] = None,
) -> list[TeacherAvailability]:
    return await service.get_teacher_availability(teacher_id, principal, day_id=day_id)


@router.put(
    "/teachers/{teacher_id}/availability",
    response_model=list[TeacherAvailability],
    tags=["TeacherAvailability"],
)
async def replace_teacher_availability(
    data: TeacherAvailabilityReplaceRequest,
    principal: TimetableManagePrincipal,
    service: TeachingServiceDependency,
    teacher_id: Annotated[int, Path(gt=0)],
) -> list[TeacherAvailability]:
    return await service.replace_teacher_availability(teacher_id, data, principal)
