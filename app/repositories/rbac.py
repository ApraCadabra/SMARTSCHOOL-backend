"""Role, permission, and permission-matrix persistence operations."""

from __future__ import annotations

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.rbac import Permission, PermissionMatrix, Role
from app.models.user import User


class RoleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, role_id: int, *, for_update: bool = False) -> Role | None:
        statement = (
            select(Role).where(Role.role_id == role_id).options(selectinload(Role.permissions))
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def get_by_name(self, name: str) -> Role | None:
        return await self.session.scalar(select(Role).where(Role.name == name))

    async def list(self, *, offset: int, limit: int) -> tuple[list[Role], int]:
        roles = list(
            (
                await self.session.scalars(
                    select(Role)
                    .options(selectinload(Role.permissions))
                    .order_by(Role.role_id)
                    .offset(offset)
                    .limit(limit)
                )
            ).all()
        )
        total = int((await self.session.scalar(select(func.count(Role.role_id)))) or 0)
        return roles, total

    async def add(self, role: Role) -> Role:
        self.session.add(role)
        await self.session.flush()
        return role

    async def count_users(self, role_id: int) -> int:
        return int(
            (
                await self.session.scalar(
                    select(func.count(User.user_id)).where(User.role_id == role_id)
                )
            )
            or 0
        )

    async def delete(self, role: Role) -> None:
        await self.session.delete(role)
        await self.session.flush()


class PermissionRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, permission_id: int) -> Permission | None:
        return await self.session.get(Permission, permission_id)

    async def get_by_name(self, name: str) -> Permission | None:
        return await self.session.scalar(select(Permission).where(Permission.name == name))

    async def get_many(self, permission_ids: list[int]) -> list[Permission]:
        if not permission_ids:
            return []
        return list(
            (
                await self.session.scalars(
                    select(Permission).where(Permission.permission_id.in_(permission_ids))
                )
            ).all()
        )

    async def list(
        self,
        *,
        offset: int,
        limit: int,
        search: str | None,
    ) -> tuple[list[Permission], int]:
        filters = []
        if search:
            filters.append(func.lower(Permission.name).like(f"%{search.casefold()}%"))
        permissions = list(
            (
                await self.session.scalars(
                    select(Permission)
                    .where(*filters)
                    .order_by(Permission.permission_id)
                    .offset(offset)
                    .limit(limit)
                )
            ).all()
        )
        total = int(
            (
                await self.session.scalar(
                    select(func.count(Permission.permission_id)).where(*filters)
                )
            )
            or 0
        )
        return permissions, total

    async def add(self, permission: Permission) -> Permission:
        self.session.add(permission)
        await self.session.flush()
        return permission

    async def delete(self, permission: Permission) -> None:
        await self.session.delete(permission)
        await self.session.flush()

    async def replace_role_permissions(
        self,
        role_id: int,
        permissions: list[Permission],
    ) -> None:
        await self.session.execute(
            delete(PermissionMatrix).where(PermissionMatrix.role_id == role_id)
        )
        self.session.add_all(
            PermissionMatrix(role_id=role_id, permission_id=permission.permission_id)
            for permission in permissions
        )
        await self.session.flush()
