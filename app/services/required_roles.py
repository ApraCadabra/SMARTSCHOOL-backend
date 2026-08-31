"""Provision the immutable built-in roles during application startup."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models.rbac import Role
from app.repositories.rbac import RoleRepository


class RequiredRoleService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.roles = RoleRepository(session)
        self.settings = settings

    async def ensure_roles(self) -> None:
        """Create missing built-in roles without altering existing role assignments."""
        for role_name in self.settings.required_role_names:
            if await self.roles.get_by_name(role_name) is None:
                await self.roles.add(Role(name=role_name))
