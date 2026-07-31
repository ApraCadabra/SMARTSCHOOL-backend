from pydantic import BaseModel, Field


class DashboardCounts(BaseModel):
	students: int = Field(ge=0)
	teachers: int = Field(ge=0)
	classes: int = Field(ge=0)
	pending_homework: int = Field(ge=0)
	absences_today: int = Field(ge=0)


class DashboardGradeDistributionItem(BaseModel):
	label: str = Field(min_length=1)
	count: int = Field(ge=0)


class DashboardSummary(BaseModel):
	counts: DashboardCounts
	alerts: list[str]
	grade_distribution: list[DashboardGradeDistributionItem]
