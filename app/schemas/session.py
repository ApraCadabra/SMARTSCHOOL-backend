from datetime import time

from pydantic import BaseModel, model_validator

from app.schemas.common import AtLeastOneFieldModel, ORMModel, PositiveId


class Session(ORMModel):
    session_id: PositiveId
    day_id: PositiveId
    start_time: time
    end_time: time


class SessionCreateRequest(BaseModel):
    day_id: PositiveId
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def validate_time_order(self) -> "SessionCreateRequest":
        if self.start_time >= self.end_time:
            raise ValueError("start_time must be before end_time")
        return self


class SessionUpdateRequest(AtLeastOneFieldModel):
    day_id: PositiveId | None = None
    start_time: time | None = None
    end_time: time | None = None

    @model_validator(mode="after")
    def reject_null_for_non_nullable_fields(self) -> "SessionUpdateRequest":
        for field_name in ("day_id", "start_time", "end_time"):
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"{field_name} may not be null")
        return self

    @model_validator(mode="after")
    def validate_time_order_when_complete(self) -> "SessionUpdateRequest":
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.start_time >= self.end_time
        ):
            raise ValueError("start_time must be before end_time")
        return self
