from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class Notification(BaseModel):
	notification_id: int = Field(gt=0)
	user_id: int = Field(gt=0)
	title: str = Field(min_length=1)
	body: str = Field(min_length=1)
	language: Literal["arabic", "english"] = Field(default="arabic")
	read_at: datetime | None = None
	created_at: datetime

class TestPushRequest(BaseModel):
  user_id: int = Field(gt=0)
  title: str = Field(min_length=1)
  body: str = Field(min_length=1)
  language: Literal["arabic", "english"] = Field(default="arabic")