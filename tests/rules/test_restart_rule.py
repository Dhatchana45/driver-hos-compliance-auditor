
from datetime import datetime, timedelta, timezone

from app.rules.restart_rule import evaluate_34_hour_restart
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


def test_exactly_34_hours_off_duty_establishes_restart():
    intervals = [
        make_interval(START, 34, "OFF_DUTY"),
    ]

    result = evaluate_34_hour_restart(
        intervals,
        history_complete=True,
    )

    assert result.status == "COMPLIANT"
    assert any("34-hour" in warning for warning in result.warnings)


def test_more_than_34_hours_off_duty_establishes_restart():
    intervals = [
        make_interval(START, 36, "OFF_DUTY"),
    ]

    result = evaluate_34_hour_restart(
        intervals,
        history_complete=True,
    )

    assert result.status == "COMPLIANT"
    assert any("34-hour" in warning for warning in result.warnings)


def test_off_duty_and_sleeper_berth_can_be_combined():
    intervals = [
        make_interval(START, 17, "OFF_DUTY"),
        make_interval(
            START + timedelta(hours=17),
            17,
            "SLEEPER_BERTH",
        ),
    ]

    result = evaluate_34_hour_restart(
        intervals,
        history_complete=True,
    )

    assert result.status == "COMPLIANT"
    assert any("34-hour" in warning for warning in result.warnings)


def test_33_hours_does_not_establish_restart():
    intervals = [
        make_interval(START, 33, "OFF_DUTY"),
    ]

    result = evaluate_34_hour_restart(
        intervals,
        history_complete=True,
    )

    assert result.status == "COMPLIANT"
    assert any("No qualifying" in warning for warning in result.warnings)


def test_on_duty_activity_interrupts_restart():
    intervals = [
        make_interval(START, 20, "OFF_DUTY"),
        make_interval(
            START + timedelta(hours=20),
            1,
            "ON_DUTY_NOT_DRIVING",
        ),
        make_interval(
            START + timedelta(hours=21),
            20,
            "OFF_DUTY",
        ),
    ]

    result = evaluate_34_hour_restart(
        intervals,
        history_complete=True,
    )

    assert result.status == "COMPLIANT"
    assert any("No qualifying" in warning for warning in result.warnings)


def test_driving_interrupts_restart():
    intervals = [
        make_interval(START, 20, "OFF_DUTY"),
        make_interval(
            START + timedelta(hours=20),
            1,
            "DRIVING",
        ),
        make_interval(
            START + timedelta(hours=21),
            20,
            "OFF_DUTY",
        ),
    ]

    result = evaluate_34_hour_restart(
        intervals,
        history_complete=True,
    )

    assert result.status == "COMPLIANT"
    assert any("No qualifying" in warning for warning in result.warnings)


def test_incomplete_history_returns_indeterminate():
    intervals = [
        make_interval(START, 40, "OFF_DUTY"),
    ]

    result = evaluate_34_hour_restart(
        intervals,
        history_complete=False,
    )

    assert result.status == "INDETERMINATE"


def test_missing_interval_returns_indeterminate():
    intervals = [
        make_interval(START, 20, "OFF_DUTY"),
        make_interval(
            START + timedelta(hours=21),
            20,
            "OFF_DUTY",
        ),
    ]

    result = evaluate_34_hour_restart(
        intervals,
        history_complete=True,
    )

    assert result.status == "INDETERMINATE"
