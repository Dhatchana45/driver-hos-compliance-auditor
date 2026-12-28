
import csv
import io
from datetime import datetime, timezone
from types import SimpleNamespace

from app.services.audit_investigation_export_service import (
    build_audit_investigation_csv,
)

def make_audit():
    driver = SimpleNamespace(
        driver_code="DRV-001",
        full_name="John Smith",
        carrier_name="ABC Transport",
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
        rule_evaluations=rule_evaluations,
        violations=violations,
    )

def test_investigation_csv_contains_summary():
    content = build_audit_investigation_csv(make_audit())

    text = content.decode("utf-8-sig")

    assert "AUDIT INVESTIGATION REPORT" in text
    assert "DRV-001" in text
    assert "John Smith" in text
    assert "INDETERMINATE" in text
    assert "UNVERIFIED" in text

def test_investigation_csv_contains_limitations():
    content = build_audit_investigation_csv(make_audit())

    text = content.decode("utf-8-sig")

    assert "INVESTIGATION LIMITATIONS" in text
    assert "independently verified" in text
    assert "historical duty records" in text

def test_investigation_csv_contains_rule_evaluations():
    content = build_audit_investigation_csv(make_audit())

    text = content.decode("utf-8-sig")

    assert "RULE EVALUATIONS" in text
    assert "HOS_11_HOUR" in text
    assert "Insufficient verified history" in text

def test_investigation_csv_contains_violations():
    content = build_audit_investigation_csv(make_audit())

    text = content.decode("utf-8-sig")

    assert "VIOLATIONS" in text
    assert "Driving limit exceeded" in text
    assert "43200" in text
    assert "39600" in text

def test_investigation_csv_is_valid_csv():
    content = build_audit_investigation_csv(make_audit())

    text = content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(text)))

    assert rows
    assert rows[0][0] == "AUDIT INVESTIGATION REPORT"

def test_investigation_csv_contains_decision_support_notice():
    content = build_audit_investigation_csv(make_audit())

    text = content.decode("utf-8-sig")

    assert "decision-support" in text
    assert "certified ELD" in text