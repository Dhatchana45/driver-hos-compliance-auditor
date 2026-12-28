
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


ExecutionStatus = Literal["RUNNING", "SUCCEEDED", "FAILED"]


class AuditScheduleExecutionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    schedule_id: int
    audit_id: int | None
    attempt_number: int
    status: ExecutionStatus
    started_at: datetime
    scheduled_for: datetime
    completed_at: datetime | None
    error_message: str | None
    created_at: datetime


class AuditScheduleExecutionListResponse(BaseModel):
    total_records: int
    page: int
    page_size: int
    total_pages: int
    returned_count: int
    has_next: bool
    has_previous: bool
    data: list[AuditScheduleExecutionResponse]
