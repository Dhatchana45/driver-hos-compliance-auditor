
from datetime import datetime
from pydantic import BaseModel, Field


class AuditTrendItem(BaseModel):
    month: str
    total_audits: int
    compliant_audits: int
    violation_audits: int
    indeterminate_audits: int


class AuditAnalyticsResponse(BaseModel):
    driver_id: int
    driver_code: str
    driver_name: str
    carrier_name: str
    cycle_type: str

    total_audits: int
    compliant_audits: int
    violation_audits: int
    indeterminate_audits: int

    total_violations: int
    average_violations_per_audit: float

    verified_coverage_audits: int
    unverified_coverage_audits: int

    low_risk_audits: int
    high_risk_audits: int
    indeterminate_risk_audits: int

    first_audit_at: datetime | None
    latest_audit_at: datetime | None

    audit_trend: list[AuditTrendItem] = Field(default_factory=list)
