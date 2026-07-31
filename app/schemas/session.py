from datetime import time
from pydantic import BaseModel, Field

class Session(BaseModel):
    session_id: int = Field(gt=0)
    day_id: int = Field(gt=0)
    from_time: time
    to_time: time

class SessionCreateRequest(BaseModel):
    day_id: int = Field(gt=0)
    from_time: time
    to_time: time

class SessionUpdateRequest(BaseModel):
    day_id: int | None = Field(default=None, gt=0)
    from_time: time | None = Field(default=None)
    to_time: time | None = Field(default=None)