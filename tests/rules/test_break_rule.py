
from datetime import datetime, timedelta, timezone

from app.rules.break_rule import evaluate_30_minute_break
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


def make_interval_minutes(start, duration_minutes, status):
    end = start + timedelta(minutes=duration_minutes)

    return DutyInterval(
        start_time=start,
        end_time=end,
        status=status,
        duration_seconds=int((end - start).total_seconds()),
    )


def test_exactly_8_hours_driving_is_compliant():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 8, "DRIVING"),
    ]

    result = evaluate_30_minute_break(intervals, history_complete=True)

    assert result.status == "COMPLIANT"
    assert len(result.violations) == 0


def test_driving_beyond_8_hours_without_break_is_violation():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 9, "DRIVING"),
    ]

    result = evaluate_30_minute_break(intervals, history_complete=True)

    assert result.status == "VIOLATION"
    assert result.violations[0].occurred_at == (
        START + timedelta(hours=18)
    )


def test_30_minute_off_duty_break_resets_driving_counter():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 8, "DRIVING"),
        make_interval_minutes(
            START + timedelta(hours=18), 30, "OFF_DUTY"
        ),
        make_interval(START + timedelta(hours=18, minutes=30), 8, "DRIVING"),
    ]

    result = evaluate_30_minute_break(intervals, history_complete=True)

    assert result.status == "COMPLIANT"


def test_sleeper_berth_break_resets_driving_counter():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 8, "DRIVING"),
        make_interval_minutes(
            START + timedelta(hours=18), 30, "SLEEPER_BERTH"
        ),
        make_interval(START + timedelta(hours=18, minutes=30), 8, "DRIVING"),
    ]

    result = evaluate_30_minute_break(intervals, history_complete=True)

    assert result.status == "COMPLIANT"


def test_on_duty_not_driving_break_resets_driving_counter():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 8, "DRIVING"),
        make_interval_minutes(
            START + timedelta(hours=18), 30, "ON_DUTY_NOT_DRIVING"
        ),
        make_interval(START + timedelta(hours=18, minutes=30), 8, "DRIVING"),
    ]

    result = evaluate_30_minute_break(intervals, history_complete=True)

    assert result.status == "COMPLIANT"


def test_break_shorter_than_30_minutes_does_not_reset_counter():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 8, "DRIVING"),
        make_interval_minutes(
            START + timedelta(hours=18), 29, "OFF_DUTY"
        ),
        make_interval_minutes(
            START + timedelta(hours=18, minutes=29), 1, "DRIVING"
        ),
    ]

    result = evaluate_30_minute_break(intervals, history_complete=True)

    assert result.status == "VIOLATION"
    assert result.violations[0].occurred_at == (
        START + timedelta(hours=18, minutes=29)
    )


def test_interrupted_break_does_not_reset_counter():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 8, "DRIVING"),
        make_interval_minutes(
            START + timedelta(hours=18), 15, "OFF_DUTY"
        ),
        make_interval_minutes(
            START + timedelta(hours=18, minutes=15), 1, "DRIVING"
        ),
        make_interval_minutes(
            START + timedelta(hours=18, minutes=16), 15, "OFF_DUTY"
        ),
        make_interval_minutes(
            START + timedelta(hours=18, minutes=31), 1, "DRIVING"
        ),
    ]

    result = evaluate_30_minute_break(intervals, history_complete=True)

    assert result.status == "VIOLATION"


def test_incomplete_history_returns_indeterminate():
    intervals = [
        make_interval(START, 8, "DRIVING"),
    ]

    result = evaluate_30_minute_break(intervals, history_complete=False)

    assert result.status == "INDETERMINATE"


def test_missing_interval_returns_indeterminate():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=11), 9, "DRIVING"),
    ]

    result = evaluate_30_minute_break(intervals, history_complete=True)

    assert result.status == "INDETERMINATE"
