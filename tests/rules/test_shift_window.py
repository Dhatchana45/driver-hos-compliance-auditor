
from datetime import datetime, timedelta, timezone

from app.rules.shift_window import evaluate_14_hour_window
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


def test_driving_within_14_hour_window_is_compliant():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 10, "DRIVING"),
    ]

    result = evaluate_14_hour_window(
        intervals,
        history_complete=True,
    )

    assert result.status == "COMPLIANT"
    assert len(result.violations) == 0


def test_driving_after_14_hour_window_is_violation():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 15, "DRIVING"),
    ]

    result = evaluate_14_hour_window(
        intervals,
        history_complete=True,
    )

    assert result.status == "VIOLATION"
    assert result.violations[0].occurred_at == (
        START + timedelta(hours=24)
    )



def test_off_duty_break_does_not_extend_window():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 4, "DRIVING"),
        make_interval(START + timedelta(hours=14), 9, "OFF_DUTY"),
        make_interval(START + timedelta(hours=23), 2, "DRIVING"),
    ]

    result = evaluate_14_hour_window(
        intervals,
        history_complete=True,
    )

    assert result.status == "VIOLATION"
    assert result.violations[0].occurred_at == (
        START + timedelta(hours=24)
    )


def test_sleeper_berth_and_off_duty_establish_rest():
    intervals = [
        make_interval(START, 5, "OFF_DUTY"),
        make_interval(START + timedelta(hours=5), 5, "SLEEPER_BERTH"),
        make_interval(START + timedelta(hours=10), 10, "DRIVING"),
    ]

    result = evaluate_14_hour_window(
        intervals,
        history_complete=True,
    )

    assert result.status == "COMPLIANT"


def test_new_10_hour_rest_resets_window():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 13, "DRIVING"),
        make_interval(START + timedelta(hours=23), 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=33), 10, "DRIVING"),
    ]

    result = evaluate_14_hour_window(
        intervals,
        history_complete=True,
    )

    assert result.status == "COMPLIANT"


def test_incomplete_history_returns_indeterminate():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=10), 5, "DRIVING"),
    ]

    result = evaluate_14_hour_window(
        intervals,
        history_complete=False,
    )

    assert result.status == "INDETERMINATE"


def test_missing_interval_returns_indeterminate():
    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(START + timedelta(hours=11), 5, "DRIVING"),
    ]

    result = evaluate_14_hour_window(
        intervals,
        history_complete=True,
    )

    assert result.status == "INDETERMINATE"


def test_driving_without_qualifying_rest_is_indeterminate():
    intervals = [
        make_interval(START, 5, "OFF_DUTY"),
        make_interval(START + timedelta(hours=5), 5, "DRIVING"),
    ]

    result = evaluate_14_hour_window(
        intervals,
        history_complete=True,
    )

    assert result.status == "INDETERMINATE"
