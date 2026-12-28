from types import SimpleNamespace

from app.services.audit_investigation_service import (
    build_audit_investigation,
)


def make_audit(
    coverage_verified=False,
    history_complete=False,
    coverage_status="DECLARED_ONLY",
    overall_status="INDETERMINATE",
    audit_started_at=None,
):
    return SimpleNamespace(
        coverage_verified=coverage_verified,
        history_complete=history_complete,
        coverage_status=coverage_status,
        overall_status=overall_status,
        audit_started_at=audit_started_at,
    )


def test_unverified_evidence_classification():
    audit = make_audit()

    result = build_audit_investigation(audit)

    assert result.evidence_reliability == "UNVERIFIED"
    assert result.coverage_verified is False
    assert result.history_complete is False
    assert result.verified_evidence_available is False


def test_verified_evidence_classification():
    audit = make_audit(
        coverage_verified=True,
        history_complete=True,
        coverage_status="VERIFIED",
    )

    result = build_audit_investigation(audit)

    assert result.evidence_reliability == "VERIFIED"
    assert result.verified_evidence_available is True
    assert result.investigation_limitations == []


def test_partially_verified_evidence_classification():
    audit = make_audit(
        coverage_verified=True,
        history_complete=False,
        coverage_status="VERIFIED",
    )

    result = build_audit_investigation(audit)

    assert result.evidence_reliability == "PARTIALLY_VERIFIED"


def test_declared_only_coverage_limitation():
    audit = make_audit()

    result = build_audit_investigation(audit)

    assert any(
        "declared" in item.lower()
        for item in result.investigation_limitations
    )


def test_indeterminate_audit_limitation():
    audit = make_audit(
        overall_status="INDETERMINATE",
    )

    result = build_audit_investigation(audit)

    assert any(
        "conclusively evaluated" in item
        for item in result.investigation_limitations
    )


def test_missing_audit_start_limitation():
    audit = make_audit(
        audit_started_at=None,
    )

    result = build_audit_investigation(audit)

    assert any(
        "start timestamp" in item.lower()
        for item in result.investigation_limitations
    )


def test_decision_support_notice_is_present():
    audit = make_audit()

    result = build_audit_investigation(audit)

    assert "decision-support" in result.decision_support_notice
    assert "certified ELD" in result.decision_support_notice
from datetime import datetime, timezone
from types import SimpleNamespace

from app.services.audit_investigation_service import (
    build_audit_investigation,
)


def make_audit(
    coverage_verified=False,
    history_complete=False,
    coverage_status="DECLARED_ONLY",
    overall_status="INDETERMINATE",
    audit_started_at=None,
):
    return SimpleNamespace(
        coverage_verified=coverage_verified,
        history_complete=history_complete,
        coverage_status=coverage_status,
        overall_status=overall_status,
        audit_started_at=audit_started_at,
    )


def test_unverified_evidence_classification():
    audit = make_audit()

    result = build_audit_investigation(audit)

    assert result.evidence_reliability == "UNVERIFIED"
    assert result.coverage_verified is False
    assert result.history_complete is False
    assert result.verified_evidence_available is False


def test_verified_evidence_classification():
    audit = make_audit(
        coverage_verified=True,
        history_complete=True,
        coverage_status="VERIFIED",
        overall_status="COMPLIANT",
        audit_started_at=datetime(
            2026, 12, 14, 6, 0, tzinfo=timezone.utc
        ),
    )

    result = build_audit_investigation(audit)

    assert result.evidence_reliability == "VERIFIED"
    assert result.verified_evidence_available is True
    assert result.investigation_limitations == []


def test_partially_verified_evidence_classification():
    audit = make_audit(
        coverage_verified=True,
        history_complete=False,
        coverage_status="VERIFIED",
    )

    result = build_audit_investigation(audit)

    assert result.evidence_reliability == "PARTIALLY_VERIFIED"


def test_declared_only_coverage_limitation():
    audit = make_audit()

    result = build_audit_investigation(audit)

    assert any(
        "declared" in item.lower()
        for item in result.investigation_limitations
    )


def test_indeterminate_audit_limitation():
    audit = make_audit(
        overall_status="INDETERMINATE",
    )

    result = build_audit_investigation(audit)

    assert any(
        "conclusively evaluated" in item
        for item in result.investigation_limitations
    )


def test_missing_audit_start_limitation():
    audit = make_audit(
        audit_started_at=None,
    )

    result = build_audit_investigation(audit)

    assert any(
        "start timestamp" in item.lower()
        for item in result.investigation_limitations
    )


def test_decision_support_notice_is_present():
    audit = make_audit()

    result = build_audit_investigation(audit)

    assert "decision-support" in result.decision_support_notice
    assert "certified ELD" in result.decision_support_notice
