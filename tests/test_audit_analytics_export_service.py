
from datetime import datetime, timezone
from io import BytesIO

from pypdf import PdfReader

from app.services.audit_analytics_export_service import (
    build_driver_analytics_pdf,
)


def sample_analytics():
    return {
        "driver_id": 1,
        "driver_code": "DRV-001",
        "driver_name": "John Smith",
        "carrier_name": "ABC Transport",
        "cycle_type": "70_8",
        "total_audits": 4,
        "compliant_audits": 0,
        "violation_audits": 0,
        "indeterminate_audits": 4,
        "total_violations": 1,
        "average_violations_per_audit": 0.25,
        "verified_coverage_audits": 0,
        "unverified_coverage_audits": 4,
        "low_risk_audits": 0,
        "high_risk_audits": 1,
        "indeterminate_risk_audits": 3,
        "first_audit_at": datetime(
            2026, 12, 9, 22, 0, tzinfo=timezone.utc
        ),
        "latest_audit_at": datetime(
            2026, 12, 14, 12, 0, tzinfo=timezone.utc
        ),
        "audit_trend": [
            {
                "month": "2026-12",
                "total_audits": 4,
                "compliant_audits": 0,
                "violation_audits": 0,
                "indeterminate_audits": 4,
            }
        ],
    }


def extract_pdf_text(content):
    reader = PdfReader(BytesIO(content))
    return "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )


def test_driver_analytics_pdf_is_valid():
    content = build_driver_analytics_pdf(sample_analytics())

    reader = PdfReader(BytesIO(content))

    assert content.startswith(b"%PDF")
    assert len(reader.pages) >= 1


def test_driver_analytics_pdf_contains_driver_details():
    content = build_driver_analytics_pdf(sample_analytics())
    text = extract_pdf_text(content)

    assert "DRIVER HOS AUDIT ANALYTICS REPORT" in text
    assert "DRV-001" in text
    assert "John Smith" in text
    assert "ABC Transport" in text
    assert "70_8" in text


def test_driver_analytics_pdf_contains_metrics():
    content = build_driver_analytics_pdf(sample_analytics())
    text = extract_pdf_text(content)

    assert "Total Audits" in text
    assert "Total Violations" in text
    assert "0.25" in text
    assert "High Risk" in text
    assert "Indeterminate Risk" in text


def test_driver_analytics_pdf_contains_coverage_and_trend():
    content = build_driver_analytics_pdf(sample_analytics())
    text = extract_pdf_text(content)

    assert "Verified Coverage" in text
    assert "Unverified Coverage" in text
    assert "2026-12" in text


def test_driver_analytics_pdf_contains_disclaimer():
    content = build_driver_analytics_pdf(sample_analytics())
    text = extract_pdf_text(content)

    assert "decision support" in text
    assert "legal certification" in text


def test_driver_analytics_pdf_handles_empty_audit_history():
    analytics = sample_analytics()

    analytics.update({
        "total_audits": 0,
        "compliant_audits": 0,
        "violation_audits": 0,
        "indeterminate_audits": 0,
        "total_violations": 0,
        "average_violations_per_audit": 0.0,
        "verified_coverage_audits": 0,
        "unverified_coverage_audits": 0,
        "low_risk_audits": 0,
        "high_risk_audits": 0,
        "indeterminate_risk_audits": 0,
        "first_audit_at": None,
        "latest_audit_at": None,
        "audit_trend": [],
    })

    content = build_driver_analytics_pdf(analytics)

    assert content.startswith(b"%PDF")

    text = extract_pdf_text(content)

    assert "No audit data" in text
    assert "N/A" in text

from io import BytesIO
import csv

from openpyxl import load_workbook

from app.services.audit_analytics_csv_service import (
    build_driver_analytics_csv,
)
from app.services.audit_analytics_excel_service import (
    build_driver_analytics_excel,
)


def test_driver_analytics_csv_contains_all_sections():
    content = build_driver_analytics_csv(sample_analytics())

    assert content.startswith(b"\xef\xbb\xbf")

    text = content.decode("utf-8-sig")

    assert "DRIVER SUMMARY" in text
    assert "RISK ANALYSIS" in text
    assert "EVIDENCE COVERAGE" in text
    assert "MONTHLY AUDIT TREND" in text
    assert "John Smith" in text
    assert "0.25" in text


def test_driver_analytics_csv_is_valid_csv():
    content = build_driver_analytics_csv(sample_analytics())

    rows = list(
        csv.reader(
            content.decode("utf-8-sig").splitlines()
        )
    )

    assert any("DRV-001" in row for row in rows)
    assert any("2026-12" in row for row in rows)


def test_driver_analytics_excel_contains_all_sheets():
    content = build_driver_analytics_excel(sample_analytics())

    workbook = load_workbook(BytesIO(content))

    assert workbook.sheetnames == [
        "Driver Summary",
        "Risk Analysis",
        "Evidence Coverage",
        "Monthly Trend",
        "Important Notice",
    ]


def test_driver_analytics_excel_summary_data():
    content = build_driver_analytics_excel(sample_analytics())

    workbook = load_workbook(BytesIO(content))
    worksheet = workbook["Driver Summary"]

    records = {
        row[0]: row[1]
        for row in worksheet.iter_rows(
            min_row=2,
            values_only=True,
        )
    }

    assert records["Driver Code"] == "DRV-001"
    assert records["Driver Name"] == "John Smith"
    assert records["Total Audits"] == 4
    assert records["Total Violations"] == 1
    assert records["Average Violations Per Audit"] == 0.25


def test_driver_analytics_excel_monthly_trend():
    content = build_driver_analytics_excel(sample_analytics())

    workbook = load_workbook(BytesIO(content))
    worksheet = workbook["Monthly Trend"]

    assert worksheet.max_row == 2
    assert worksheet["A2"].value == "2026-12"
    assert worksheet["B2"].value == 4
    assert worksheet["E2"].value == 4


def test_driver_analytics_excel_handles_empty_trend():
    analytics = sample_analytics()
    analytics["audit_trend"] = []

    content = build_driver_analytics_excel(analytics)

    workbook = load_workbook(BytesIO(content))
    worksheet = workbook["Monthly Trend"]

    assert worksheet.max_row == 1
