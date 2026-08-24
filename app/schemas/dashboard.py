from pydantic import BaseModel, Field


class DashboardSummary(BaseModel):
    students: int | None = Field(default=None, ge=0)
    teachers: int | None = Field(default=None, ge=0)
    classes: int | None = Field(default=None, ge=0)
    absent_today: int | None = Field(default=None, ge=0)
    late_today: int | None = Field(default=None, ge=0)
