from pydantic import BaseModel, Field
from datetime import datetime

class JobAcceptedResponse(BaseModel):
    job_id: int = Field(gt=0)
    status: str = Field(max_length=50)

class JobStatus(BaseModel):
    job_id: int = Field(gt=0)
    status: str = Field(max_length=50)
    progress_percentage: float = Field(ge=0, le=100)
    started_at: datetime | None = Field(default=None)
    finished_at: datetime | None = Field(default=None)
    summary: str | None = Field(default=None, max_length=500)
    #Need to edit after adding ErrorResponce
    error: None | str = Field(default=None)