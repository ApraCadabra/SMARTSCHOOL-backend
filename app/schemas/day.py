from pydantic import BaseModel, Field


class Day(BaseModel):
    day_id: int = Field(gt=0)
    day: str = Field(max_length=50)

class DayCreateRequest(BaseModel):
    day: str = Field(max_length=50)

class DayUpdateRequest(BaseModel):
    day: str | None = Field(default=None, max_length=50)