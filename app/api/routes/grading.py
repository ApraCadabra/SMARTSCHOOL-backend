"""Grade definitions, student results, and exam HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.dependencies.auth import require_permission
from app.dependencies.services import get_grading_service
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.schemas.exam import Exam, ExamCreateRequest, ExamUpdateRequest
from app.schemas.grade import Grade, GradeCreateRequest, GradeUpdateRequest
from app.schemas.page import PagedExams, PagedGrades, PagedStudentGrades
from app.schemas.studentGrade import (
    BulkStudentGradeRequest,
    StudentGrade,
    StudentGradeCreateRequest,
    StudentGradeUpdateRequest,
)
from app.services.auth import Principal
from app.services.grading import GradingService

router = APIRouter(responses=COMMON_ERROR_RESPONSES)
GradingServiceDependency = Annotated[GradingService, Depends(get_grading_service)]
GradesReadPrincipal = Annotated[Principal, Depends(require_permission("grades.read"))]
GradesManagePrincipal = Annotated[Principal, Depends(require_permission("grades.manage"))]
StudentGradesReadPrincipal = Annotated[
    Principal, Depends(require_permission("student_grades.read"))
]
StudentGradesManagePrincipal = Annotated[
    Principal, Depends(require_permission("student_grades.manage"))
]
ExamsReadPrincipal = Annotated[Principal, Depends(require_permission("exams.read"))]
ExamsManagePrincipal = Annotated[Principal, Depends(require_permission("exams.manage"))]


@router.get("/grades", response_model=PagedGrades, tags=["Grades"])
async def list_grades(
    principal: GradesReadPrincipal,
    service: GradingServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    subject_id: Annotated[int | None, Query(gt=0)] = None,
    grade_level: Annotated[int | None, Query(ge=1)] = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    include_deleted: bool = False,
) -> PagedGrades:
    return await service.list_grades(
        principal,
        page=page,
        page_size=page_size,
        subject_id=subject_id,
        grade_level=grade_level,
        search=search,
        include_deleted=include_deleted,
    )


@router.post("/grades", response_model=Grade, status_code=status.HTTP_201_CREATED, tags=["Grades"])
async def create_grade(
    data: GradeCreateRequest,
    principal: GradesManagePrincipal,
    service: GradingServiceDependency,
) -> Grade:
    return await service.create_grade(data, principal)


@router.get("/grades/{grade_id}", response_model=Grade, tags=["Grades"])
async def get_grade(
    principal: GradesReadPrincipal,
    service: GradingServiceDependency,
    grade_id: Annotated[int, Path(gt=0)],
    include_deleted: bool = False,
) -> Grade:
    return await service.get_grade(principal, grade_id, include_deleted=include_deleted)


@router.patch("/grades/{grade_id}", response_model=Grade, tags=["Grades"])
async def update_grade(
    data: GradeUpdateRequest,
    principal: GradesManagePrincipal,
    service: GradingServiceDependency,
    grade_id: Annotated[int, Path(gt=0)],
) -> Grade:
    return await service.update_grade(grade_id, data, principal)


@router.delete("/grades/{grade_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Grades"])
async def delete_grade(
    principal: GradesManagePrincipal,
    service: GradingServiceDependency,
    grade_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.soft_delete_grade(grade_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/grades/{grade_id}/restore", response_model=Grade, tags=["Grades"])
async def restore_grade(
    principal: GradesManagePrincipal,
    service: GradingServiceDependency,
    grade_id: Annotated[int, Path(gt=0)],
) -> Grade:
    return await service.restore_grade(grade_id, principal)


@router.get("/student-grades", response_model=PagedStudentGrades, tags=["StudentGrades"])
async def list_student_grades(
    principal: StudentGradesReadPrincipal,
    service: GradingServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    student_id: Annotated[int | None, Query(gt=0)] = None,
    subject_id: Annotated[int | None, Query(gt=0)] = None,
    grade_level: Annotated[int | None, Query(ge=1)] = None,
    class_id: Annotated[int | None, Query(gt=0)] = None,
    academic_year_id: Annotated[int | None, Query(gt=0)] = None,
    semester: Annotated[int | None, Query(ge=1, le=2)] = None,
    include_deleted: bool = False,
) -> PagedStudentGrades:
    return await service.list_student_grades(
        principal,
        page=page,
        page_size=page_size,
        student_id=student_id,
        subject_id=subject_id,
        grade_level=grade_level,
        class_id=class_id,
        academic_year_id=academic_year_id,
        semester=semester,
        include_deleted=include_deleted,
    )


@router.post(
    "/student-grades",
    response_model=StudentGrade,
    status_code=status.HTTP_201_CREATED,
    tags=["StudentGrades"],
)
async def create_student_grade(
    data: StudentGradeCreateRequest,
    principal: StudentGradesManagePrincipal,
    service: GradingServiceDependency,
) -> StudentGrade:
    return await service.create_student_grade(data, principal)


@router.post("/student-grades/bulk", response_model=list[StudentGrade], tags=["StudentGrades"])
async def bulk_save_student_grades(
    data: BulkStudentGradeRequest,
    principal: StudentGradesManagePrincipal,
    service: GradingServiceDependency,
) -> list[StudentGrade]:
    return await service.bulk_save_student_grades(data, principal)


@router.get(
    "/student-grades/{student_grade_id}", response_model=StudentGrade, tags=["StudentGrades"]
)
async def get_student_grade(
    principal: StudentGradesReadPrincipal,
    service: GradingServiceDependency,
    student_grade_id: Annotated[int, Path(gt=0)],
    include_deleted: bool = False,
) -> StudentGrade:
    return await service.get_student_grade(
        principal, student_grade_id, include_deleted=include_deleted
    )


@router.patch(
    "/student-grades/{student_grade_id}", response_model=StudentGrade, tags=["StudentGrades"]
)
async def update_student_grade(
    data: StudentGradeUpdateRequest,
    principal: StudentGradesManagePrincipal,
    service: GradingServiceDependency,
    student_grade_id: Annotated[int, Path(gt=0)],
) -> StudentGrade:
    return await service.update_student_grade(student_grade_id, data, principal)


@router.delete(
    "/student-grades/{student_grade_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["StudentGrades"],
)
async def delete_student_grade(
    principal: StudentGradesManagePrincipal,
    service: GradingServiceDependency,
    student_grade_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.soft_delete_student_grade(student_grade_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/student-grades/{student_grade_id}/restore",
    response_model=StudentGrade,
    tags=["StudentGrades"],
)
async def restore_student_grade(
    principal: StudentGradesManagePrincipal,
    service: GradingServiceDependency,
    student_grade_id: Annotated[int, Path(gt=0)],
) -> StudentGrade:
    return await service.restore_student_grade(student_grade_id, principal)


@router.get("/exams", response_model=PagedExams, tags=["Exams"])
async def list_exams(
    principal: ExamsReadPrincipal,
    service: GradingServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    academic_year_id: Annotated[int | None, Query(gt=0)] = None,
    semester: Annotated[int | None, Query(ge=1, le=2)] = None,
    subject_id: Annotated[int | None, Query(gt=0)] = None,
    grade_level: Annotated[int | None, Query(ge=1)] = None,
    class_id: Annotated[int | None, Query(gt=0)] = None,
    include_deleted: bool = False,
) -> PagedExams:
    return await service.list_exams(
        principal,
        page=page,
        page_size=page_size,
        academic_year_id=academic_year_id,
        semester=semester,
        subject_id=subject_id,
        grade_level=grade_level,
        class_id=class_id,
        include_deleted=include_deleted,
    )


@router.post("/exams", response_model=Exam, status_code=status.HTTP_201_CREATED, tags=["Exams"])
async def create_exam(
    data: ExamCreateRequest,
    principal: ExamsManagePrincipal,
    service: GradingServiceDependency,
) -> Exam:
    return await service.create_exam(data, principal)


@router.get("/exams/{exam_id}", response_model=Exam, tags=["Exams"])
async def get_exam(
    principal: ExamsReadPrincipal,
    service: GradingServiceDependency,
    exam_id: Annotated[int, Path(gt=0)],
    include_deleted: bool = False,
) -> Exam:
    return await service.get_exam(principal, exam_id, include_deleted=include_deleted)


@router.patch("/exams/{exam_id}", response_model=Exam, tags=["Exams"])
async def update_exam(
    data: ExamUpdateRequest,
    principal: ExamsManagePrincipal,
    service: GradingServiceDependency,
    exam_id: Annotated[int, Path(gt=0)],
) -> Exam:
    return await service.update_exam(exam_id, data, principal)


@router.delete("/exams/{exam_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Exams"])
async def delete_exam(
    principal: ExamsManagePrincipal,
    service: GradingServiceDependency,
    exam_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.soft_delete_exam(exam_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/exams/{exam_id}/restore", response_model=Exam, tags=["Exams"])
async def restore_exam(
    principal: ExamsManagePrincipal,
    service: GradingServiceDependency,
    exam_id: Annotated[int, Path(gt=0)],
) -> Exam:
    return await service.restore_exam(exam_id, principal)
