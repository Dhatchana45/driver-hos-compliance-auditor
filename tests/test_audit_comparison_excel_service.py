
from datetime import datetime, timezone
from io import BytesIO

from openpyxl import load_workbook

from app.services.audit_comparison_excel_service import (
    build_audit_comparison_excel,
)


def excel_safe_value(value):
    """Convert timezone-aware datetimes to Excel-compatible UTC datetimes."""
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)

    return value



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
        "audit_2_coverage_status": "DECLARED_ONLY",
        "audit_1_coverage_verified": False,
        "audit_2_coverage_verified": False,
        "audit_1_history_complete": False,
        "audit_2_history_complete": False,
        "rule_comparisons": [
            {
                "rule_code": "HOS_11_HOUR_DRIVING_LIMIT",
                "audit_1_status": "INDETERMINATE",
                "audit_2_status": "INDETERMINATE",
                "status_changed": False,
            },
            {
                "rule_code": "HOS_14_HOUR_DRIVING_WINDOW",
                "audit_1_status": "INDETERMINATE",
                "audit_2_status": "INDETERMINATE",
                "status_changed": False,
            },
        ],
        "new_violations": [],
        "resolved_violations": [
            {
                "rule_code": "HOS_11_HOUR_DRIVING_LIMIT",
                "title": "11-hour driving limit",
                "occurred_at": datetime(
                    2026, 12, 10, 12, 0, tzinfo=timezone.utc
                ),
                "limit_seconds": 39600,
                "observed_seconds": 42000,
                "description": "Driving time exceeded the allowed limit.",
            }
        ],
        "audit_1_warnings": [
            "Historical evidence is incomplete."
        ],
        "audit_2_warnings": [
            "Historical evidence is incomplete.",
            "Source coverage has not been independently verified.",
        ],
    }


def load_test_workbook():
    excel_bytes = build_audit_comparison_excel(sample_comparison())
    return load_workbook(BytesIO(excel_bytes))


def test_excel_export_returns_valid_xlsx_bytes():
    excel_bytes = build_audit_comparison_excel(sample_comparison())

    assert isinstance(excel_bytes, bytes)
    assert excel_bytes.startswith(b"PK")
    assert len(excel_bytes) > 0


def test_excel_contains_all_five_worksheets():
    workbook = load_test_workbook()

    assert workbook.sheetnames == [
        "Audit Summary",
        "Rule Comparisons",
        "New Violations",
        "Resolved Violations",
        "Warnings & Evidence",
    ]


def test_audit_summary_contains_expected_data():
    workbook = load_test_workbook()
    worksheet = workbook["Audit Summary"]

    rows = list(worksheet.iter_rows(values_only=True))

    assert rows[0] == (
        "Field",
        "Audit 1 - Baseline",
        "Audit 2 - Comparison",
    )

    summary = {
        row[0]: row[1:]
        for row in rows[1:]
        if row[0] is not None
    }

    assert summary["Driver Code"] == ("DRV-001", "DRV-001")
    assert summary["Audit ID"] == (35, 68)
    assert summary["Overall Status"] == (
        "INDETERMINATE",
        "INDETERMINATE",
    )
    assert summary["Total Violations"] == (1, 0)
    assert summary["Violation Count Change"] == (-1, None)


def test_rule_comparison_sheet_contains_rule_statuses():
    workbook = load_test_workbook()
    worksheet = workbook["Rule Comparisons"]

    assert worksheet.max_row == 3

    first_rule = list(
        worksheet.iter_rows(min_row=2, max_row=2, values_only=True)
    )[0]

    assert first_rule == (
        "HOS_11_HOUR_DRIVING_LIMIT",
        "INDETERMINATE",
        "INDETERMINATE",
        False,
    )


def test_violation_sheets_contain_correct_records():
    workbook = load_test_workbook()

    new_violations = workbook["New Violations"]
    resolved_violations = workbook["Resolved Violations"]

    assert new_violations.max_row == 1
    assert resolved_violations.max_row == 2

    resolved_record = list(
        resolved_violations.iter_rows(
            min_row=2,
            values_only=True,
        )
    )[0]

    assert resolved_record[0] == "HOS_11_HOUR_DRIVING_LIMIT"
    assert resolved_record[1] == "11-hour driving limit"
    assert resolved_record[3] == 39600
    assert resolved_record[4] == 42000


def test_warnings_sheet_contains_evidence_and_disclaimer():
    workbook = load_test_workbook()
    worksheet = workbook["Warnings & Evidence"]

    rows = list(worksheet.iter_rows(values_only=True))
    text = str(rows)

    assert "Historical evidence is incomplete." in text
    assert "Source coverage has not been independently verified." in text
    assert "Important Notice" in text
    assert "Decision-support report only." in text


def test_excel_sheets_have_formatting_and_frozen_headers():
    workbook = load_test_workbook()

    for worksheet in workbook.worksheets:
        assert worksheet.freeze_panes == "A2"
        assert worksheet.sheet_view.showGridLines is False
        assert worksheet["A1"].fill.fgColor.rgb.endswith("17365D")
        assert worksheet["A1"].font.bold is True


def test_excel_export_handles_empty_comparison_records():
    comparison = sample_comparison()
    comparison["rule_comparisons"] = []
    comparison["new_violations"] = []
    comparison["resolved_violations"] = []
    comparison["audit_1_warnings"] = []
    comparison["audit_2_warnings"] = []

    excel_bytes = build_audit_comparison_excel(comparison)
    workbook = load_workbook(BytesIO(excel_bytes))

    assert workbook.sheetnames == [
        "Audit Summary",
        "Rule Comparisons",
        "New Violations",
        "Resolved Violations",
        "Warnings & Evidence",
    ]

    assert workbook["Rule Comparisons"].max_row == 1
    assert workbook["New Violations"].max_row == 1
    assert workbook["Resolved Violations"].max_row == 1
