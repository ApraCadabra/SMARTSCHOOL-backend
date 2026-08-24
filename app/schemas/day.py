from enum import StrEnum

from pydantic import BaseModel

from app.schemas.common import ORMModel, PositiveId


class Weekday(StrEnum):
    SUNDAY = "SUNDAY"
    MONDAY = "MONDAY"
    TUESDAY = "TUESDAY"
    WEDNESDAY = "WEDNESDAY"
    THURSDAY = "THURSDAY"
    FRIDAY = "FRIDAY"
    SATURDAY = "SATURDAY"


class Day(ORMModel):
    day_id: PositiveId
    day: Weekday


class DayCreateRequest(BaseModel):
    day: Weekday


class DayUpdateRequest(BaseModel):
    day: Weekday
