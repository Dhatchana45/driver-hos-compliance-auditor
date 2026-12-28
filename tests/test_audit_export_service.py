import csv
import io
from datetime import datetime, timezone
from types import SimpleNamespace

from app.services.audit_export_service import (
    build_audit_csv,
    build_audit_pdf,
)


def make_audit(with_records=True):
    driver = SimpleNamespace(
        driver_code="DRV-TEST-001",
        full_name="Test Driver",
        carrier_name="Test Carrier",
        cycle_type="70_8",
    )

    rules = []
    violations = []

    if with_records:
        rules = [
            SimpleNamespace(
                rule_code="HOS_11_HOUR",
                status="INDETERMINATE",
                warnings='["Historical records incomplete"]',
            )
        ]

        violations = [
            SimpleNamespace(
                rule_code="HOS_11_HOUR",
                title="11-hour driving limit",
                occurred_at=datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc),
                limit_seconds=39600,
                observed_seconds=42000,
                description="Driving time exceeded the permitted limit.",
            )
        ]

    return SimpleNamespace(
        id=101,
        driver_id=1,
        driver=driver,
        audit_started_at=datetime(2026, 12, 9, 6, 0, tzinfo=timezone.utc),
        audit_ended_at=datetime(2026, 12, 10, 18, 0, tzinfo=timezone.utc),
        overall_status="INDETERMINATE",
        total_rules_evaluated=len(rules),
        total_violations=len(violations),
        coverage_status="DECLARED",
        coverage_verified=False,
        history_complete=False,
        warnings='["Source history requires verification"]',
        rule_evaluations=rules,
        violations=violations,
    )


def test_build_audit_csv_contains_summary_rule_and_violation():
    content = build_audit_csv(make_audit())

    assert content.startswith(b"\xef\xbb\xbf")

    text = content.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))

    assert len(rows) == 3
    assert rows[0]["record_type"] == "SUMMARY"
    assert rows[0]["risk_classification"] == "HIGH"
    assert rows[1]["record_type"] == "RULE_EVALUATION"
    assert rows[1]["rule_code"] == "HOS_11_HOUR"
    assert rows[2]["record_type"] == "VIOLATION"
    assert rows[2]["violation_title"] == "11-hour driving limit"


def test_build_audit_csv_handles_empty_records():
    content = build_audit_csv(make_audit(with_records=False))

    rows = list(
        csv.DictReader(
            io.StringIO(content.decode("utf-8-sig"))
        )
    )

    assert len(rows) == 1
    assert rows[0]["record_type"] == "SUMMARY"
    assert rows[0]["risk_classification"] == "INDETERMINATE"


def test_build_audit_pdf_returns_valid_pdf_bytes():
    content = build_audit_pdf(make_audit())

    assert content.startswith(b"%PDF")
    assert len(content) > 500


def test_build_audit_pdf_handles_empty_records():
    content = build_audit_pdf(make_audit(with_records=False))

    assert content.startswith(b"%PDF")
    assert len(content) > 500
