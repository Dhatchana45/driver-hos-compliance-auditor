from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.audit import AuditViolationResponse


AuditTimelineEventType = Literal[
    "AUDIT_STARTED",
    "AUDIT_COMPLETED",
    "VIOLATION_DETECTED",
    "RULE_EVALUATED",
]


class AuditTimelineEvent(BaseModel):
    event_id: str
    event_type: AuditTimelineEventType
    occurred_at: datetime
    audit_id: int

    audit_status: str | None = None

    rule_code: str | None = None
    rule_status: str | None = None

    violation: AuditViolationResponse | None = None

    coverage_status: str
    coverage_verified: bool
    history_complete: bool

    description: str


class AuditTimelineResponse(BaseModel):
    driver_id: int
    driver_code: str

    total_events: int
    page: int
    page_size: int
    total_pages: int

    returned_count: int
    has_next: bool
    has_previous: bool

    is_complete: bool = False
    data_quality_warnings: list[str] = Field(
        default_factory=list
    )

    events: list[AuditTimelineEvent]