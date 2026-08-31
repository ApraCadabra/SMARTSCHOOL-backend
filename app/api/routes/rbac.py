"""Role, permission, and permission-matrix HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.dependencies.auth import require_permission
from app.dependencies.services import get_rbac_service
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.schemas.page import PagedPermissions, PagedRoles
from app.schemas.permission import Permission, PermissionCreateRequest, PermissionUpdateRequest
from app.schemas.permissionMatrix import RolePermissionsReplaceRequest
from app.schemas.role import Role, RoleCreateRequest, RoleUpdateRequest
from app.services.auth import Principal
from app.services.rbac import RBACService

router = APIRouter(tags=["Roles", "Permissions"], responses=COMMON_ERROR_RESPONSES)
RBACServiceDependency = Annotated[RBACService, Depends(get_rbac_service)]
RolesManagePrincipal = Annotated[Principal, Depends(require_permission("roles.manage"))]


@router.get("/roles", response_model=PagedRoles, tags=["Roles"])
async def list_roles(
    _: RolesManagePrincipal,
    service: RBACServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
) -> PagedRoles:
    return await service.list_roles(page=page, page_size=page_size)


@router.post("/roles", response_model=Role, status_code=status.HTTP_201_CREATED, tags=["Roles"])
async def create_role(
    data: RoleCreateRequest,
    principal: RolesManagePrincipal,
    service: RBACServiceDependency,
) -> Role:
    return await service.create_role(data.name, data.color, principal)


@router.get("/roles/{role_id}", response_model=Role, tags=["Roles"])
async def get_role(
    _: RolesManagePrincipal,
    service: RBACServiceDependency,
    role_id: Annotated[int, Path(gt=0)],
) -> Role:
    return await service.get_role(role_id)


@router.patch("/roles/{role_id}", response_model=Role, tags=["Roles"])
async def update_role(
    data: RoleUpdateRequest,
    principal: RolesManagePrincipal,
    service: RBACServiceDependency,
    role_id: Annotated[int, Path(gt=0)],
) -> Role:
    return await service.update_role(role_id, data.name, data.color, principal)


@router.delete("/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Roles"])
async def delete_role(
    principal: RolesManagePrincipal,
    service: RBACServiceDependency,
    role_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.delete_role(role_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/permissions", response_model=PagedPermissions, tags=["Permissions"])
async def list_permissions(
    _: RolesManagePrincipal,
    service: RBACServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    search: Annotated[str | None, Query(max_length=200)] = None,
) -> PagedPermissions:
    return await service.list_permissions(page=page, page_size=page_size, search=search)


@router.post(
    "/permissions",
    response_model=Permission,
    status_code=status.HTTP_201_CREATED,
    tags=["Permissions"],
)
async def create_permission(
    data: PermissionCreateRequest,
    principal: RolesManagePrincipal,
    service: RBACServiceDependency,
) -> Permission:
    return await service.create_permission(data.name, principal)


@router.get("/permissions/{permission_id}", response_model=Permission, tags=["Permissions"])
async def get_permission(
    _: RolesManagePrincipal,
    service: RBACServiceDependency,
    permission_id: Annotated[int, Path(gt=0)],
) -> Permission:
    return await service.get_permission(permission_id)


@router.patch(
    "/permissions/{permission_id}",
    response_model=Permission,
    tags=["Permissions"],
)
async def update_permission(
    data: PermissionUpdateRequest,
    principal: RolesManagePrincipal,
    service: RBACServiceDependency,
    permission_id: Annotated[int, Path(gt=0)],
) -> Permission:
    return await service.update_permission(permission_id, data.name, principal)


@router.delete(
    "/permissions/{permission_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Permissions"],
)
async def delete_permission(
    principal: RolesManagePrincipal,
    service: RBACServiceDependency,
    permission_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.delete_permission(permission_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/roles/{role_id}/permissions",
    response_model=list[Permission],
    tags=["Roles", "Permissions"],
)
async def get_role_permissions(
    _: RolesManagePrincipal,
    service: RBACServiceDependency,
    role_id: Annotated[int, Path(gt=0)],
) -> list[Permission]:
    return await service.get_role_permissions(role_id)


@router.put(
    "/roles/{role_id}/permissions",
    response_model=list[Permission],
    tags=["Roles", "Permissions"],
)
async def replace_role_permissions(
    data: RolePermissionsReplaceRequest,
    principal: RolesManagePrincipal,
    service: RBACServiceDependency,
    role_id: Annotated[int, Path(gt=0)],
) -> list[Permission]:
    return await service.replace_role_permissions(role_id, data.permission_ids, principal)
