"""Role and permission business rules."""

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.rbac import Permission, Role
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.rbac import PermissionRepository, RoleRepository
from app.schemas.page import PagedPermissions, PagedRoles
from app.services.auth import Principal
from app.services.pagination import pagination_meta


class RBACService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.roles = RoleRepository(session)
        self.permissions = PermissionRepository(session)
        self.audit_logs = AuditLogRepository(session)

    async def list_roles(self, *, page: int, page_size: int) -> PagedRoles:
        roles, total = await self.roles.list(
            offset=(page - 1) * page_size,
            limit=page_size,
        )
        return PagedRoles(
            items=roles,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_role(self, role_id: int) -> Role:
        role = await self.roles.get(role_id)
        if role is None:
            raise NotFoundError("Role not found", code="ROLE_NOT_FOUND")
        return role

    async def create_role(self, name: str, color: str, actor: Principal) -> Role:
        if await self.roles.get_by_name(name) is not None:
            raise ConflictError("Role name already exists", code="ROLE_NAME_CONFLICT")
        role = Role(name=name, color=color)
        try:
            await self.roles.add(role)
        except IntegrityError as exc:
            raise ConflictError("Role name already exists", code="ROLE_NAME_CONFLICT") from exc
        await self._audit_security("ROLE_CREATED", actor, "roles", role.role_id)
        return role

    async def update_role(
        self, role_id: int, name: str | None, color: str | None, actor: Principal
    ) -> Role:
        role = await self.get_role(role_id)
        if name is not None and name != role.name and self._is_required_role(role):
            raise ConflictError(
                "Built-in role names cannot be changed",
                code="ROLE_PROTECTED",
            )
        if name is not None:
            duplicate = await self.roles.get_by_name(name)
            if duplicate is not None and duplicate.role_id != role.role_id:
                raise ConflictError("Role name already exists", code="ROLE_NAME_CONFLICT")
        old_name = role.name
        old_color = role.color
        if name is not None:
            role.name = name
        if color is not None:
            role.color = color
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Role name already exists",
                code="ROLE_NAME_CONFLICT",
            ) from exc
        await self._audit_security(
            "ROLE_UPDATED",
            actor,
            "roles",
            role.role_id,
            {
                "old_name": old_name,
                "new_name": role.name,
                "old_color": old_color,
                "new_color": role.color,
            },
        )
        return role

    async def delete_role(self, role_id: int, actor: Principal) -> None:
        role = await self.get_role(role_id)
        if await self.roles.count_users(role_id):
            raise ConflictError("Role is assigned to users", code="ROLE_IN_USE")
        if self._is_required_role(role):
            raise ConflictError("Built-in roles cannot be deleted", code="ROLE_PROTECTED")
        await self.roles.delete(role)
        await self._audit_security("ROLE_DELETED", actor, "roles", role_id)

    async def list_permissions(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None,
    ) -> PagedPermissions:
        permissions, total = await self.permissions.list(
            offset=(page - 1) * page_size,
            limit=page_size,
            search=search,
        )
        return PagedPermissions(
            items=permissions,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get_permission(self, permission_id: int) -> Permission:
        permission = await self.permissions.get(permission_id)
        if permission is None:
            raise NotFoundError("Permission not found", code="PERMISSION_NOT_FOUND")
        return permission

    async def create_permission(self, name: str, actor: Principal) -> Permission:
        if await self.permissions.get_by_name(name) is not None:
            raise ConflictError(
                "Permission name already exists",
                code="PERMISSION_NAME_CONFLICT",
            )
        permission = Permission(name=name)
        try:
            await self.permissions.add(permission)
        except IntegrityError as exc:
            raise ConflictError(
                "Permission name already exists",
                code="PERMISSION_NAME_CONFLICT",
            ) from exc
        await self._audit_security(
            "PERMISSION_CREATED",
            actor,
            "permissions",
            permission.permission_id,
        )
        return permission

    async def update_permission(
        self,
        permission_id: int,
        name: str,
        actor: Principal,
    ) -> Permission:
        permission = await self.get_permission(permission_id)
        duplicate = await self.permissions.get_by_name(name)
        if duplicate is not None and duplicate.permission_id != permission.permission_id:
            raise ConflictError(
                "Permission name already exists",
                code="PERMISSION_NAME_CONFLICT",
            )
        old_name = permission.name
        permission.name = name
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError(
                "Permission name already exists",
                code="PERMISSION_NAME_CONFLICT",
            ) from exc
        await self._audit_security(
            "PERMISSION_UPDATED",
            actor,
            "permissions",
            permission.permission_id,
            {"old_name": old_name, "new_name": name},
        )
        return permission

    async def delete_permission(self, permission_id: int, actor: Principal) -> None:
        permission = await self.get_permission(permission_id)
        await self.permissions.delete(permission)
        await self._audit_security(
            "PERMISSION_DELETED",
            actor,
            "permissions",
            permission_id,
        )

    async def get_role_permissions(self, role_id: int) -> list[Permission]:
        role = await self.get_role(role_id)
        return sorted(role.permissions, key=lambda permission: permission.permission_id)

    async def replace_role_permissions(
        self,
        role_id: int,
        permission_ids: list[int],
        actor: Principal,
    ) -> list[Permission]:
        role = await self.roles.get(role_id, for_update=True)
        if role is None:
            raise NotFoundError("Role not found", code="ROLE_NOT_FOUND")
        if role.role_id == actor.user.role_id:
            raise ForbiddenError(
                "Users cannot change permissions for their own role",
                code="OWN_ROLE_PERMISSIONS_FORBIDDEN",
            )
        permissions = await self.permissions.get_many(permission_ids)
        if len(permissions) != len(permission_ids):
            raise NotFoundError(
                "One or more permissions were not found",
                code="PERMISSION_NOT_FOUND",
            )
        await self.permissions.replace_role_permissions(role_id, permissions)
        await self._audit_security(
            "PERMISSIONS_CHANGED",
            actor,
            "roles",
            role_id,
            {"permission_ids": sorted(permission_ids)},
        )
        return sorted(permissions, key=lambda permission: permission.permission_id)

    def _is_required_role(self, role: Role) -> bool:
        return role.name.casefold() in {
            role_name.casefold() for role_name in self.settings.required_role_names
        }

    async def _audit_security(
        self,
        action: str,
        actor: Principal,
        table_name: str,
        foreign_key_id: int,
        details: dict[str, object] | None = None,
    ) -> None:
        await self.audit_logs.add(
            action=action,
            user_id=actor.user.user_id,
            table_name=table_name,
            foreign_key_id=foreign_key_id,
            details=details,
        )
