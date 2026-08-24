"""FastAPI service-construction dependencies."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.rate_limit import login_rate_limiter
from app.db.session import get_db
from app.services.auth import AuthService
from app.services.rbac import RBACService
from app.services.users import UserService

DatabaseSession = Annotated[AsyncSession, Depends(get_db)]
ApplicationSettings = Annotated[Settings, Depends(get_settings)]


def get_auth_service(
    session: DatabaseSession,
    settings: ApplicationSettings,
) -> AuthService:
    return AuthService(session, settings, login_rate_limiter)


def get_user_service(session: DatabaseSession) -> UserService:
    return UserService(session)


def get_rbac_service(session: DatabaseSession) -> RBACService:
    return RBACService(session)
