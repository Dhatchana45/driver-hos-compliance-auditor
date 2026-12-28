
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


ScheduleFrequency = Literal["DAILY", "WEEKLY", "MONTHLY"]


class AuditScheduleCreate(BaseModel):
    driver_id: int = Field(gt=0)
    schedule_name: str = Field(min_length=2, max_length=150)
    frequency: ScheduleFrequency
    start_at: datetime
    end_at: datetime | None = None
    notes: str | None = None

    @field_validator("schedule_name")
    @classmethod
    def validate_schedule_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Schedule name cannot be empty.")
        return value

    @model_validator(mode="after")
    def validate_schedule_dates(self):
        if self.end_at is not None and self.end_at < self.start_at:
            raise ValueError("End date cannot be earlier than start date.")
        return self


class AuditScheduleUpdate(BaseModel):
    schedule_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )
    frequency: ScheduleFrequency | None = None
    start_at: datetime | None = None
    end_at: datetime | None = None
    notes: str | None = None

    @field_validator("schedule_name")
    @classmethod
    def validate_schedule_name(cls, value):
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Schedule name cannot be empty.")
        return value


class AuditScheduleStatusUpdate(BaseModel):
    is_active: bool


class AuditScheduleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    driver_id: int
    schedule_name: str
    frequency: str
    start_at: datetime
    end_at: datetime | None
    next_due_at: datetime
    last_run_at: datetime | None
    last_completed_at: datetime | None
    is_active: bool
    notes: str | None
    created_at: datetime
    updated_at: datetime


class AuditScheduleListResponse(BaseModel):
    total_records: int
    page: int
    page_size: int
    total_pages: int
    returned_count: int
    has_next: bool
    has_previous: bool
    data: list[AuditScheduleResponse]
