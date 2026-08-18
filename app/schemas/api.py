from pydantic import BaseModel, Field
from datetime import datetime


class ApiMeta(BaseModel):
    request_id: str = Field(description="Unique identifier for the request")
    timestamp: datetime = Field(description="Timestamp of the request")