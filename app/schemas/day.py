from pydantic import BaseModel

from app.core.constants import Weekday
from app.schemas.common import ORMModel, PositiveId


class Day(ORMModel):
    day_id: PositiveId
    day: Weekday


class DayCreateRequest(BaseModel):
    day: Weekday


class DayUpdateRequest(BaseModel):
    day: Weekday
