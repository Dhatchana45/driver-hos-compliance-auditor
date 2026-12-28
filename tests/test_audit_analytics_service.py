from datetime import datetime, timezone
from types import SimpleNamespace

from app.services.audit_analytics_service import (
    build_driver_audit_analytics,
)


def make_audit(
    audit_id,
    ended_at,
    overall_status="INDETERMINATE",
    rule_status="INDETERMINATE",
    total_violations=0,
    coverage_status="DECLARED_ONLY",
    coverage_verified=False,
    history_complete=False,
    violations=None,
):
    return SimpleNamespace(
        id=audit_id,
        driver_id=1,
        driver=SimpleNamespace(driver_code="DRV-001"),
        audit_ended_at=ended_at,
        overall_status=overall_status,
        total_rules_evaluated=1,
        total_violations=total_violations,
        coverage_status=coverage_status,
        coverage_verified=coverage_verified,
        history_complete=history_complete,
        rule_evaluations=[
            SimpleNamespace(status=rule_status)
        ],
        violations=violations or [],
        warnings=None,
    )


def make_driver():
    return SimpleNamespace(
        id=1,
        driver_code="DRV-001",
        full_name="John Smith",
        carrier_name="ABC Transport",
        cycle_type="70_8",
    )


def test_empty_audit_analytics():
    result = build_driver_audit_analytics(
        make_driver(),
        [],
    )

    assert result["total_audits"] == 0
    assert result["total_violations"] == 0
    assert result["audit_trend"] == []
    assert result["low_risk_audits"] == 0
    assert result["high_risk_audits"] == 0
    assert result["indeterminate_risk_audits"] == 0


def test_indeterminate_audit_analytics():
    audit = make_audit(
        1,
        datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc),
    )

    result = build_driver_audit_analytics(
        make_driver(),
        [audit],
    )

    assert result["total_audits"] == 1
    assert result["indeterminate_audits"] == 1
    assert result["indeterminate_risk_audits"] == 1
    assert result["unverified_coverage_audits"] == 1


def test_low_risk_audit_analytics():
    audit = make_audit(
        2,
        datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc),
        overall_status="COMPLIANT",
        rule_status="COMPLIANT",
        coverage_status="VERIFIED_WINDOW",
        coverage_verified=True,
        history_complete=True,
    )

    result = build_driver_audit_analytics(
        make_driver(),
        [audit],
    )

    assert result["compliant_audits"] == 1
    assert result["low_risk_audits"] == 1
    assert result["verified_coverage_audits"] == 1


def test_high_risk_audit_analytics():
    violation = SimpleNamespace(
        rule_code="HOS_11_HOUR_DRIVING_LIMIT"
    )

    audit = make_audit(
        3,
        datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc),
        overall_status="VIOLATION",
        rule_status="VIOLATION",
        total_violations=1,
        violations=[violation],
    )

    result = build_driver_audit_analytics(
        make_driver(),
        [audit],
    )

    assert result["violation_audits"] == 1
    assert result["high_risk_audits"] == 1
    assert result["total_violations"] == 1


def test_monthly_audit_trend_aggregation():
    audits = [
        make_audit(
            1,
            datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc),
        ),
        make_audit(
            2,
            datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc),
        ),
        make_audit(
            3,
            datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc),
            overall_status="VIOLATION",
            rule_status="VIOLATION",
            total_violations=1,
            violations=[
                SimpleNamespace(
                    rule_code="HOS_11_HOUR_DRIVING_LIMIT"
                )
            ],
        ),
    ]

    result = build_driver_audit_analytics(
        make_driver(),
        audits,
    )

    assert len(result["audit_trend"]) == 2

    assert result["audit_trend"][0] == {
        "month": "2026-11",
        "total_audits": 1,
        "compliant_audits": 0,
        "violation_audits": 1,
        "indeterminate_audits": 0,
    }

    assert result["audit_trend"][1] == {
        "month": "2026-12",
        "total_audits": 2,
        "compliant_audits": 0,
        "violation_audits": 0,
        "indeterminate_audits": 2,
    }


def test_naive_audit_timestamp_is_treated_as_utc():
    audit = make_audit(
        4,
        datetime(2026, 12, 14, 12, 0),
    )

    result = build_driver_audit_analytics(
        make_driver(),
        [audit],
    )

    assert result["audit_trend"][0]["month"] == "2026-12"


def test_multiple_risk_classifications_are_counted():
    audits = [
        make_audit(
            1,
            datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc),
        ),
        make_audit(
            2,
            datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc),
            overall_status="COMPLIANT",
            rule_status="COMPLIANT",
            coverage_status="VERIFIED_WINDOW",
            coverage_verified=True,
            history_complete=True,
        ),
        make_audit(
            3,
            datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc),
            overall_status="VIOLATION",
            rule_status="VIOLATION",
            total_violations=1,
            violations=[
                SimpleNamespace(
                    rule_code="HOS_11_HOUR_DRIVING_LIMIT"
                )
            ],
        ),
    ]

    result = build_driver_audit_analytics(
        make_driver(),
        audits,
    )

    assert result["total_audits"] == 3
    assert result["low_risk_audits"] == 1
    assert result["high_risk_audits"] == 1
    assert result["indeterminate_risk_audits"] == 1
