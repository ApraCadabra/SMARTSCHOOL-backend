"""User lifecycle business rules."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.security import hash_password
from app.models.user import User
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.auth_sessions import AuthSessionRepository
from app.repositories.people import PeopleRepository
from app.repositories.rbac import RoleRepository
from app.repositories.users import UserRepository
from app.schemas.page import PagedUsers
from app.schemas.user import UserCreateRequest, UserUpdateRequest
from app.services.auth import Principal, normalize_email
from app.services.pagination import pagination_meta


class UserService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.users = UserRepository(session)
        self.roles = RoleRepository(session)
        self.people = PeopleRepository(session)
        self.auth_sessions = AuthSessionRepository(session)
        self.audit_logs = AuditLogRepository(session)

    async def list(
        self,
        principal: Principal,
        *,
        page: int,
        page_size: int,
        search: str | None,
        include_deleted: bool,
    ) -> PagedUsers:
        self._require_admin_for_deleted(principal, include_deleted)
        users, total = await self.users.list(
            offset=(page - 1) * page_size,
            limit=page_size,
            search=search,
            include_deleted=include_deleted,
        )
        return PagedUsers(
            items=users,
            meta=pagination_meta(page=page, page_size=page_size, total_items=total),
        )

    async def get(
        self,
        principal: Principal,
        user_id: int,
        *,
        include_deleted: bool,
    ) -> User:
        self._require_admin_for_deleted(principal, include_deleted)
        user = await self.users.get(user_id, include_deleted=include_deleted)
        if user is None:
            raise NotFoundError("User not found", code="USER_NOT_FOUND")
        return user

    async def create(self, data: UserCreateRequest, actor: Principal) -> User:
        role = await self.roles.get(data.role_id)
        if role is None:
            raise NotFoundError("Role not found", code="ROLE_NOT_FOUND")
        email = normalize_email(str(data.email))
        if await self.users.active_email_exists(email):
            raise ConflictError("Email is already in use", code="EMAIL_CONFLICT")
        user = User(
            role_id=data.role_id,
            email=email,
            password_hash=hash_password(data.password),
            phone_number=data.phone_number,
            name=data.name,
        )
        try:
            await self.users.add(user)
        except IntegrityError as exc:
            raise ConflictError("Email is already in use", code="EMAIL_CONFLICT") from exc
        await self.audit_logs.add(
            action="USER_CREATED",
            user_id=actor.user.user_id,
            table_name="users",
            foreign_key_id=user.user_id,
            details={"role_id": user.role_id, "email": user.email},
        )
        return user

    async def update(
        self,
        user_id: int,
        data: UserUpdateRequest,
        actor: Principal,
    ) -> User:
        user = await self.users.get(user_id, for_update=True)
        if user is None:
            raise NotFoundError("User not found", code="USER_NOT_FOUND")
        changed: dict[str, object] = {}
        if "role_id" in data.model_fields_set and data.role_id != user.role_id:
            role = await self.roles.get(data.role_id) if data.role_id is not None else None
            if role is None:
                raise NotFoundError("Role not found", code="ROLE_NOT_FOUND")
            await self._ensure_profile_role_consistency(user.user_id, role.name)
            changed["role_id"] = {"old": user.role_id, "new": data.role_id}
            user.role_id = data.role_id
            user.role = role
        if "email" in data.model_fields_set and data.email is not None:
            email = normalize_email(str(data.email))
            if await self.users.active_email_exists(email, exclude_id=user.user_id):
                raise ConflictError("Email is already in use", code="EMAIL_CONFLICT")
            if email != user.email:
                changed["email"] = {"old": user.email, "new": email}
                user.email = email
        for field_name in ("phone_number", "name"):
            if field_name in data.model_fields_set:
                new_value = getattr(data, field_name)
                old_value = getattr(user, field_name)
                if new_value != old_value:
                    changed[field_name] = {"old": old_value, "new": new_value}
                    setattr(user, field_name, new_value)
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError("User update conflicts with active data") from exc
        await self.audit_logs.add(
            action="ROLE_CHANGED" if "role_id" in changed else "USER_UPDATED",
            user_id=actor.user.user_id,
            table_name="users",
            foreign_key_id=user.user_id,
            details={"changes": changed},
        )
        return user

    async def soft_delete(self, user_id: int, actor: Principal) -> None:
        if user_id == actor.user.user_id:
            raise ForbiddenError(
                "Users cannot delete their own account",
                code="SELF_DELETION_FORBIDDEN",
            )
        user = await self.users.get(user_id, for_update=True)
        if user is None:
            raise NotFoundError("User not found", code="USER_NOT_FOUND")
        now = datetime.now(UTC)
        user.deleted_at = now
        user.deleted_by = actor.user.user_id
        await self.auth_sessions.revoke_all_for_user(user.user_id, now)
        await self.audit_logs.add(
            action="USER_SOFT_DELETED",
            user_id=actor.user.user_id,
            table_name="users",
            foreign_key_id=user.user_id,
        )

    async def restore(self, user_id: int, actor: Principal) -> User:
        user = await self.users.get(user_id, include_deleted=True, for_update=True)
        if user is None:
            raise NotFoundError("User not found", code="USER_NOT_FOUND")
        if user.deleted_at is None:
            raise ConflictError("User is already active", code="USER_ALREADY_ACTIVE")
        if await self.users.active_email_exists(user.email, exclude_id=user.user_id):
            raise ConflictError(
                "Email is used by another active user",
                code="EMAIL_CONFLICT",
            )
        if await self.roles.get(user.role_id) is None:
            raise ConflictError("User role no longer exists", code="ROLE_CONFLICT")
        user.deleted_at = None
        user.deleted_by = None
        try:
            await self.session.flush()
        except IntegrityError as exc:
            raise ConflictError("User cannot be restored", code="USER_RESTORE_CONFLICT") from exc
        await self.audit_logs.add(
            action="USER_RESTORED",
            user_id=actor.user.user_id,
            table_name="users",
            foreign_key_id=user.user_id,
        )
        return user

    @staticmethod
    def _require_admin_for_deleted(principal: Principal, include_deleted: bool) -> None:
        if include_deleted and principal.user.role.name != "Admin":
            raise ForbiddenError("Only administrators may include deleted users")

    async def _ensure_profile_role_consistency(self, user_id: int, role_name: str) -> None:
        teacher = await self.people.get_teacher_by_user(user_id, include_deleted=True)
        guardian = await self.people.get_guardian_by_user(user_id, include_deleted=True)
        normalized_role = role_name.casefold()
        if teacher is not None and normalized_role != self.settings.teacher_role_name.casefold():
            raise ConflictError(
                "A user with a Teacher profile must keep the Teacher role",
                code="PROFILE_ROLE_CONFLICT",
            )
        if guardian is not None and normalized_role != self.settings.guardian_role_name.casefold():
            raise ConflictError(
                "A user with a Guardian profile must keep the Guardian role",
                code="PROFILE_ROLE_CONFLICT",
            )
