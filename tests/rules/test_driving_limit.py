
from datetime import datetime, timedelta, timezone

import pytest

from app.rules.driving_limit import evaluate_11_hour_driving_limit
from app.schemas.hos_timeline import DutyInterval


START = datetime(2026, 12, 9, 6, 0, tzinfo=timezone.utc)


def make_interval(start, duration_hours, status):
    end = start + timedelta(hours=duration_hours)

    return DutyInterval(
        start_time=start,
        end_time=end,
        status=status,
        duration_seconds=int((end - start).total_seconds()),
    )


def test_exactly_11_hours_driving_is_compliant():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 11, "DRIVING"),
    ]

    result = evaluate_11_hour_driving_limit(
        intervals,
        history_complete=True,
    )

    assert result.status == "COMPLIANT"
    assert len(result.violations) == 0


def test_driving_beyond_11_hours_is_violation():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 12, "DRIVING"),
    ]

    result = evaluate_11_hour_driving_limit(
        intervals,
        history_complete=True,
    )

    assert result.status == "VIOLATION"
    assert len(result.violations) == 1

    assert result.violations[0].occurred_at == (
        START + timedelta(hours=21)
    )


def test_10_hour_rest_split_between_off_duty_and_sleeper():
    intervals = [
        make_interval(START, 5, "OFF_DUTY"),
        make_interval(START + timedelta(hours=5), 5, "SLEEPER_BERTH"),
        make_interval(START + timedelta(hours=10), 11, "DRIVING"),
    ]

    result = evaluate_11_hour_driving_limit(
        intervals,
        history_complete=True,
    )

    assert result.status == "COMPLIANT"


def test_on_duty_interrupts_10_hour_rest():
    intervals = [
        make_interval(START, 5, "OFF_DUTY"),
        make_interval(START + timedelta(hours=5), 1, "ON_DUTY_NOT_DRIVING"),
        make_interval(START + timedelta(hours=6), 5, "OFF_DUTY"),
        make_interval(START + timedelta(hours=11), 11, "DRIVING"),
    ]

    result = evaluate_11_hour_driving_limit(
        intervals,
        history_complete=True,
    )

    assert result.status == "INDETERMINATE"
    assert len(result.warnings) > 0


def test_driving_accumulates_across_on_duty_interruption():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 6, "DRIVING"),
        make_interval(START + timedelta(hours=16), 1, "ON_DUTY_NOT_DRIVING"),
        make_interval(START + timedelta(hours=17), 6, "DRIVING"),
    ]

    result = evaluate_11_hour_driving_limit(
        intervals,
        history_complete=True,
    )

    assert result.status == "VIOLATION"
    assert result.violations[0].occurred_at == (
        START + timedelta(hours=22)
    )

def test_incomplete_history_returns_indeterminate():
    intervals = [
        make_interval(START, 5, "DRIVING"),
    ]

    result = evaluate_11_hour_driving_limit(
        intervals,
        history_complete=False,
    )

    assert result.status == "INDETERMINATE"
    assert len(result.warnings) > 0


def test_empty_timeline_returns_indeterminate():
    result = evaluate_11_hour_driving_limit(
        [],
        history_complete=True,
    )

    assert result.status == "INDETERMINATE"

def test_missing_interval_does_not_combine_rest_periods():
    intervals = [
        make_interval(START, 5, "OFF_DUTY"),

        # One-hour gap in the recorded timeline.

        make_interval(
            START + timedelta(hours=6),
            5,
            "SLEEPER_BERTH",
        ),
        make_interval(
            START + timedelta(hours=11),
            11,
            "DRIVING",
        ),
    ]

    result = evaluate_11_hour_driving_limit(
        intervals,
        history_complete=True,
    )

    assert result.status == "INDETERMINATE"
    assert len(result.warnings) > 0


def test_missing_interval_after_rest_prevents_compliance_conclusion():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),

        # One-hour gap after qualifying rest.

        make_interval(
            START + timedelta(hours=11),
            10,
            "DRIVING",
        ),
    ]

    result = evaluate_11_hour_driving_limit(
        intervals,
        history_complete=True,
    )

    assert result.status == "INDETERMINATE"
    assert len(result.warnings) > 0
