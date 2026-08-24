"""Authentication HTTP endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.dependencies.auth import CurrentPrincipal
from app.dependencies.services import get_auth_service
from app.schemas.auth import (
    AuthTokenResponse,
    ChangePasswordRequest,
    LoginRequest,
    MeResponse,
    RefreshRequest,
)
from app.schemas.error import COMMON_ERROR_RESPONSES
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"], responses=COMMON_ERROR_RESPONSES)
AuthServiceDependency = Annotated[AuthService, Depends(get_auth_service)]


@router.post("/login", response_model=AuthTokenResponse, openapi_extra={"security": []})
async def login(
    data: LoginRequest,
    request: Request,
    service: AuthServiceDependency,
) -> AuthTokenResponse:
    client_address = request.client.host if request.client else "unknown"
    return await service.login(
        email=str(data.email),
        password=data.password,
        client_address=client_address,
    )


@router.post("/refresh", response_model=AuthTokenResponse, openapi_extra={"security": []})
async def refresh(
    data: RefreshRequest,
    service: AuthServiceDependency,
) -> AuthTokenResponse:
    return await service.refresh(data.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    principal: CurrentPrincipal,
    service: AuthServiceDependency,
) -> Response:
    await service.logout(principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=MeResponse)
async def me(
    principal: CurrentPrincipal,
    service: AuthServiceDependency,
) -> MeResponse:
    return service.me(principal)


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    data: ChangePasswordRequest,
    principal: CurrentPrincipal,
    service: AuthServiceDependency,
) -> Response:
    await service.change_password(
        principal,
        current_password=data.current_password,
        new_password=data.new_password,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
