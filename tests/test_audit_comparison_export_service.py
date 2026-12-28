
from datetime import datetime, timezone
from io import BytesIO
from app.services.audit_comparison_export_service import (
    build_audit_comparison_csv,
)
from pypdf import PdfReader

from app.services.audit_comparison_export_service import (
    build_audit_comparison_pdf,
)


def sample_comparison():
    return {
        "driver_id": 1,
        "driver_code": "DRV-001",
        "audit_1_id": 35,
        "audit_2_id": 68,
        "audit_1_ended_at": datetime(2026, 12, 10, tzinfo=timezone.utc),
        "audit_2_ended_at": datetime(2026, 12, 14, tzinfo=timezone.utc),
        "audit_1_status": "INDETERMINATE",
        "audit_2_status": "INDETERMINATE",
        "overall_status_changed": False,
        "audit_1_total_violations": 1,
        "audit_2_total_violations": 0,
        "violation_count_change": -1,
        "audit_1_coverage_status": "NOT_ASSESSED",
        "audit_2_coverage_status": "NOT_ASSESSED",
        "audit_1_coverage_verified": False,
        "audit_2_coverage_verified": False,
        "audit_1_history_complete": False,
        "audit_2_history_complete": False,
        "rule_comparisons": [
            {
                "rule_code": "HOS_11_HOUR",
                "audit_1_status": "INDETERMINATE",
                "audit_2_status": "INDETERMINATE",
                "status_changed": False,
            }
        ],
        "new_violations": [],
        "resolved_violations": [
            {
                "rule_code": "HOS_11_HOUR",
                "title": "11-hour driving limit",
                "occurred_at": datetime(
                    2026, 12, 10, 12, 0, tzinfo=timezone.utc
                ),
                "limit_seconds": 39600,
                "observed_seconds": 42000,
                "description": "Driving time exceeded the allowed limit.",
            }
        ],
        "audit_1_warnings": ["Historical evidence is incomplete."],
        "audit_2_warnings": ["Historical evidence is incomplete."],
    }


def test_comparison_pdf_returns_valid_pdf_bytes():
    pdf_bytes = build_audit_comparison_pdf(sample_comparison())

    assert isinstance(pdf_bytes, bytes)
    assert pdf_bytes.startswith(b"%PDF")


def test_comparison_pdf_contains_expected_sections():
    pdf_bytes = build_audit_comparison_pdf(sample_comparison())

    reader = PdfReader(BytesIO(pdf_bytes))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)

    assert "HOS AUDIT COMPARISON REPORT" in text
    assert "DRV-001" in text
    assert "35" in text
    assert "68" in text
    assert "Rule Evaluation Comparison" in text
    assert "Resolved Violations" in text
    assert "Historical evidence is incomplete." in text


def test_comparison_pdf_handles_empty_violation_lists():
    comparison = sample_comparison()
    comparison["new_violations"] = []
    comparison["resolved_violations"] = []

    pdf_bytes = build_audit_comparison_pdf(comparison)

    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 0



def test_comparison_csv_contains_audit_summary_and_headers():
    csv_bytes = build_audit_comparison_csv(sample_comparison())

    text = csv_bytes.decode("utf-8-sig")

    assert "AUDIT_SUMMARY" in text
    assert "Driver Code" in text
    assert "DRV-001" in text
    assert "INDETERMINATE" in text
    assert "Violation Count Change" in text


def test_comparison_csv_contains_rule_and_violation_records():
    csv_bytes = build_audit_comparison_csv(sample_comparison())

    text = csv_bytes.decode("utf-8-sig")

    assert "RULE_COMPARISON" in text
    assert "HOS_11_HOUR" in text
    assert "RESOLVED_VIOLATION" in text
    assert "11-hour driving limit" in text
    assert "Driving time exceeded the allowed limit." in text


def test_comparison_csv_contains_warnings_and_disclaimer():
    csv_bytes = build_audit_comparison_csv(sample_comparison())

    text = csv_bytes.decode("utf-8-sig")

    assert "AUDIT_1_WARNING" in text
    assert "AUDIT_2_WARNING" in text
    assert "Historical evidence is incomplete." in text
    assert "DISCLAIMER" in text
    assert "Decision-support report only." in text
