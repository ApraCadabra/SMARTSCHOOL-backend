"""Academic year, class, and enrollment HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.dependencies.auth import require_permission
from app.dependencies.services import get_academic_service
from app.schemas.academic_year import (
    AcademicYear,
    AcademicYearCreateRequest,
    AcademicYearUpdateRequest,
)
from app.schemas.classes import Class, ClassCreateRequest, ClassUpdateRequest
from app.schemas.enrollment import Enrollment, EnrollmentCreateRequest, EnrollmentUpdateRequest
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.schemas.page import PagedAcademicYears, PagedClasses, PagedEnrollments
from app.schemas.student import Student
from app.services.academic import AcademicService
from app.services.auth import Principal

router = APIRouter(responses=COMMON_ERROR_RESPONSES)
AcademicServiceDependency = Annotated[AcademicService, Depends(get_academic_service)]
AcademicYearsReadPrincipal = Annotated[
    Principal, Depends(require_permission("academic_years.read"))
]
AcademicYearsManagePrincipal = Annotated[
    Principal, Depends(require_permission("academic_years.manage"))
]
ClassesReadPrincipal = Annotated[Principal, Depends(require_permission("classes.read"))]
ClassesManagePrincipal = Annotated[Principal, Depends(require_permission("classes.manage"))]
StudentsReadPrincipal = Annotated[Principal, Depends(require_permission("students.read"))]
EnrollmentsReadPrincipal = Annotated[Principal, Depends(require_permission("enrollments.read"))]
EnrollmentsManagePrincipal = Annotated[Principal, Depends(require_permission("enrollments.manage"))]


@router.get("/academic-years", response_model=PagedAcademicYears, tags=["AcademicYears"])
async def list_academic_years(
    _: AcademicYearsReadPrincipal,
    service: AcademicServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> PagedAcademicYears:
    return await service.list_academic_years(page=page, page_size=page_size)


@router.post(
    "/academic-years",
    response_model=AcademicYear,
    status_code=status.HTTP_201_CREATED,
    tags=["AcademicYears"],
)
async def create_academic_year(
    data: AcademicYearCreateRequest,
    principal: AcademicYearsManagePrincipal,
    service: AcademicServiceDependency,
) -> AcademicYear:
    return await service.create_academic_year(data, principal)


@router.get("/academic-years/current", response_model=AcademicYear, tags=["AcademicYears"])
async def get_current_academic_year(
    _: AcademicYearsReadPrincipal,
    service: AcademicServiceDependency,
) -> AcademicYear:
    return await service.get_current_academic_year()


@router.get(
    "/academic-years/{academic_year_id}", response_model=AcademicYear, tags=["AcademicYears"]
)
async def get_academic_year(
    _: AcademicYearsReadPrincipal,
    service: AcademicServiceDependency,
    academic_year_id: Annotated[int, Path(gt=0)],
) -> AcademicYear:
    return await service.get_academic_year(academic_year_id)


@router.patch(
    "/academic-years/{academic_year_id}", response_model=AcademicYear, tags=["AcademicYears"]
)
async def update_academic_year(
    data: AcademicYearUpdateRequest,
    principal: AcademicYearsManagePrincipal,
    service: AcademicServiceDependency,
    academic_year_id: Annotated[int, Path(gt=0)],
) -> AcademicYear:
    return await service.update_academic_year(academic_year_id, data, principal)


@router.delete(
    "/academic-years/{academic_year_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["AcademicYears"],
)
async def delete_academic_year(
    principal: AcademicYearsManagePrincipal,
    service: AcademicServiceDependency,
    academic_year_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.delete_academic_year(academic_year_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/classes", response_model=PagedClasses, tags=["Classes"])
async def list_classes(
    principal: ClassesReadPrincipal,
    service: AcademicServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    academic_year_id: Annotated[int | None, Query(gt=0)] = None,
    teacher_id: Annotated[int | None, Query(gt=0)] = None,
    grade_level: Annotated[int | None, Query(ge=1)] = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    include_deleted: bool = False,
) -> PagedClasses:
    return await service.list_classes(
        principal,
        page=page,
        page_size=page_size,
        academic_year_id=academic_year_id,
        teacher_id=teacher_id,
        grade_level=grade_level,
        search=search,
        include_deleted=include_deleted,
    )


@router.post(
    "/classes", response_model=Class, status_code=status.HTTP_201_CREATED, tags=["Classes"]
)
async def create_class(
    data: ClassCreateRequest,
    principal: ClassesManagePrincipal,
    service: AcademicServiceDependency,
) -> Class:
    return await service.create_class(data, principal)


@router.get("/classes/{class_id}", response_model=Class, tags=["Classes"])
async def get_class(
    principal: ClassesReadPrincipal,
    service: AcademicServiceDependency,
    class_id: Annotated[int, Path(gt=0)],
    include_deleted: bool = False,
) -> Class:
    return await service.get_class(principal, class_id, include_deleted=include_deleted)


@router.patch("/classes/{class_id}", response_model=Class, tags=["Classes"])
async def update_class(
    data: ClassUpdateRequest,
    principal: ClassesManagePrincipal,
    service: AcademicServiceDependency,
    class_id: Annotated[int, Path(gt=0)],
) -> Class:
    return await service.update_class(class_id, data, principal)


@router.delete("/classes/{class_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Classes"])
async def delete_class(
    principal: ClassesManagePrincipal,
    service: AcademicServiceDependency,
    class_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.soft_delete_class(class_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/classes/{class_id}/restore", response_model=Class, tags=["Classes"])
async def restore_class(
    principal: ClassesManagePrincipal,
    service: AcademicServiceDependency,
    class_id: Annotated[int, Path(gt=0)],
) -> Class:
    return await service.restore_class(class_id, principal)


@router.get(
    "/classes/{class_id}/students", response_model=list[Student], tags=["Classes", "Students"]
)
async def list_class_students(
    principal: StudentsReadPrincipal,
    service: AcademicServiceDependency,
    class_id: Annotated[int, Path(gt=0)],
) -> list[Student]:
    return await service.list_class_students(principal, class_id)


@router.get("/enrollments", response_model=PagedEnrollments, tags=["Enrollments"])
async def list_enrollments(
    principal: EnrollmentsReadPrincipal,
    service: AcademicServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    student_id: Annotated[int | None, Query(gt=0)] = None,
    class_id: Annotated[int | None, Query(gt=0)] = None,
    academic_year_id: Annotated[int | None, Query(gt=0)] = None,
) -> PagedEnrollments:
    return await service.list_enrollments(
        principal,
        page=page,
        page_size=page_size,
        student_id=student_id,
        class_id=class_id,
        academic_year_id=academic_year_id,
    )


@router.post(
    "/enrollments",
    response_model=Enrollment,
    status_code=status.HTTP_201_CREATED,
    tags=["Enrollments"],
)
async def create_enrollment(
    data: EnrollmentCreateRequest,
    principal: EnrollmentsManagePrincipal,
    service: AcademicServiceDependency,
) -> Enrollment:
    return await service.create_enrollment(data, principal)


@router.get(
    "/students/{student_id}/enrollments", response_model=list[Enrollment], tags=["Enrollments"]
)
async def list_student_enrollments(
    principal: EnrollmentsReadPrincipal,
    service: AcademicServiceDependency,
    student_id: Annotated[int, Path(gt=0)],
) -> list[Enrollment]:
    return await service.list_student_enrollments(principal, student_id)


@router.get("/enrollments/{enrollment_id}", response_model=Enrollment, tags=["Enrollments"])
async def get_enrollment(
    principal: EnrollmentsReadPrincipal,
    service: AcademicServiceDependency,
    enrollment_id: Annotated[int, Path(gt=0)],
) -> Enrollment:
    return await service.get_enrollment(principal, enrollment_id)


@router.patch("/enrollments/{enrollment_id}", response_model=Enrollment, tags=["Enrollments"])
async def update_enrollment(
    data: EnrollmentUpdateRequest,
    principal: EnrollmentsManagePrincipal,
    service: AcademicServiceDependency,
    enrollment_id: Annotated[int, Path(gt=0)],
) -> Enrollment:
    return await service.update_enrollment(enrollment_id, data, principal)


@router.delete(
    "/enrollments/{enrollment_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Enrollments"]
)
async def delete_enrollment(
    principal: EnrollmentsManagePrincipal,
    service: AcademicServiceDependency,
    enrollment_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.delete_enrollment(enrollment_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
