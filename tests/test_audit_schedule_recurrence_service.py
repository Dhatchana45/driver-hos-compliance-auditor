from datetime import datetime, timezone

import pytest

from app.services.audit_schedule_recurrence_service import (
    calculate_next_due_at,
)


UTC = timezone.utc


def test_daily_recurrence():
    current = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)

    result = calculate_next_due_at(current, "DAILY")

    assert result == datetime(2026, 12, 18, 9, 0, tzinfo=UTC)


def test_weekly_recurrence():
    current = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)

    result = calculate_next_due_at(current, "WEEKLY")

    assert result == datetime(2026, 12, 24, 9, 0, tzinfo=UTC)


def test_monthly_recurrence():
    current = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)

    result = calculate_next_due_at(current, "MONTHLY")

    assert result == datetime(2027, 1, 17, 9, 0, tzinfo=UTC)


def test_monthly_recurrence_caps_day_for_short_month():
    current = datetime(2027, 1, 31, 9, 0, tzinfo=UTC)

    result = calculate_next_due_at(current, "MONTHLY")

    assert result == datetime(2027, 2, 28, 9, 0, tzinfo=UTC)


def test_monthly_recurrence_handles_leap_year():
    current = datetime(2028, 1, 31, 9, 0, tzinfo=UTC)

    result = calculate_next_due_at(current, "MONTHLY")

    assert result == datetime(2028, 2, 29, 9, 0, tzinfo=UTC)


def test_rejects_naive_datetime():
    current = datetime(2026, 12, 17, 9, 0)

    with pytest.raises(ValueError, match="timezone"):
        calculate_next_due_at(current, "DAILY")


def test_rejects_unsupported_frequency():
    current = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)

    with pytest.raises(ValueError, match="Unsupported"):
        calculate_next_due_at(current, "YEARLY")
