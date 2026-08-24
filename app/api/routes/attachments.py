"""Protected attachment metadata, upload, and download endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Path, Query, Response, UploadFile, status
from fastapi.responses import FileResponse

from app.dependencies.auth import require_permission
from app.dependencies.services import get_attachment_service
from app.schemas.attachment import Attachment, AttachmentTable
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.schemas.page import PagedAttachments
from app.services.attachments import AttachmentService
from app.services.auth import Principal

router = APIRouter(responses=COMMON_ERROR_RESPONSES)
AttachmentServiceDependency = Annotated[AttachmentService, Depends(get_attachment_service)]
AttachmentsReadPrincipal = Annotated[Principal, Depends(require_permission("attachments.read"))]
AttachmentsManagePrincipal = Annotated[Principal, Depends(require_permission("attachments.manage"))]


@router.get("/attachments", response_model=PagedAttachments, tags=["Attachments"])
async def list_attachments(
    principal: AttachmentsReadPrincipal,
    service: AttachmentServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    table_name: AttachmentTable | None = None,
    foreign_key_id: Annotated[int | None, Query(gt=0)] = None,
) -> PagedAttachments:
    return await service.list_attachments(
        principal,
        page=page,
        page_size=page_size,
        table_name=table_name,
        foreign_key_id=foreign_key_id,
    )


@router.post(
    "/attachments",
    response_model=Attachment,
    status_code=status.HTTP_201_CREATED,
    tags=["Attachments"],
)
async def upload_attachment(
    principal: AttachmentsManagePrincipal,
    service: AttachmentServiceDependency,
    file: Annotated[UploadFile, File()],
    table_name: Annotated[AttachmentTable, Form()],
    foreign_key_id: Annotated[int, Form(gt=0)],
) -> Attachment:
    content = await file.read(service.max_upload_size_bytes + 1)
    try:
        return await service.upload_attachment(
            table_name=table_name,
            foreign_key_id=foreign_key_id,
            content=content,
            original_name=file.filename,
            actor=principal,
        )
    finally:
        await file.close()


@router.get("/attachments/{attachment_id}", response_model=Attachment, tags=["Attachments"])
async def get_attachment(
    principal: AttachmentsReadPrincipal,
    service: AttachmentServiceDependency,
    attachment_id: Annotated[int, Path(gt=0)],
) -> Attachment:
    return await service.get_attachment(principal, attachment_id)


@router.delete(
    "/attachments/{attachment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Attachments"],
)
async def delete_attachment(
    principal: AttachmentsManagePrincipal,
    service: AttachmentServiceDependency,
    attachment_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.delete_attachment(attachment_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/attachments/{attachment_id}/content", tags=["Attachments"])
async def download_attachment(
    principal: AttachmentsReadPrincipal,
    service: AttachmentServiceDependency,
    attachment_id: Annotated[int, Path(gt=0)],
) -> FileResponse:
    content = await service.get_content(principal, attachment_id)
    return FileResponse(
        content.path,
        media_type=content.mime_type,
        filename=content.original_name,
        content_disposition_type="attachment",
    )
