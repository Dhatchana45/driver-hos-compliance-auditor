
from datetime import datetime, timezone


def analytics_export_records(analytics: dict) -> dict:
    """Prepare driver analytics data for CSV and Excel exports."""

    summary = [
        ["Driver ID", analytics["driver_id"]],
        ["Driver Code", analytics["driver_code"]],
        ["Driver Name", analytics["driver_name"]],
        ["Carrier Name", analytics["carrier_name"]],
        ["Cycle Type", analytics["cycle_type"]],
        ["Total Audits", analytics["total_audits"]],
        ["Compliant Audits", analytics["compliant_audits"]],
        ["Violation Audits", analytics["violation_audits"]],
        ["Indeterminate Audits", analytics["indeterminate_audits"]],
        ["Total Violations", analytics["total_violations"]],
        [
            "Average Violations Per Audit",
            analytics["average_violations_per_audit"],
        ],
        ["First Audit At", analytics.get("first_audit_at")],
        ["Latest Audit At", analytics.get("latest_audit_at")],
        [
            "Report Generated At",
            datetime.now(timezone.utc),
        ],
    ]

    risk = [
        ["Low Risk Audits", analytics["low_risk_audits"]],
        ["High Risk Audits", analytics["high_risk_audits"]],
        [
            "Indeterminate Risk Audits",
            analytics["indeterminate_risk_audits"],
        ],
    ]

    coverage = [
        [
            "Verified Coverage Audits",
            analytics["verified_coverage_audits"],
        ],
        [
            "Unverified Coverage Audits",
            analytics["unverified_coverage_audits"],
        ],
    ]

    trend = [
        [
            item["month"],
            item["total_audits"],
            item["compliant_audits"],
            item["violation_audits"],
            item["indeterminate_audits"],
        ]
        for item in analytics.get("audit_trend", [])
    ]

    return {
        "summary": summary,
        "risk": risk,
        "coverage": coverage,
        "trend": trend,
    }
