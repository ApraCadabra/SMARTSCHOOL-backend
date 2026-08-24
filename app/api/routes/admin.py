"""HTTP endpoints for imports, report cards, dashboard, and audit history."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Path, Query, Response, UploadFile, status

from app.dependencies.auth import require_permission
from app.dependencies.services import get_admin_service, get_import_service
from app.schemas.dashboard import DashboardSummary
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.schemas.job import JobAcceptedResponse, JobStatus
from app.schemas.log import AuditLog
from app.schemas.page import PagedAuditLogs
from app.services.admin import AdminService
from app.services.auth import Principal
from app.services.imports import ImportService

router = APIRouter(responses=COMMON_ERROR_RESPONSES)
AdminServiceDependency = Annotated[AdminService, Depends(get_admin_service)]
ImportServiceDependency = Annotated[ImportService, Depends(get_import_service)]
ImportsPrincipal = Annotated[Principal, Depends(require_permission("imports.students"))]
ReportsPrincipal = Annotated[Principal, Depends(require_permission("reports.read"))]
AuditLogsPrincipal = Annotated[Principal, Depends(require_permission("audit_logs.read"))]
DashboardPrincipal = Annotated[Principal, Depends(require_permission("dashboard.read"))]


@router.post(
    "/imports/students",
    response_model=JobAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Imports"],
)
async def validate_student_import(
    principal: ImportsPrincipal,
    service: ImportServiceDependency,
    file: Annotated[UploadFile, File(description="UTF-8 CSV student import")],
    academic_year_id: Annotated[int, Form(gt=0)],
    dry_run: Annotated[bool, Form()] = True,
) -> JobAcceptedResponse:
    content = await file.read()
    await file.close()
    return await service.validate_student_import(
        content=content,
        academic_year_id=academic_year_id,
        dry_run=dry_run,
        actor=principal,
    )


@router.post("/imports/students/{job_id}/commit", response_model=JobStatus, tags=["Imports"])
async def commit_student_import(
    job_id: Annotated[str, Path(min_length=1, max_length=36)],
    principal: ImportsPrincipal,
    service: ImportServiceDependency,
) -> JobStatus:
    return await service.commit_student_import(job_id, principal)


@router.get("/jobs/{job_id}", response_model=JobStatus, tags=["Jobs"])
async def get_job(
    job_id: Annotated[str, Path(min_length=1, max_length=36)],
    principal: ImportsPrincipal,
    service: ImportServiceDependency,
) -> JobStatus:
    return await service.get_job(job_id, principal)


@router.get("/students/{student_id}/report-card", tags=["Reports"])
async def report_card(
    student_id: Annotated[int, Path(gt=0)],
    principal: ReportsPrincipal,
    service: AdminServiceDependency,
    academic_year_id: Annotated[int, Query(gt=0)],
    semester: Annotated[int, Query(ge=1, le=2)],
) -> Response:
    document = await service.report_card(
        student_id=student_id,
        academic_year_id=academic_year_id,
        semester=semester,
        actor=principal,
    )
    return Response(
        content=document,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="report-card-{student_id}.pdf"'},
    )


@router.get("/audit-logs", response_model=PagedAuditLogs, tags=["AuditLogs"])
async def list_audit_logs(
    _: AuditLogsPrincipal,
    service: AdminServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    user_id: Annotated[int | None, Query(gt=0)] = None,
    action: Annotated[str | None, Query(max_length=100)] = None,
    table_name: Annotated[str | None, Query(max_length=100)] = None,
    foreign_key_id: Annotated[int | None, Query(gt=0)] = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> PagedAuditLogs:
    return await service.list_audit_logs(
        page=page,
        page_size=page_size,
        user_id=user_id,
        action=action,
        table_name=table_name,
        foreign_key_id=foreign_key_id,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/audit-logs/{audit_log_id}", response_model=AuditLog, tags=["AuditLogs"])
async def get_audit_log(
    audit_log_id: Annotated[int, Path(gt=0)],
    _: AuditLogsPrincipal,
    service: AdminServiceDependency,
) -> AuditLog:
    return await service.get_audit_log(audit_log_id)


@router.get("/dashboard/summary", response_model=DashboardSummary, tags=["Dashboard"])
async def dashboard_summary(
    principal: DashboardPrincipal,
    service: AdminServiceDependency,
    academic_year_id: Annotated[int | None, Query(gt=0)] = None,
) -> DashboardSummary:
    return await service.dashboard_summary(academic_year_id=academic_year_id, actor=principal)
