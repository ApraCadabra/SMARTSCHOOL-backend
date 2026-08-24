"""One-time initial administrator bootstrap workflow."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import PERMISSION_CATALOG
from app.core.exceptions import ConflictError
from app.core.security import hash_password
from app.models.rbac import Permission, Role
from app.models.user import User
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.rbac import PermissionRepository, RoleRepository
from app.repositories.users import UserRepository
from app.services.auth import normalize_email


class BootstrapService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)
        self.roles = RoleRepository(session)
        self.permissions = PermissionRepository(session)
        self.audit_logs = AuditLogRepository(session)

    async def create_initial_admin(
        self,
        *,
        email: str,
        name: str,
        password: str,
    ) -> User:
        existing_users, _ = await self.users.list(
            offset=0,
            limit=1,
            search=None,
            include_deleted=True,
        )
        if existing_users:
            raise ConflictError(
                "Initial administrator bootstrap is disabled after the first user exists"
            )

        admin_role = await self.roles.get_by_name("Admin")
        if admin_role is None:
            admin_role = await self.roles.add(Role(name="Admin"))

        permissions: list[Permission] = []
        for permission_name in PERMISSION_CATALOG:
            permission = await self.permissions.get_by_name(permission_name)
            if permission is None:
                permission = await self.permissions.add(Permission(name=permission_name))
            permissions.append(permission)
        await self.permissions.replace_role_permissions(admin_role.role_id, permissions)

        admin = await self.users.add(
            User(
                role_id=admin_role.role_id,
                email=normalize_email(email),
                password_hash=hash_password(password),
                name=name,
            )
        )
        await self.audit_logs.add(
            action="INITIAL_ADMIN_CREATED",
            user_id=admin.user_id,
            table_name="users",
            foreign_key_id=admin.user_id,
        )
        return admin
