"""Authentication and server-side session business rules."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AuthenticationError, TooManyRequestsError
from app.core.rate_limit import LoginRateLimiter
from app.core.security import (
    create_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.models.user import AuthSession, User
from app.repositories.audit_logs import AuditLogRepository
from app.repositories.auth_sessions import AuthSessionRepository
from app.repositories.users import UserRepository
from app.schemas.auth import AuthTokenResponse, MeResponse


@dataclass(frozen=True, slots=True)
class Principal:
    user: User
    auth_session: AuthSession
    permissions: frozenset[str]
    role_name: str


def normalize_email(email: str) -> str:
    return email.strip().casefold()


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


class AuthService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings,
        rate_limiter: LoginRateLimiter,
    ) -> None:
        self.session = session
        self.settings = settings
        self.rate_limiter = rate_limiter
        self.users = UserRepository(session)
        self.auth_sessions = AuthSessionRepository(session)
        self.audit_logs = AuditLogRepository(session)

    async def login(
        self,
        *,
        email: str,
        password: str,
        client_address: str,
    ) -> AuthTokenResponse:
        normalized_email = normalize_email(email)
        rate_key = f"{normalized_email}:{client_address}"
        try:
            await self.rate_limiter.check_allowed(rate_key)
        except TooManyRequestsError:
            await self.audit_logs.add(
                action="LOGIN_RATE_LIMITED",
                details={"email": normalized_email, "client_address": client_address},
            )
            await self.session.commit()
            raise

        user = await self.users.get_by_email(normalized_email)
        authenticated = False
        if user is not None:
            try:
                authenticated = verify_password(password, user.password_hash)
            except Exception:  # A malformed stored hash must not disclose account state.
                authenticated = False

        if user is None or not authenticated:
            await self.rate_limiter.record_failure(rate_key)
            await self.audit_logs.add(
                action="LOGIN_FAILED",
                details={"email": normalized_email, "client_address": client_address},
            )
            # The request raises, so persist this append-only security event explicitly.
            await self.session.commit()
            raise AuthenticationError(
                "Invalid email or password",
                code="INVALID_CREDENTIALS",
            )

        await self.rate_limiter.clear(rate_key)
        now = datetime.now(UTC)
        refresh_token = generate_refresh_token()
        auth_session = AuthSession(
            session_id=str(uuid4()),
            user_id=user.user_id,
            refresh_token_hash=hash_refresh_token(refresh_token),
            created_at=now,
            last_activity_at=now,
            expires_at=now + timedelta(days=self.settings.refresh_token_expire_days),
        )
        await self.auth_sessions.add(auth_session)
        await self.audit_logs.add(
            action="LOGIN_SUCCEEDED",
            user_id=user.user_id,
            table_name="users",
            foreign_key_id=user.user_id,
        )
        return self._token_response(user, auth_session.session_id, refresh_token)

    async def refresh(self, refresh_token: str) -> AuthTokenResponse:
        auth_session = await self.auth_sessions.get_by_refresh_hash(
            hash_refresh_token(refresh_token),
            for_update=True,
        )
        if auth_session is None:
            raise AuthenticationError("Invalid refresh token", code="INVALID_REFRESH_TOKEN")

        now = datetime.now(UTC)
        self._validate_session(auth_session, now)
        if auth_session.user.deleted_at is not None:
            raise AuthenticationError("Invalid refresh token", code="INVALID_REFRESH_TOKEN")

        rotated_token = generate_refresh_token()
        auth_session.refresh_token_hash = hash_refresh_token(rotated_token)
        auth_session.last_activity_at = now
        await self.session.flush()
        return self._token_response(
            auth_session.user,
            auth_session.session_id,
            rotated_token,
        )

    async def authenticate_access(
        self,
        *,
        subject: str,
        session_id: str,
        token_type: str | None,
    ) -> Principal:
        if token_type != "access":
            raise AuthenticationError("Could not validate credentials")
        try:
            user_id = int(subject)
        except ValueError as exc:
            raise AuthenticationError("Could not validate credentials") from exc
        auth_session = await self.auth_sessions.get(session_id)
        if auth_session is None or auth_session.user_id != user_id:
            raise AuthenticationError("Could not validate credentials")

        now = datetime.now(UTC)
        self._validate_session(auth_session, now)
        if auth_session.user.deleted_at is not None:
            raise AuthenticationError("Could not validate credentials")

        auth_session.last_activity_at = now
        permissions = frozenset(
            permission.name for permission in auth_session.user.role.permissions
        )
        return Principal(
            user=auth_session.user,
            auth_session=auth_session,
            permissions=permissions,
            role_name=auth_session.user.role.name,
        )

    async def logout(self, principal: Principal) -> None:
        if principal.auth_session.revoked_at is None:
            principal.auth_session.revoked_at = datetime.now(UTC)
        await self.audit_logs.add(
            action="LOGOUT",
            user_id=principal.user.user_id,
            table_name="users",
            foreign_key_id=principal.user.user_id,
        )

    async def change_password(
        self,
        principal: Principal,
        *,
        current_password: str,
        new_password: str,
    ) -> None:
        if not verify_password(current_password, principal.user.password_hash):
            raise AuthenticationError(
                "Current password is incorrect",
                code="INVALID_CURRENT_PASSWORD",
            )
        principal.user.password_hash = hash_password(new_password)
        now = datetime.now(UTC)
        await self.auth_sessions.revoke_all_for_user(principal.user.user_id, now)
        await self.audit_logs.add(
            action="PASSWORD_CHANGED",
            user_id=principal.user.user_id,
            table_name="users",
            foreign_key_id=principal.user.user_id,
        )

    @staticmethod
    def me(principal: Principal) -> MeResponse:
        return MeResponse(
            user=principal.user,
            role=principal.user.role,
            permissions=sorted(principal.permissions),
        )

    def _validate_session(self, auth_session: AuthSession, now: datetime) -> None:
        if auth_session.revoked_at is not None:
            raise AuthenticationError("Session has been revoked", code="SESSION_REVOKED")
        if as_utc(auth_session.expires_at) <= now:
            raise AuthenticationError("Session has expired", code="SESSION_EXPIRED")
        idle_deadline = as_utc(auth_session.last_activity_at) + timedelta(
            minutes=self.settings.session_inactivity_minutes
        )
        if idle_deadline <= now:
            raise AuthenticationError(
                "Session expired due to inactivity",
                code="SESSION_INACTIVE",
            )

    def _token_response(
        self,
        user: User,
        session_id: str,
        refresh_token: str,
    ) -> AuthTokenResponse:
        expires_in_seconds = self.settings.access_token_expire_minutes * 60
        access_token = create_access_token(
            user.user_id,
            additional_claims={"typ": "access", "sid": session_id},
        )
        return AuthTokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="Bearer",
            expires_in_seconds=expires_in_seconds,
            user=user,
        )
