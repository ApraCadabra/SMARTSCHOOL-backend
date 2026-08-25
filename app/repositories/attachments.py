"""Attachment metadata persistence queries."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.attachment import Attachment


class AttachmentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, attachment_id: int, *, for_update: bool = False) -> Attachment | None:
        statement = select(Attachment).where(Attachment.attachment_id == attachment_id)
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list(self, *, table_name: str | None, foreign_key_id: int | None) -> list[Attachment]:
        filters = []
        if table_name is not None:
            filters.append(Attachment.table_name == table_name)
        if foreign_key_id is not None:
            filters.append(Attachment.foreign_key_id == foreign_key_id)
        return list(
            (
                await self.session.scalars(
                    select(Attachment)
                    .where(*filters)
                    .order_by(Attachment.created_at.desc(), Attachment.attachment_id.desc())
                )
            ).all()
        )

    async def add(self, attachment: Attachment) -> Attachment:
        self.session.add(attachment)
        await self.session.flush()
        return attachment

    async def delete(self, attachment: Attachment) -> None:
        await self.session.delete(attachment)
        await self.session.flush()
