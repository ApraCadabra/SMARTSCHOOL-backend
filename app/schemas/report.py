"""Report request schemas."""

from pydantic import BaseModel

from app.schemas.common import PositiveId, Semester


class ReportCardQuery(BaseModel):
    academic_year_id: PositiveId
    semester: Semester
