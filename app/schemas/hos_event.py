from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


DutyStatus = Literal[
    "OFF_DUTY",
    "SLEEPER_BERTH",
    "DRIVING",
    "ON_DUTY_NOT_DRIVING",
]


class HOSEventCreate(BaseModel):
    event_id: str = Field(min_length=1, max_length=100)
    event_time: datetime
    status: DutyStatus
    source: str = Field(default="API", max_length=50)

    @field_validator("event_time")
    @classmethod
    def validate_timezone(cls, value: datetime):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "event_time must include timezone information"
            )
        return value


class HOSEventBatchCreate(BaseModel):
    driver_id: int
    events: list[HOSEventCreate] = Field(min_length=1, max_length=1000)


class HOSEventResponse(BaseModel):
    id: int
    driver_id: int
    event_id: str
    event_time: datetime
    status: str
    source: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HOSEventBatchResponse(BaseModel):
    driver_id: int
    received: int
    inserted: int
    duplicates: int
