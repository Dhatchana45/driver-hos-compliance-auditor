from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.audit import AuditStatus


RiskClassification = Literal[
    "LOW",
    "HIGH",
    "INDETERMINATE",
]


class AuditRiskSummaryResponse(BaseModel):
    audit_id: int
    driver_id: int
    driver_code: str

    overall_status: AuditStatus
    risk_classification: RiskClassification
    risk_explanation: str

    total_rules_evaluated: int
    compliant_rules: int
    violation_rules: int
    indeterminate_rules: int
    total_violations: int

    coverage_status: str
    coverage_verified: bool
    history_complete: bool

    evidence_gaps: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
