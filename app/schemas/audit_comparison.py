from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.audit import AuditStatus


RuleStatus = Literal[
    "COMPLIANT",
    "VIOLATION",
    "INDETERMINATE",
]


class RuleComparisonResponse(BaseModel):
    rule_code: str
    audit_1_status: RuleStatus | None
    audit_2_status: RuleStatus | None
    status_changed: bool


class ComparedViolationResponse(BaseModel):
    rule_code: str
    title: str
    occurred_at: datetime
    limit_seconds: int
    observed_seconds: int
    description: str


class AuditComparisonResponse(BaseModel):
    driver_id: int
    driver_code: str

    audit_1_id: int
    audit_2_id: int

    audit_1_ended_at: datetime
    audit_2_ended_at: datetime

    audit_1_status: AuditStatus
    audit_2_status: AuditStatus
    overall_status_changed: bool

    audit_1_total_violations: int
    audit_2_total_violations: int
    violation_count_change: int

    audit_1_coverage_status: str
    audit_2_coverage_status: str

    audit_1_coverage_verified: bool
    audit_2_coverage_verified: bool

    audit_1_history_complete: bool
    audit_2_history_complete: bool

    rule_comparisons: list[RuleComparisonResponse] = Field(
        default_factory=list
    )

    new_violations: list[ComparedViolationResponse] = Field(
        default_factory=list
    )

    resolved_violations: list[ComparedViolationResponse] = Field(
        default_factory=list
    )

    audit_1_warnings: list[str] = Field(default_factory=list)
    audit_2_warnings: list[str] = Field(default_factory=list)
