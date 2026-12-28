from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


NotificationType = Literal[
    "SCHEDULED_AUDIT_SUCCEEDED",
    "SCHEDULED_AUDIT_FAILED",
    "AUDIT_VIOLATION_DETECTED",
    "AUDIT_DUE_SOON",
]

NotificationSeverity = Literal["INFO", "WARNING", "ERROR", "CRITICAL"]


class NotificationCreate(BaseModel):
    notification_type: NotificationType
    severity: NotificationSeverity = "INFO"
    title: str = Field(min_length=1, max_length=255)
    message: str = Field(min_length=1)
    driver_id: int | None = None
    audit_id: int | None = None
    schedule_id: int | None = None


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    notification_type: NotificationType
    severity: NotificationSeverity
    title: str
    message: str
    driver_id: int | None
    audit_id: int | None
    schedule_id: int | None
    is_read: bool
    read_at: datetime | None
    created_at: datetime


class NotificationListResponse(BaseModel):
    total_records: int
    page: int
    page_size: int
    total_pages: int
    returned_count: int
    has_next: bool
    has_previous: bool
    data: list[NotificationResponse]
