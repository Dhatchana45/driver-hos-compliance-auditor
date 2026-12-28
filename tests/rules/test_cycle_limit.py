
from datetime import datetime, timedelta, timezone

from app.rules.cycle_limit import evaluate_cycle_limit
from app.schemas.hos_timeline import DutyInterval


START = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)


def make_interval(start, duration_hours, status):
    end = start + timedelta(hours=duration_hours)

    return DutyInterval(
        start_time=start,
        end_time=end,
        status=status,
        duration_seconds=int((end - start).total_seconds()),
    )


def test_exactly_70_hours_is_compliant():
    intervals = [
        make_interval(START, 70, "ON_DUTY_NOT_DRIVING"),
    ]

    result = evaluate_cycle_limit(
        intervals, "70_8", history_complete=True
    )

    assert result.status == "COMPLIANT"
    assert result.violations == []


def test_exceeding_70_hour_cycle_is_violation():
    intervals = [
        make_interval(START, 71, "ON_DUTY_NOT_DRIVING"),
    ]

    result = evaluate_cycle_limit(
        intervals, "70_8", history_complete=True
    )

    assert result.status == "VIOLATION"
    assert len(result.violations) >= 1


def test_exactly_60_hours_is_compliant():
    intervals = [
        make_interval(START, 60, "ON_DUTY_NOT_DRIVING"),
    ]

    result = evaluate_cycle_limit(
        intervals, "60_7", history_complete=True
    )

    assert result.status == "COMPLIANT"


def test_exceeding_60_hour_cycle_is_violation():
    intervals = [
        make_interval(START, 61, "ON_DUTY_NOT_DRIVING"),
    ]

    result = evaluate_cycle_limit(
        intervals, "60_7", history_complete=True
    )

    assert result.status == "VIOLATION"


def test_driving_and_on_duty_time_both_count():
    intervals = [
        make_interval(START, 40, "DRIVING"),
        make_interval(
            START + timedelta(hours=40),
            31,
            "ON_DUTY_NOT_DRIVING",
        ),
    ]

    result = evaluate_cycle_limit(
        intervals, "70_8", history_complete=True
    )

    assert result.status == "VIOLATION"


def test_off_duty_time_does_not_count_toward_cycle():
    intervals = [
        make_interval(START, 40, "ON_DUTY_NOT_DRIVING"),
        make_interval(
            START + timedelta(hours=40),
            10,
            "OFF_DUTY",
        ),
        make_interval(
            START + timedelta(hours=50),
            30,
            "ON_DUTY_NOT_DRIVING",
        ),
    ]

    result = evaluate_cycle_limit(
        intervals, "70_8", history_complete=True
    )

    assert result.status == "COMPLIANT"


def test_incomplete_history_returns_indeterminate():
    intervals = [
        make_interval(START, 40, "DRIVING"),
    ]

    result = evaluate_cycle_limit(
        intervals, "70_8", history_complete=False
    )

    assert result.status == "INDETERMINATE"


def test_missing_interval_returns_indeterminate():
    intervals = [
        make_interval(START, 30, "ON_DUTY_NOT_DRIVING"),
        make_interval(
            START + timedelta(hours=31),
            20,
            "DRIVING",
        ),
    ]

    result = evaluate_cycle_limit(
        intervals, "70_8", history_complete=True
    )

    assert result.status == "INDETERMINATE"


def test_unsupported_cycle_type_returns_indeterminate():
    intervals = [
        make_interval(START, 10, "DRIVING"),
    ]

    result = evaluate_cycle_limit(
        intervals, "50_6", history_complete=True
    )

    assert result.status == "INDETERMINATE"

def test_34_hour_restart_resets_cycle_counter():
    intervals = [
        make_interval(START, 60, "ON_DUTY_NOT_DRIVING"),
        make_interval(
            START + timedelta(hours=60),
            34,
            "OFF_DUTY",
        ),
        make_interval(
            START + timedelta(hours=94),
            60,
            "ON_DUTY_NOT_DRIVING",
        ),
    ]

    result = evaluate_cycle_limit(
        intervals,
        "70_8",
        history_complete=True,
    )

    assert result.status == "COMPLIANT"
    assert result.violations == []


def test_33_hour_rest_does_not_reset_cycle():
    intervals = [
        make_interval(START, 60, "ON_DUTY_NOT_DRIVING"),
        make_interval(
            START + timedelta(hours=60),
            33,
            "OFF_DUTY",
        ),
        make_interval(
            START + timedelta(hours=93),
            11,
            "ON_DUTY_NOT_DRIVING",
        ),
    ]

    result = evaluate_cycle_limit(
        intervals,
        "70_8",
        history_complete=True,
    )

    assert result.status == "VIOLATION"


def test_sleeper_berth_and_off_duty_combined_restart_cycle():
    intervals = [
        make_interval(START, 60, "ON_DUTY_NOT_DRIVING"),
        make_interval(
            START + timedelta(hours=60),
            17,
            "OFF_DUTY",
        ),
        make_interval(
            START + timedelta(hours=77),
            17,
            "SLEEPER_BERTH",
        ),
        make_interval(
            START + timedelta(hours=94),
            60,
            "ON_DUTY_NOT_DRIVING",
        ),
    ]

    result = evaluate_cycle_limit(
        intervals,
        "70_8",
        history_complete=True,
    )

    assert result.status == "COMPLIANT"
    assert result.violations == []
