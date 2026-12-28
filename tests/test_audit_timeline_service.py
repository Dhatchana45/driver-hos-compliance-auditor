from datetime import datetime, timezone
from types import SimpleNamespace

from app.services.audit_timeline_service import (
    build_audit_timeline_events,
    parse_warnings,
)


def make_audit():
    started = datetime(2026, 12, 15, 8, 0, tzinfo=timezone.utc)
    ended = datetime(2026, 12, 15, 18, 0, tzinfo=timezone.utc)

    violation = SimpleNamespace(
        id=1,
        rule_code="11_HOUR_DRIVING",
        title="Driving limit exceeded",
        occurred_at=datetime(
            2026, 12, 15, 16, 0, tzinfo=timezone.utc
        ),
        limit_seconds=39600,
        observed_seconds=42000,
        description="Driving time exceeded the configured limit.",
    )

    evaluation = SimpleNamespace(
        id=1,
        rule_code="11_HOUR_DRIVING",
        status="VIOLATION",
        warnings=None,
    )

    return SimpleNamespace(
        id=10,
        audit_started_at=started,
        audit_ended_at=ended,
        overall_status="VIOLATION",
        coverage_status="DECLARED",
        coverage_verified=False,
        history_complete=False,
        warnings=None,
        violations=[violation],
        rule_evaluations=[evaluation],
    )


def test_builds_audit_completion_event():
    events, warnings = build_audit_timeline_events([make_audit()])

    completed = [
        event for event in events
        if event["event_type"] == "AUDIT_COMPLETED"
    ]

    assert len(completed) == 1
    assert completed[0]["audit_id"] == 10
    assert completed[0]["audit_status"] == "VIOLATION"


def test_builds_violation_event():
    events, _ = build_audit_timeline_events([make_audit()])

    violations = [
        event for event in events
        if event["event_type"] == "VIOLATION_DETECTED"
    ]

    assert len(violations) == 1
    assert violations[0]["rule_code"] == "11_HOUR_DRIVING"
    assert violations[0]["violation"]["observed_seconds"] == 42000


def test_builds_rule_evaluation_event():
    events, _ = build_audit_timeline_events([make_audit()])

    evaluations = [
        event for event in events
        if event["event_type"] == "RULE_EVALUATED"
    ]

    assert len(evaluations) == 1
    assert evaluations[0]["rule_status"] == "VIOLATION"


def test_timeline_events_are_chronological():
    events, _ = build_audit_timeline_events([make_audit()])

    timestamps = [
        event["occurred_at"]
        for event in events
    ]

    assert timestamps == sorted(timestamps)


def test_unverified_history_generates_warning():
    _, warnings = build_audit_timeline_events([make_audit()])

    assert any(
        "history completeness" in warning
        for warning in warnings
    )


def test_unverified_coverage_generates_warning():
    _, warnings = build_audit_timeline_events([make_audit()])

    assert any(
        "coverage is unverified" in warning
        for warning in warnings
    )


def test_parse_warnings_handles_json_list():
    assert parse_warnings('["Warning A", "Warning B"]') == [
        "Warning A",
        "Warning B",
    ]


def test_parse_warnings_handles_plain_text():
    assert parse_warnings("Source data incomplete") == [
        "Source data incomplete"
    ]


def test_parse_warnings_handles_empty_value():
    assert parse_warnings(None) == []