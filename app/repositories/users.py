"""User persistence operations."""

from __future__ import annotations

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.rbac import Role
from app.models.user import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(
        self,
        user_id: int,
        *,
        include_deleted: bool = False,
        for_update: bool = False,
    ) -> User | None:
        statement = (
            select(User)
            .where(User.user_id == user_id)
            .options(selectinload(User.role).selectinload(Role.permissions))
        )
        if not include_deleted:
            statement = statement.where(User.deleted_at.is_(None))
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def get_by_email(
        self,
        email: str,
        *,
        include_deleted: bool = False,
    ) -> User | None:
        statement = (
            select(User)
            .where(func.lower(User.email) == email)
            .options(selectinload(User.role).selectinload(Role.permissions))
        )
        if not include_deleted:
            statement = statement.where(User.deleted_at.is_(None))
        return await self.session.scalar(statement)

    async def active_email_exists(self, email: str, *, exclude_id: int | None = None) -> bool:
        statement = select(User.user_id).where(
            func.lower(User.email) == email,
            User.deleted_at.is_(None),
        )
        if exclude_id is not None:
            statement = statement.where(User.user_id != exclude_id)
        return await self.session.scalar(statement) is not None

    async def list(
        self,
        *,
        offset: int,
        limit: int,
        search: str | None,
        include_deleted: bool,
    ) -> tuple[list[User], int]:
        filters = []
        if not include_deleted:
            filters.append(User.deleted_at.is_(None))
        if search:
            pattern = f"%{search.casefold()}%"
            filters.append(
                or_(
                    func.lower(User.email).like(pattern),
                    func.lower(User.name).like(pattern),
                )
            )
        statement = (
            select(User)
            .where(*filters)
            .options(selectinload(User.role).selectinload(Role.permissions))
            .order_by(User.user_id)
            .offset(offset)
            .limit(limit)
        )
        count_statement = select(func.count(User.user_id)).where(*filters)
        users = list((await self.session.scalars(statement)).all())
        total = int((await self.session.scalar(count_statement)) or 0)
        return users, total

    async def add(self, user: User) -> User:
        self.session.add(user)
        await self.session.flush()
        await self.session.refresh(user, attribute_names=["role"])
        return user
