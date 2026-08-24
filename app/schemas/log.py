from datetime import datetime
from typing import Any

from pydantic import Field

from app.schemas.common import ORMModel, PositiveId


class AuditLog(ORMModel):
    audit_log_id: PositiveId
    user_id: PositiveId | None = None
    action: str = Field(max_length=100)
    table_name: str | None = Field(default=None, max_length=100)
    foreign_key_id: PositiveId | None = None
    details: dict[str, Any] | None = None
    created_at: datetime
