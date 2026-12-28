
from collections import defaultdict
from datetime import timezone

from app.services.audit_summary_service import (
    build_audit_risk_summary,
)


def build_driver_audit_analytics(driver, audits) -> dict:
    total_audits = len(audits)

    compliant_audits = 0
    violation_audits = 0
    indeterminate_audits = 0

    total_violations = 0

    verified_coverage_audits = 0
    unverified_coverage_audits = 0

    low_risk_audits = 0
    high_risk_audits = 0
    indeterminate_risk_audits = 0

    monthly_data = defaultdict(
        lambda: {
            "total_audits": 0,
            "compliant_audits": 0,
            "violation_audits": 0,
            "indeterminate_audits": 0,
        }
    )

    audit_dates = []

    for audit in audits:
        if audit.overall_status == "COMPLIANT":
            compliant_audits += 1
        elif audit.overall_status == "VIOLATION":
            violation_audits += 1
        elif audit.overall_status == "INDETERMINATE":
            indeterminate_audits += 1

        total_violations += audit.total_violations

        if audit.coverage_verified:
            verified_coverage_audits += 1
        else:
            unverified_coverage_audits += 1

        summary = build_audit_risk_summary(audit)

        if summary["risk_classification"] == "LOW":
            low_risk_audits += 1
        elif summary["risk_classification"] == "HIGH":
            high_risk_audits += 1
        else:
            indeterminate_risk_audits += 1

        ended_at = audit.audit_ended_at

        if ended_at.tzinfo is None:
            ended_at = ended_at.replace(tzinfo=timezone.utc)

        ended_at_utc = ended_at.astimezone(timezone.utc)
        audit_dates.append(ended_at_utc)

        month = ended_at_utc.strftime("%Y-%m")

        monthly = monthly_data[month]
        monthly["total_audits"] += 1

        if audit.overall_status == "COMPLIANT":
            monthly["compliant_audits"] += 1
        elif audit.overall_status == "VIOLATION":
            monthly["violation_audits"] += 1
        elif audit.overall_status == "INDETERMINATE":
            monthly["indeterminate_audits"] += 1

    audit_trend = [
        {
            "month": month,
            **monthly_data[month],
        }
        for month in sorted(monthly_data)
    ]

    average_violations_per_audit = (
        round(total_violations / total_audits, 2)
        if total_audits > 0
        else 0.0
    )

    return {
        "driver_id": driver.id,
        "driver_code": driver.driver_code,
        "driver_name": driver.full_name,
        "carrier_name": driver.carrier_name,
        "cycle_type": driver.cycle_type,
        "total_audits": total_audits,
        "compliant_audits": compliant_audits,
        "violation_audits": violation_audits,
        "indeterminate_audits": indeterminate_audits,
        "total_violations": total_violations,
        "average_violations_per_audit": average_violations_per_audit,
        "verified_coverage_audits": verified_coverage_audits,
        "unverified_coverage_audits": unverified_coverage_audits,
        "low_risk_audits": low_risk_audits,
        "high_risk_audits": high_risk_audits,
        "indeterminate_risk_audits": indeterminate_risk_audits,
        "first_audit_at": min(audit_dates) if audit_dates else None,
        "latest_audit_at": max(audit_dates) if audit_dates else None,
        "audit_trend": audit_trend,
    }
