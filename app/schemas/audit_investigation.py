from typing import Literal

from pydantic import BaseModel, Field


InvestigationOutcome = Literal[
    "COMPLIANT",
    "VIOLATION",
    "INDETERMINATE",
]

EvidenceReliability = Literal[
    "VERIFIED",
    "UNVERIFIED",
    "PARTIALLY_VERIFIED",
]


class AuditInvestigationResponse(BaseModel):
    outcome: InvestigationOutcome
    evidence_reliability: EvidenceReliability

    coverage_verified: bool
    history_complete: bool

    verified_evidence_available: bool
    investigation_limitations: list[str] = Field(
        default_factory=list
    )

    decision_support_notice: str
