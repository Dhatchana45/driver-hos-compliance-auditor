from app.models.audit import Audit
from app.schemas.audit_investigation import (
    AuditInvestigationResponse,
)


DECISION_SUPPORT_NOTICE = (
    "This investigation is a decision-support result, "
    "not a certified ELD determination or proof of regulatory compliance."
)


def build_audit_investigation(
    audit: Audit,
) -> AuditInvestigationResponse:
    limitations = []

    if not audit.coverage_verified:
        limitations.append(
            "Evidence coverage has not been independently verified."
        )

    if not audit.history_complete:
        limitations.append(
            "Complete historical duty records have not been established."
        )

    if audit.coverage_status == "DECLARED_ONLY":
        limitations.append(
            "Coverage was declared but has not completed verification."
        )

    if not audit.audit_started_at:
        limitations.append(
            "The audit start timestamp is unavailable."
        )

    if audit.overall_status == "INDETERMINATE":
        limitations.append(
            "One or more HOS rules could not be conclusively evaluated."
        )

    if audit.coverage_verified and audit.history_complete:
        reliability = "VERIFIED"
    elif audit.coverage_verified or audit.history_complete:
        reliability = "PARTIALLY_VERIFIED"
    else:
        reliability = "UNVERIFIED"

    return AuditInvestigationResponse(
        outcome=audit.overall_status,
        evidence_reliability=reliability,
        coverage_verified=audit.coverage_verified,
        history_complete=audit.history_complete,
        verified_evidence_available=audit.coverage_verified,
        investigation_limitations=limitations,
        decision_support_notice=DECISION_SUPPORT_NOTICE,
    )
