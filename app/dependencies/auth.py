"""JWT authentication and permission-check dependencies."""

from collections.abc import Callable, Coroutine
from typing import Annotated, Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt.exceptions import InvalidTokenError

from app.core.exceptions import AuthenticationError, ForbiddenError
from app.core.security import decode_access_token
from app.dependencies.services import get_auth_service
from app.services.auth import AuthService, Principal

bearer_scheme = HTTPBearer(scheme_name="bearerAuth", bearerFormat="JWT", auto_error=False)
AuthServiceDependency = Annotated[AuthService, Depends(get_auth_service)]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    service: AuthServiceDependency,
) -> Principal:
    """Resolve and validate the active user and server-side session."""
    if credentials is None:
        raise AuthenticationError("Authentication required")
    try:
        payload = decode_access_token(credentials.credentials)
    except InvalidTokenError as exc:
        raise AuthenticationError("Could not validate credentials") from exc

    subject = payload.get("sub")
    session_id = payload.get("sid")
    token_type = payload.get("typ")
    if not isinstance(subject, str) or not isinstance(session_id, str):
        raise AuthenticationError("Could not validate credentials")
    return await service.authenticate_access(
        subject=subject,
        session_id=session_id,
        token_type=token_type if isinstance(token_type, str) else None,
    )


CurrentPrincipal = Annotated[Principal, Depends(get_current_user)]
PermissionDependency = Callable[..., Coroutine[Any, Any, Principal]]


def require_permission(permission_name: str) -> PermissionDependency:
    """Build a dependency that requires one permission on the current role."""

    async def permission_dependency(principal: CurrentPrincipal) -> Principal:
        if permission_name not in principal.permissions:
            raise ForbiddenError(
                "You do not have permission to perform this action",
                code="PERMISSION_REQUIRED",
            )
        return principal

    return permission_dependency


async def require_admin(principal: CurrentPrincipal) -> Principal:
    """Require the System Admin role specifically, independent of the permission
    matrix. Used where a business rule restricts an action to administrators
    regardless of what any role's granted permissions say — e.g. changes to the
    school-wide timetable, which every other role's permissions must never be
    able to unlock by being granted "timetable.manage" through the Roles page.
    """
    if principal.role_name != "Admin":
        raise ForbiddenError(
            "This action is restricted to system administrators",
            code="ADMIN_ONLY",
        )
    return principal


async def get_current_subject(principal: CurrentPrincipal) -> str:
    """Backward-compatible subject helper for existing callers."""
    return str(principal.user.user_id)
