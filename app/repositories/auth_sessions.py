"""Authentication-session persistence operations."""

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.rbac import Role
from app.models.user import AuthSession, User


class AuthSessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, auth_session: AuthSession) -> AuthSession:
        self.session.add(auth_session)
        await self.session.flush()
        return auth_session

    async def get(self, session_id: str, *, for_update: bool = False) -> AuthSession | None:
        statement = (
            select(AuthSession)
            .where(AuthSession.session_id == session_id)
            .options(
                selectinload(AuthSession.user)
                .selectinload(User.role)
                .selectinload(Role.permissions)
            )
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def get_by_refresh_hash(
        self,
        refresh_token_hash: str,
        *,
        for_update: bool = False,
    ) -> AuthSession | None:
        statement = (
            select(AuthSession)
            .where(AuthSession.refresh_token_hash == refresh_token_hash)
            .options(
                selectinload(AuthSession.user)
                .selectinload(User.role)
                .selectinload(Role.permissions)
            )
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def revoke_all_for_user(
        self,
        user_id: int,
        revoked_at: datetime,
        *,
        exclude_session_id: str | None = None,
    ) -> None:
        statement = (
            update(AuthSession)
            .where(
                AuthSession.user_id == user_id,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at)
        )
        if exclude_session_id is not None:
            statement = statement.where(AuthSession.session_id != exclude_session_id)
        await self.session.execute(statement)
