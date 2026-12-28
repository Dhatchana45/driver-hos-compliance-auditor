
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.services.audit_comparison_service import (
    compare_audits,
    parse_warnings,
)


def make_rule(rule_code, status):
    return SimpleNamespace(
        rule_code=rule_code,
        status=status,
    )


def make_violation(
    rule_code="HOS_11_HOUR_DRIVING_LIMIT",
    title="11-hour driving limit exceeded",
    occurred_at=None,
    limit_seconds=39600,
    observed_seconds=42000,
    description="Driving exceeded the permitted limit.",
):
    return SimpleNamespace(
        rule_code=rule_code,
        title=title,
        occurred_at=occurred_at or datetime(
            2026, 12, 10, 12, 0, tzinfo=timezone.utc
        ),
        limit_seconds=limit_seconds,
        observed_seconds=observed_seconds,
        description=description,
    )


def make_audit(
    audit_id,
    driver_id=1,
    overall_status="COMPLIANT",
    rule_evaluations=None,
    violations=None,
    warnings=None,
    total_violations=None,
):
    driver = SimpleNamespace(
        id=driver_id,
        driver_code="DRV-001",
    )

    violations = violations or []

    return SimpleNamespace(
        id=audit_id,
        driver_id=driver_id,
        driver=driver,
        audit_ended_at=datetime(
            2026, 12, 10, audit_id % 24, 0, tzinfo=timezone.utc
        ),
        overall_status=overall_status,
        total_violations=(
            len(violations)
            if total_violations is None
            else total_violations
        ),
        rule_evaluations=rule_evaluations or [],
        violations=violations,
        warnings=warnings,
    )


def test_compare_audits_same_driver():
    audit_1 = make_audit(
        1,
        overall_status="INDETERMINATE",
        rule_evaluations=[
            make_rule("HOS_11_HOUR_DRIVING_LIMIT", "INDETERMINATE")
        ],
    )

    audit_2 = make_audit(
        2,
        overall_status="COMPLIANT",
        rule_evaluations=[
            make_rule("HOS_11_HOUR_DRIVING_LIMIT", "COMPLIANT")
        ],
    )

    result = compare_audits(audit_1, audit_2)

    assert result["driver_id"] == 1
    assert result["audit_1_id"] == 1
    assert result["audit_2_id"] == 2
    assert result["overall_status_changed"] is True
    assert result["rule_comparisons"][0]["status_changed"] is True


def test_missing_rule_evaluation_is_not_status_change():
    audit_1 = make_audit(
        1,
        rule_evaluations=[
            make_rule("HOS_11_HOUR_DRIVING_LIMIT", "INDETERMINATE")
        ],
    )

    audit_2 = make_audit(2, rule_evaluations=[])

    result = compare_audits(audit_1, audit_2)

    comparison = result["rule_comparisons"][0]

    assert comparison["audit_1_status"] == "INDETERMINATE"
    assert comparison["audit_2_status"] is None
    assert comparison["status_changed"] is False


def test_new_violation_detection():
    violation = make_violation()

    audit_1 = make_audit(1)
    audit_2 = make_audit(2, violations=[violation])

    result = compare_audits(audit_1, audit_2)

    assert len(result["new_violations"]) == 1
    assert result["resolved_violations"] == []
    assert result["violation_count_change"] == 1


def test_resolved_violation_detection():
    violation = make_violation()

    audit_1 = make_audit(1, violations=[violation])
    audit_2 = make_audit(2)

    result = compare_audits(audit_1, audit_2)

    assert result["new_violations"] == []
    assert len(result["resolved_violations"]) == 1
    assert result["violation_count_change"] == -1


def test_unchanged_violation_is_not_new_or_resolved():
    violation = make_violation()

    audit_1 = make_audit(1, violations=[violation])
    audit_2 = make_audit(2, violations=[violation])

    result = compare_audits(audit_1, audit_2)

    assert result["new_violations"] == []
    assert result["resolved_violations"] == []
    assert result["violation_count_change"] == 0


@pytest.mark.parametrize("mismatched_audit", [1, 2])
def test_comparison_rejects_inconsistent_violation_count(
    mismatched_audit,
):
    violation = make_violation()

    audit_1 = make_audit(1)
    audit_2 = make_audit(2)

    if mismatched_audit == 1:
        audit_1 = make_audit(
            1,
            violations=[violation],
            total_violations=0,
        )
    else:
        audit_2 = make_audit(
            2,
            violations=[violation],
            total_violations=0,
        )

    with pytest.raises(
        ValueError,
        match="total_violations does not match",
    ):
        compare_audits(audit_1, audit_2)


def test_different_drivers_cannot_be_compared():
    audit_1 = make_audit(1, driver_id=1)
    audit_2 = make_audit(2, driver_id=2)

    with pytest.raises(ValueError, match="same driver"):
        compare_audits(audit_1, audit_2)


def test_same_audit_cannot_be_compared():
    audit = make_audit(1)

    with pytest.raises(ValueError, match="itself"):
        compare_audits(audit, audit)


def test_parse_valid_warnings():
    assert parse_warnings('["Warning A", "Warning B"]') == [
        "Warning A",
        "Warning B",
    ]


def test_parse_empty_warnings():
    assert parse_warnings(None) == []
    assert parse_warnings("") == []


def test_parse_invalid_warnings():
    assert parse_warnings("invalid-json") == [
        "Stored audit warnings could not be parsed."
    ]
