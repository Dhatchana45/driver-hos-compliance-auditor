
import csv
from io import StringIO

from app.services.audit_analytics_export_data_service import (
    analytics_export_records,
)


def build_driver_analytics_csv(analytics: dict) -> bytes:
    """Generate a CSV report containing all driver analytics data."""

    data = analytics_export_records(analytics)

    output = StringIO(newline="")
    writer = csv.writer(output)

    writer.writerow(["DRIVER HOS AUDIT ANALYTICS REPORT"])
    writer.writerow([])

    writer.writerow(["DRIVER SUMMARY"])
    writer.writerow(["Metric", "Value"])

    for record in data["summary"]:
        writer.writerow(record)

    writer.writerow([])
    writer.writerow(["RISK ANALYSIS"])
    writer.writerow(["Risk Category", "Audit Count"])

    for record in data["risk"]:
        writer.writerow(record)

    writer.writerow([])
    writer.writerow(["EVIDENCE COVERAGE"])
    writer.writerow(["Coverage Metric", "Audit Count"])

    for record in data["coverage"]:
        writer.writerow(record)

    writer.writerow([])
    writer.writerow(["MONTHLY AUDIT TREND"])
    writer.writerow([
        "Month",
        "Total Audits",
        "Compliant Audits",
        "Violation Audits",
        "Indeterminate Audits",
    ])

    for record in data["trend"]:
        writer.writerow(record)

    writer.writerow([])
    writer.writerow(["IMPORTANT NOTICE"])
    writer.writerow([
        "Decision-support report only. "
        "Not a legal certification or guarantee of regulatory compliance."
    ])

    return output.getvalue().encode("utf-8-sig")
