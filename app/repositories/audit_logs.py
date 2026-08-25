"""Append-only audit-log persistence operations."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import func, select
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

    async def list(
        self,
        *,
        offset: int,
        limit: int,
        user_id: int | None,
        action: str | None,
        table_name: str | None,
        foreign_key_id: int | None,
        date_from: datetime | None,
        date_to: datetime | None,
    ) -> tuple[list[AuditLog], int]:
        filters = []
        if user_id is not None:
            filters.append(AuditLog.user_id == user_id)
        if action is not None:
            filters.append(AuditLog.action == action)
        if table_name is not None:
            filters.append(AuditLog.table_name == table_name)
        if foreign_key_id is not None:
            filters.append(AuditLog.foreign_key_id == foreign_key_id)
        if date_from is not None:
            filters.append(AuditLog.created_at >= date_from)
        if date_to is not None:
            filters.append(AuditLog.created_at <= date_to)
        statement = (
            select(AuditLog)
            .where(*filters)
            .order_by(AuditLog.created_at.desc(), AuditLog.audit_log_id.desc())
            .offset(offset)
            .limit(limit)
        )
        count = select(func.count(AuditLog.audit_log_id)).where(*filters)
        return (
            list((await self.session.scalars(statement)).all()),
            int((await self.session.scalar(count)) or 0),
        )

    async def get(self, audit_log_id: int) -> AuditLog | None:
        return await self.session.scalar(
            select(AuditLog).where(AuditLog.audit_log_id == audit_log_id)
        )
