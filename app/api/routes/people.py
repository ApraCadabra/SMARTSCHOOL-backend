"""Teacher, guardian, and student HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.dependencies.auth import require_permission
from app.dependencies.services import get_people_service
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.schemas.guardian import (
    Guardian,
    GuardianCreateRequest,
    GuardianUpdateRequest,
    GuardianUserCreateRequest,
)
from app.schemas.page import PagedGuardians, PagedStudents, PagedTeachers
from app.schemas.student import (
    Student,
    StudentCreateRequest,
    StudentUpdateRequest,
    StudentVerifyRequest,
)
from app.schemas.teacher import (
    Teacher,
    TeacherCreateRequest,
    TeacherUpdateRequest,
    TeacherUserCreateRequest,
)
from app.services.auth import Principal
from app.services.people import PeopleService

router = APIRouter(responses=COMMON_ERROR_RESPONSES)
PeopleServiceDependency = Annotated[PeopleService, Depends(get_people_service)]
TeachersReadPrincipal = Annotated[Principal, Depends(require_permission("teachers.read"))]
TeachersManagePrincipal = Annotated[Principal, Depends(require_permission("teachers.manage"))]
GuardiansReadPrincipal = Annotated[Principal, Depends(require_permission("guardians.read"))]
GuardiansManagePrincipal = Annotated[Principal, Depends(require_permission("guardians.manage"))]
StudentsReadPrincipal = Annotated[Principal, Depends(require_permission("students.read"))]
StudentsManagePrincipal = Annotated[Principal, Depends(require_permission("students.manage"))]
StudentsVerifyPrincipal = Annotated[Principal, Depends(require_permission("students.verify"))]


@router.get("/teachers", response_model=PagedTeachers, tags=["Teachers"])
async def list_teachers(
    principal: TeachersReadPrincipal,
    service: PeopleServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    search: Annotated[str | None, Query(max_length=200)] = None,
    include_deleted: bool = False,
) -> PagedTeachers:
    return await service.list_teachers(
        principal,
        page=page,
        page_size=page_size,
        search=search,
        include_deleted=include_deleted,
    )


@router.post(
    "/teachers", response_model=Teacher, status_code=status.HTTP_201_CREATED, tags=["Teachers"]
)
async def create_teacher(
    data: TeacherCreateRequest,
    principal: TeachersManagePrincipal,
    service: PeopleServiceDependency,
) -> Teacher:
    return await service.create_teacher(data, principal)


@router.post(
    "/teachers/create-user",
    response_model=Teacher,
    status_code=status.HTTP_201_CREATED,
    tags=["Teachers"],
)
async def create_teacher_with_user(
    data: TeacherUserCreateRequest,
    principal: TeachersManagePrincipal,
    service: PeopleServiceDependency,
) -> Teacher:
    return await service.create_teacher_with_user(data, principal)


@router.get("/teachers/{teacher_id}", response_model=Teacher, tags=["Teachers"])
async def get_teacher(
    principal: TeachersReadPrincipal,
    service: PeopleServiceDependency,
    teacher_id: Annotated[int, Path(gt=0)],
    include_deleted: bool = False,
) -> Teacher:
    return await service.get_teacher(principal, teacher_id, include_deleted=include_deleted)


@router.patch("/teachers/{teacher_id}", response_model=Teacher, tags=["Teachers"])
async def update_teacher(
    data: TeacherUpdateRequest,
    principal: TeachersManagePrincipal,
    service: PeopleServiceDependency,
    teacher_id: Annotated[int, Path(gt=0)],
) -> Teacher:
    return await service.update_teacher(teacher_id, data, principal)


@router.delete("/teachers/{teacher_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Teachers"])
async def delete_teacher(
    principal: TeachersManagePrincipal,
    service: PeopleServiceDependency,
    teacher_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.soft_delete_teacher(teacher_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/teachers/{teacher_id}/restore", response_model=Teacher, tags=["Teachers"])
async def restore_teacher(
    principal: TeachersManagePrincipal,
    service: PeopleServiceDependency,
    teacher_id: Annotated[int, Path(gt=0)],
) -> Teacher:
    return await service.restore_teacher(teacher_id, principal)


@router.get("/guardians", response_model=PagedGuardians, tags=["Guardians"])
async def list_guardians(
    principal: GuardiansReadPrincipal,
    service: PeopleServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    search: Annotated[str | None, Query(max_length=200)] = None,
    include_deleted: bool = False,
) -> PagedGuardians:
    return await service.list_guardians(
        principal,
        page=page,
        page_size=page_size,
        search=search,
        include_deleted=include_deleted,
    )


@router.post(
    "/guardians", response_model=Guardian, status_code=status.HTTP_201_CREATED, tags=["Guardians"]
)
async def create_guardian(
    data: GuardianCreateRequest,
    principal: GuardiansManagePrincipal,
    service: PeopleServiceDependency,
) -> Guardian:
    return await service.create_guardian(data, principal)


@router.post(
    "/guardians/create-user",
    response_model=Guardian,
    status_code=status.HTTP_201_CREATED,
    tags=["Guardians"],
)
async def create_guardian_with_user(
    data: GuardianUserCreateRequest,
    principal: GuardiansManagePrincipal,
    service: PeopleServiceDependency,
) -> Guardian:
    return await service.create_guardian_with_user(data, principal)


@router.get("/guardians/me/students", response_model=list[Student], tags=["Guardians", "Students"])
async def list_my_guardian_students(
    principal: StudentsReadPrincipal,
    service: PeopleServiceDependency,
) -> list[Student]:
    return await service.list_my_guardian_students(principal)


@router.get("/guardians/{guardian_id}", response_model=Guardian, tags=["Guardians"])
async def get_guardian(
    principal: GuardiansReadPrincipal,
    service: PeopleServiceDependency,
    guardian_id: Annotated[int, Path(gt=0)],
    include_deleted: bool = False,
) -> Guardian:
    return await service.get_guardian(principal, guardian_id, include_deleted=include_deleted)


@router.patch("/guardians/{guardian_id}", response_model=Guardian, tags=["Guardians"])
async def update_guardian(
    data: GuardianUpdateRequest,
    principal: GuardiansManagePrincipal,
    service: PeopleServiceDependency,
    guardian_id: Annotated[int, Path(gt=0)],
) -> Guardian:
    return await service.update_guardian(guardian_id, data, principal)


@router.delete(
    "/guardians/{guardian_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Guardians"]
)
async def delete_guardian(
    principal: GuardiansManagePrincipal,
    service: PeopleServiceDependency,
    guardian_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.soft_delete_guardian(guardian_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/guardians/{guardian_id}/restore", response_model=Guardian, tags=["Guardians"])
async def restore_guardian(
    principal: GuardiansManagePrincipal,
    service: PeopleServiceDependency,
    guardian_id: Annotated[int, Path(gt=0)],
) -> Guardian:
    return await service.restore_guardian(guardian_id, principal)


@router.get("/students", response_model=PagedStudents, tags=["Students"])
async def list_students(
    principal: StudentsReadPrincipal,
    service: PeopleServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    search: Annotated[str | None, Query(max_length=200)] = None,
    academic_year_id: Annotated[int | None, Query(gt=0)] = None,
    class_id: Annotated[int | None, Query(gt=0)] = None,
    include_deleted: bool = False,
) -> PagedStudents:
    return await service.list_students(
        principal,
        page=page,
        page_size=page_size,
        search=search,
        academic_year_id=academic_year_id,
        class_id=class_id,
        include_deleted=include_deleted,
    )


@router.post(
    "/students", response_model=Student, status_code=status.HTTP_201_CREATED, tags=["Students"]
)
async def create_student(
    data: StudentCreateRequest,
    principal: StudentsManagePrincipal,
    service: PeopleServiceDependency,
) -> Student:
    return await service.create_student(data, principal)


@router.get("/students/{student_id}", response_model=Student, tags=["Students"])
async def get_student(
    principal: StudentsReadPrincipal,
    service: PeopleServiceDependency,
    student_id: Annotated[int, Path(gt=0)],
    include_deleted: bool = False,
) -> Student:
    return await service.get_student(principal, student_id, include_deleted=include_deleted)


@router.patch("/students/{student_id}", response_model=Student, tags=["Students"])
async def update_student(
    data: StudentUpdateRequest,
    principal: StudentsManagePrincipal,
    service: PeopleServiceDependency,
    student_id: Annotated[int, Path(gt=0)],
) -> Student:
    return await service.update_student(student_id, data, principal)


@router.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Students"])
async def delete_student(
    principal: StudentsManagePrincipal,
    service: PeopleServiceDependency,
    student_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.soft_delete_student(student_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/students/{student_id}/verify", response_model=Student, tags=["Students"])
async def verify_student(
    student_id: Annotated[int, Path(gt=0)],
    principal: StudentsVerifyPrincipal,
    service: PeopleServiceDependency,
    data: StudentVerifyRequest | None = None,
) -> Student:
    return await service.verify_student(student_id, data.note if data else None, principal)


@router.post("/students/{student_id}/restore", response_model=Student, tags=["Students"])
async def restore_student(
    principal: StudentsManagePrincipal,
    service: PeopleServiceDependency,
    student_id: Annotated[int, Path(gt=0)],
) -> Student:
    return await service.restore_student(student_id, principal)
