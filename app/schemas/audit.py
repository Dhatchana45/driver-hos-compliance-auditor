
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.audit_investigation import (
    AuditInvestigationResponse,
)


AuditStatus = Literal[
    "COMPLIANT",
    "VIOLATION",
    "INDETERMINATE",
]


class AuditViolationResponse(BaseModel):
    rule_code: str
    title: str
    occurred_at: datetime
    limit_seconds: int
    observed_seconds: int
    description: str


class RuleEvaluationResponse(BaseModel):
    rule_code: str
    status: AuditStatus
    violations: list[AuditViolationResponse] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class AuditResponse(BaseModel):
    audit_id: int
    driver_id: int
    driver_code: str

    audit_started_at: datetime | None
    audit_ended_at: datetime

    overall_status: AuditStatus
    total_rules_evaluated: int
    total_violations: int

    coverage_status: str
    coverage_verified: bool
    history_complete: bool

    rules: list[RuleEvaluationResponse]
    violations: list[AuditViolationResponse]
    warnings: list[str] = Field(default_factory=list)


class AuditHistoryItem(BaseModel):
    audit_id: int
    driver_id: int

    audit_started_at: datetime | None
    audit_ended_at: datetime

    overall_status: AuditStatus
    total_rules_evaluated: int
    total_violations: int

    coverage_status: str
    coverage_verified: bool
    history_complete: bool

    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AuditHistoryResponse(BaseModel):
    driver_id: int
    driver_code: str

    total_audits: int
    page: int
    page_size: int

    total_pages: int
    returned_count: int
    has_next: bool
    has_previous: bool

    audits: list[AuditHistoryItem]


class AuditDetailResponse(BaseModel):
    audit_id: int
    driver_id: int
    driver_code: str
    driver_name: str
    carrier_name: str
    cycle_type: str

    audit_started_at: datetime | None
    audit_ended_at: datetime
    created_at: datetime

    overall_status: AuditStatus
    total_rules_evaluated: int
    total_violations: int

    coverage_status: str
    coverage_verified: bool
    history_complete: bool

    rules: list[RuleEvaluationResponse]
    violations: list[AuditViolationResponse]
    warnings: list[str] = Field(default_factory=list)

    investigation: AuditInvestigationResponse


class RuleComparisonItem(BaseModel):
    rule_code: str

    audit_1_status: AuditStatus | None
    audit_2_status: AuditStatus | None

    status_changed: bool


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

    rule_comparisons: list[RuleComparisonItem]

    new_violations: list[AuditViolationResponse]
    resolved_violations: list[AuditViolationResponse]

    audit_1_warnings: list[str]
    audit_2_warnings: list[str]
