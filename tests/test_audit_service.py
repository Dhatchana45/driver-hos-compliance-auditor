
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.services.audit_service import evaluate_driver_hos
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


def make_driver():
    return SimpleNamespace(
        id=1,
        driver_code="DRV-001",
        full_name="John Smith",
        carrier_name="ABC Transport",
        cycle_type="70_8",
    )


def test_incomplete_history_returns_indeterminate_audit():
    driver = make_driver()

    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(
            START + timedelta(hours=10),
            5,
            "DRIVING",
        ),
    ]

    result = evaluate_driver_hos(
        driver,
        intervals,
        START + timedelta(hours=15),
        history_complete=False,
    )

    assert result["overall_status"] == "INDETERMINATE"
    assert result["total_rules_evaluated"] == 5
    assert result["total_violations"] == 0


def test_all_five_rules_are_evaluated():
    driver = make_driver()

    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(
            START + timedelta(hours=10),
            5,
            "DRIVING",
        ),
    ]

    result = evaluate_driver_hos(
        driver,
        intervals,
        START + timedelta(hours=15),
        history_complete=True,
    )

    assert len(result["rules"]) == 5

    rule_codes = {
        rule["rule_code"]
        for rule in result["rules"]
    }

    assert rule_codes == {
        "HOS_11_HOUR_DRIVING_LIMIT",
        "HOS_14_HOUR_DRIVING_WINDOW",
        "HOS_30_MINUTE_BREAK",
        "HOS_CYCLE_LIMIT",
        "HOS_34_HOUR_RESTART",
    }


def test_confirmed_violation_is_preserved():
    driver = make_driver()

    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(
            START + timedelta(hours=10),
            12,
            "DRIVING",
        ),
    ]

    result = evaluate_driver_hos(
        driver,
        intervals,
        START + timedelta(hours=22),
        history_complete=True,
    )

    assert result["overall_status"] == "VIOLATION"
    assert result["total_violations"] >= 1


def test_empty_timeline_returns_indeterminate():
    driver = make_driver()

    result = evaluate_driver_hos(
        driver,
        [],
        START,
        history_complete=True,
    )

    assert result["overall_status"] == "INDETERMINATE"
    assert result["total_violations"] == 0


def test_naive_as_of_datetime_is_rejected():
    driver = make_driver()

    try:
        evaluate_driver_hos(
            driver,
            [],
            datetime(2026, 12, 1),
            history_complete=False,
        )
    except ValueError as exc:
        assert "timezone" in str(exc)
    else:
        raise AssertionError("Expected ValueError for naive datetime.")


def test_audit_contains_driver_information():
    driver = make_driver()

    intervals = [
        make_interval(START, 10, "OFF_DUTY"),
        make_interval(
            START + timedelta(hours=10),
            2,
            "DRIVING",
        ),
    ]

    result = evaluate_driver_hos(
        driver,
        intervals,
        START + timedelta(hours=12),
        history_complete=True,
    )

    assert result["driver_id"] == 1
    assert result["driver_code"] == "DRV-001"
    assert result["driver_name"] == "John Smith"
    assert result["carrier_name"] == "ABC Transport"
    assert result["cycle_type"] == "70_8"
