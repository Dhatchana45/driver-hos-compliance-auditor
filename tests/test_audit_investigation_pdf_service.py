
from datetime import datetime, timezone
from io import BytesIO
from types import SimpleNamespace

from pypdf import PdfReader

from app.services.audit_investigation_export_service import (
    build_audit_investigation_pdf,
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


def extract_pdf_text(content):
    reader = PdfReader(BytesIO(content))
    return "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )


def test_investigation_pdf_is_valid():
    content = build_audit_investigation_pdf(make_audit())

    reader = PdfReader(BytesIO(content))

    assert content.startswith(b"%PDF")
    assert len(reader.pages) >= 1


def test_investigation_pdf_contains_driver_information():
    content = build_audit_investigation_pdf(make_audit())
    text = extract_pdf_text(content)

    assert "DRV-001" in text
    assert "John Smith" in text
    assert "ABC Transport" in text


def test_investigation_pdf_contains_evidence_assessment():
    content = build_audit_investigation_pdf(make_audit())
    text = extract_pdf_text(content)

    assert "INDETERMINATE" in text
    assert "UNVERIFIED" in text
    assert "Coverage Verified" in text
    assert "History Complete" in text


def test_investigation_pdf_contains_limitations():
    content = build_audit_investigation_pdf(make_audit())
    text = extract_pdf_text(content)

    assert "Investigation Limitations" in text
    assert "independently verified" in text
    assert "historical duty records" in text


def test_investigation_pdf_contains_rule_evaluations():
    content = build_audit_investigation_pdf(make_audit())
    text = extract_pdf_text(content)

    assert "HOS_11_HOUR" in text
    assert "Insufficient verified history" in text


def test_investigation_pdf_contains_violation_details():
    content = build_audit_investigation_pdf(make_audit())
    text = extract_pdf_text(content)

    assert "Driving limit exceeded" in text
    assert "43200" in text
    assert "39600" in text


def test_investigation_pdf_contains_decision_support_notice():
    content = build_audit_investigation_pdf(make_audit())
    text = extract_pdf_text(content)

    assert "decision-support" in text
    assert "certified ELD" in text
