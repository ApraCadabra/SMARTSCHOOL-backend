"""Append-only audit-log persistence operations."""

from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


class AuditLogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(
        self,
        *,
        action: str,
        user_id: int | None = None,
        table_name: str | None = None,
        foreign_key_id: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> AuditLog:
        audit_log = AuditLog(
            action=action,
            user_id=user_id,
            table_name=table_name,
            foreign_key_id=foreign_key_id,
            details=details,
        )
        self.session.add(audit_log)
        await self.session.flush()
        return audit_log

    async def list_by_action(self, action: str) -> list[AuditLog]:
        return list(
            (
                await self.session.scalars(
                    select(AuditLog)
                    .where(AuditLog.action == action)
                    .order_by(AuditLog.audit_log_id)
                )
            ).all()
        )
