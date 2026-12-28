
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ViolationResponse(BaseModel):
    violation_id: int
    audit_id: int
    driver_id: int
    driver_code: str

    rule_code: str
    title: str
    occurred_at: datetime

    limit_seconds: int
    observed_seconds: int
    description: str

    audit_status: str
    audit_ended_at: datetime

    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ViolationListResponse(BaseModel):
    driver_id: int
    driver_code: str

    total_violations: int
    page: int
    page_size: int

    violations: list[ViolationResponse]


class ViolationDetailResponse(ViolationResponse):
    pass
