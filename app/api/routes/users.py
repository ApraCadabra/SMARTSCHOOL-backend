"""User administration HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.dependencies.auth import require_permission
from app.dependencies.services import get_user_service
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.schemas.page import PagedUsers
from app.schemas.user import User, UserCreateRequest, UserUpdateRequest
from app.services.auth import Principal
from app.services.users import UserService

router = APIRouter(prefix="/users", tags=["Users"], responses=COMMON_ERROR_RESPONSES)
UserServiceDependency = Annotated[UserService, Depends(get_user_service)]
UsersReadPrincipal = Annotated[Principal, Depends(require_permission("users.read"))]
UsersManagePrincipal = Annotated[Principal, Depends(require_permission("users.manage"))]


@router.get("", response_model=PagedUsers)
async def list_users(
    principal: UsersReadPrincipal,
    service: UserServiceDependency,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    search: Annotated[str | None, Query(max_length=200)] = None,
    include_deleted: bool = False,
) -> PagedUsers:
    return await service.list(
        principal,
        page=page,
        page_size=page_size,
        search=search,
        include_deleted=include_deleted,
    )


@router.post("", response_model=User, status_code=status.HTTP_201_CREATED)
async def create_user(
    data: UserCreateRequest,
    principal: UsersManagePrincipal,
    service: UserServiceDependency,
) -> User:
    return await service.create(data, principal)


@router.get("/{user_id}", response_model=User)
async def get_user(
    principal: UsersReadPrincipal,
    service: UserServiceDependency,
    user_id: Annotated[int, Path(gt=0)],
    include_deleted: bool = False,
) -> User:
    return await service.get(
        principal,
        user_id,
        include_deleted=include_deleted,
    )


@router.patch("/{user_id}", response_model=User)
async def update_user(
    data: UserUpdateRequest,
    principal: UsersManagePrincipal,
    service: UserServiceDependency,
    user_id: Annotated[int, Path(gt=0)],
) -> User:
    return await service.update(user_id, data, principal)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    principal: UsersManagePrincipal,
    service: UserServiceDependency,
    user_id: Annotated[int, Path(gt=0)],
) -> Response:
    await service.soft_delete(user_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{user_id}/restore", response_model=User)
async def restore_user(
    principal: UsersManagePrincipal,
    service: UserServiceDependency,
    user_id: Annotated[int, Path(gt=0)],
) -> User:
    return await service.restore(user_id, principal)
