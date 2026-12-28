from types import SimpleNamespace

from app.services.audit_summary_service import (
    build_audit_risk_summary,
)


def make_audit(
    overall_status="INDETERMINATE",
    rules=None,
    violations=None,
    total_rules_evaluated=None,
    total_violations=None,
    coverage_status="DECLARED_ONLY",
    coverage_verified=False,
    history_complete=False,
    warnings=None,
):
    rules = rules or []
    violations = violations or []

    return SimpleNamespace(
        id=68,
        driver_id=1,
        driver=SimpleNamespace(
            driver_code="DRV-001",
        ),
        overall_status=overall_status,
        total_rules_evaluated=(
            len(rules)
            if total_rules_evaluated is None
            else total_rules_evaluated
        ),
        total_violations=(
            len(violations)
            if total_violations is None
            else total_violations
        ),
        rule_evaluations=rules,
        violations=violations,
        coverage_status=coverage_status,
        coverage_verified=coverage_verified,
        history_complete=history_complete,
        warnings=warnings,
    )


def make_rule(status):
    return SimpleNamespace(status=status)


def make_violation():
    return SimpleNamespace(
        rule_code="HOS_11_HOUR_DRIVING_LIMIT",
    )


def test_high_risk_when_confirmed_violation_exists():
    audit = make_audit(
        overall_status="VIOLATION",
        rules=[make_rule("VIOLATION")],
        violations=[make_violation()],
        coverage_status="VERIFIED_WINDOW",
        coverage_verified=True,
        history_complete=True,
    )

    result = build_audit_risk_summary(audit)

    assert result["risk_classification"] == "HIGH"
    assert result["total_violations"] == 1
    assert result["violation_rules"] == 1


def test_indeterminate_when_coverage_is_not_verified():
    audit = make_audit(
        overall_status="INDETERMINATE",
        rules=[make_rule("INDETERMINATE")],
    )

    result = build_audit_risk_summary(audit)

    assert result["risk_classification"] == "INDETERMINATE"
    assert result["indeterminate_rules"] == 1
    assert result["coverage_verified"] is False
    assert result["history_complete"] is False
    assert result["evidence_gaps"]


def test_low_risk_requires_complete_verified_compliance():
    audit = make_audit(
        overall_status="COMPLIANT",
        rules=[
            make_rule("COMPLIANT"),
            make_rule("COMPLIANT"),
        ],
        coverage_status="VERIFIED_WINDOW",
        coverage_verified=True,
        history_complete=True,
    )

    result = build_audit_risk_summary(audit)

    assert result["risk_classification"] == "LOW"
    assert result["compliant_rules"] == 2
    assert result["total_violations"] == 0
    assert result["evidence_gaps"] == []


def test_violation_rule_status_is_high_even_without_violation_record():
    audit = make_audit(
        overall_status="VIOLATION",
        rules=[make_rule("VIOLATION")],
    )

    result = build_audit_risk_summary(audit)

    assert result["risk_classification"] == "HIGH"
    assert result["violation_rules"] == 1


def test_inconsistent_rule_count_prevents_low_risk():
    audit = make_audit(
        overall_status="COMPLIANT",
        rules=[make_rule("COMPLIANT")],
        total_rules_evaluated=5,
        coverage_status="VERIFIED_WINDOW",
        coverage_verified=True,
        history_complete=True,
    )

    result = build_audit_risk_summary(audit)

    assert result["risk_classification"] == "INDETERMINATE"
    assert any(
        "rule evaluation count" in gap
        for gap in result["evidence_gaps"]
    )


def test_inconsistent_violation_count_prevents_low_risk():
    audit = make_audit(
        overall_status="COMPLIANT",
        rules=[make_rule("COMPLIANT")],
        total_violations=1,
        coverage_status="VERIFIED_WINDOW",
        coverage_verified=True,
        history_complete=True,
    )

    result = build_audit_risk_summary(audit)

    assert result["risk_classification"] == "INDETERMINATE"
    assert any(
        "violation count" in gap
        for gap in result["evidence_gaps"]
    )


def test_stored_warnings_are_parsed():
    audit = make_audit(
        warnings='["Historical coverage requires review."]',
    )

    result = build_audit_risk_summary(audit)

    assert result["warnings"] == [
        "Historical coverage requires review."
    ]
