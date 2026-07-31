from datetime import datetime
from pydantic import BaseModel, Field


class LogEntry(BaseModel):
    log_id: int = Field(gt=0)
    level: str = Field(max_length=50)
    message: str = Field(max_length=255)
    source: str = Field(max_length=100)
    created_at: datetime