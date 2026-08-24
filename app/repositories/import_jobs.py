"""Persistence operations for validated student-import jobs."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.import_job import ImportJob


class ImportJobRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add(self, job: ImportJob) -> ImportJob:
        self.session.add(job)
        await self.session.flush()
        return job

    async def get(self, job_id: str, *, for_update: bool = False) -> ImportJob | None:
        statement = select(ImportJob).where(ImportJob.job_id == job_id)
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)
