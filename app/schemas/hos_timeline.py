from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


DutyStatus = Literal[
    "OFF_DUTY",
    "SLEEPER_BERTH",
    "DRIVING",
    "ON_DUTY_NOT_DRIVING",
]


class DutyInterval(BaseModel):
    start_time: datetime
    end_time: datetime
    status: DutyStatus
    duration_seconds: int

    model_config = ConfigDict(from_attributes=True)


class TimelineResponse(BaseModel):
    driver_id: int
    driver_code: str
    timezone: str
    as_of: datetime
    total_events: int
    total_intervals: int
    is_complete: bool
    data_quality_warnings: list[str] = []
    intervals: list[DutyInterval]