"""Public notification API schemas."""

from datetime import datetime
from typing import Any

from pydantic import Field

from app.core.constants import NotificationType
from app.schemas.common import ORMModel, PositiveId


class Notification(ORMModel):
    notification_id: PositiveId
    recipient_user_id: PositiveId
    type: NotificationType
    payload: dict[str, Any]
    resource_type: str | None = Field(default=None, max_length=64)
    resource_id: PositiveId | None = None
    destination: str | None = Field(default=None, max_length=250)
    read_at: datetime | None = None
    created_at: datetime


class UnreadNotificationCount(ORMModel):
    count: int = Field(ge=0)


class MarkAllNotificationsReadResponse(ORMModel):
    updated_count: int = Field(ge=0)
