
from datetime import datetime, timezone
from io import BytesIO
from types import SimpleNamespace

from openpyxl import load_workbook

from app.services.audit_investigation_excel_service import (
    build_audit_investigation_excel,
)


def make_audit():
    driver = SimpleNamespace(
        driver_code="DRV-001",
        full_name="John Smith",
        carrier_name="ABC Transport",
        cycle_type="70_8",
    )

    rule_evaluations = [
        SimpleNamespace(
            rule_code="HOS_11_HOUR",
            status="INDETERMINATE",
            warnings="Insufficient verified history",
        ),
    ]

    violations = [
        SimpleNamespace(
            rule_code="HOS_11_HOUR",
            title="Driving limit exceeded",
            occurred_at=datetime(
                2026, 12, 14, 10, 0, tzinfo=timezone.utc
            ),
            observed_seconds=43200,
            limit_seconds=39600,
            description="Observed driving time exceeded the limit.",
        ),
    ]

    return SimpleNamespace(
        id=68,
        driver_id=1,
        driver=driver,
        coverage_verified=False,
        history_complete=False,
        coverage_status="DECLARED_ONLY",
        overall_status="INDETERMINATE",
        audit_started_at=datetime(
            2026, 12, 14, 6, 0, tzinfo=timezone.utc
        ),
        audit_ended_at=datetime(
            2026, 12, 14, 12, 0, tzinfo=timezone.utc
        ),
        rule_evaluations=rule_evaluations,
        violations=violations,
    )


def load_exported_workbook():
    content = build_audit_investigation_excel(make_audit())
    workbook = load_workbook(BytesIO(content))
    return content, workbook


def test_investigation_excel_is_valid():
    content, workbook = load_exported_workbook()

    assert content.startswith(b"PK")
    assert workbook.sheetnames


def test_investigation_excel_contains_six_worksheets():
    _, workbook = load_exported_workbook()

    assert workbook.sheetnames == [
        "Investigation Summary",
        "Evidence Reliability",
        "Investigation Limitations",
        "Rule Evaluations",
        "Violation Details",
        "Important Notice",
    ]


def test_investigation_excel_contains_driver_information():
    _, workbook = load_exported_workbook()
    ws = workbook["Investigation Summary"]

    values = [
        cell.value
        for row in ws.iter_rows()
        for cell in row
    ]

    assert "DRV-001" in values
    assert "John Smith" in values
    assert "ABC Transport" in values
    assert "70_8" in values


def test_investigation_excel_contains_evidence_assessment():
    _, workbook = load_exported_workbook()
    ws = workbook["Evidence Reliability"]

    values = [
        cell.value
        for row in ws.iter_rows()
        for cell in row
    ]

    assert "INDETERMINATE" in values
    assert "UNVERIFIED" in values
    assert "Coverage Verified" in values
    assert "History Complete" in values


def test_investigation_excel_contains_limitations():
    _, workbook = load_exported_workbook()
    ws = workbook["Investigation Limitations"]

    values = [
        cell.value
        for row in ws.iter_rows()
        for cell in row
    ]

    combined = " ".join(str(value) for value in values)

    assert "independently verified" in combined
    assert "historical duty records" in combined


def test_investigation_excel_contains_rule_evaluations():
    _, workbook = load_exported_workbook()
    ws = workbook["Rule Evaluations"]

    values = [
        cell.value
        for row in ws.iter_rows()
        for cell in row
    ]

    assert "HOS_11_HOUR" in values
    assert "INDETERMINATE" in values
    assert "Insufficient verified history" in values


def test_investigation_excel_contains_violation_details():
    _, workbook = load_exported_workbook()
    ws = workbook["Violation Details"]

    values = [
        cell.value
        for row in ws.iter_rows()
        for cell in row
    ]

    assert "Driving limit exceeded" in values
    assert 43200 in values
    assert 39600 in values
    assert (
        "Observed driving time exceeded the limit."
        in values
    )


def test_investigation_excel_contains_decision_support_notice():
    _, workbook = load_exported_workbook()
    ws = workbook["Important Notice"]

    values = [
        str(cell.value)
        for row in ws.iter_rows()
        for cell in row
        if cell.value is not None
    ]

    combined = " ".join(values)

    assert "decision-support" in combined
    assert "certified ELD" in combined
    assert "regulatory compliance" in combined
