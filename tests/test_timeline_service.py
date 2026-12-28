
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.services.timeline_service import (
    reconstruct_timeline,
    validate_timeline_data,
)


def make_event(event_id, timestamp, status):
    """Create an in-memory HOS event for testing."""
    return SimpleNamespace(
        id=event_id,
        event_id=f"EVT-{event_id}",
        event_time=timestamp,
        status=status,
    )


@pytest.fixture
def sample_events():
    return [
        make_event(
            1,
            datetime(2026, 12, 9, 6, 0, tzinfo=timezone.utc),
            "OFF_DUTY",
        ),
        make_event(
            2,
            datetime(2026, 12, 9, 16, 0, tzinfo=timezone.utc),
            "DRIVING",
        ),
        make_event(
            3,
            datetime(2026, 12, 9, 20, 0, tzinfo=timezone.utc),
            "ON_DUTY_NOT_DRIVING",
        ),
    ]


def test_normal_timeline_reconstruction(sample_events):
    as_of = datetime(2026, 12, 9, 22, 0, tzinfo=timezone.utc)

    intervals = reconstruct_timeline(sample_events, as_of)

    assert len(intervals) == 3

    assert intervals[0].status == "OFF_DUTY"
    assert intervals[0].duration_seconds == 36000

    assert intervals[1].status == "DRIVING"
    assert intervals[1].duration_seconds == 14400

    assert intervals[2].status == "ON_DUTY_NOT_DRIVING"
    assert intervals[2].duration_seconds == 7200


def test_events_are_sorted_chronologically():
    events = [
        make_event(
            3,
            datetime(2026, 12, 9, 20, 0, tzinfo=timezone.utc),
            "ON_DUTY_NOT_DRIVING",
        ),
        make_event(
            1,
            datetime(2026, 12, 9, 6, 0, tzinfo=timezone.utc),
            "OFF_DUTY",
        ),
        make_event(
            2,
            datetime(2026, 12, 9, 16, 0, tzinfo=timezone.utc),
            "DRIVING",
        ),
    ]

    as_of = datetime(2026, 12, 9, 22, 0, tzinfo=timezone.utc)

    intervals = reconstruct_timeline(events, as_of)

    assert [interval.status for interval in intervals] == [
        "OFF_DUTY",
        "DRIVING",
        "ON_DUTY_NOT_DRIVING",
    ]


def test_empty_event_list():
    as_of = datetime(2026, 12, 9, 22, 0, tzinfo=timezone.utc)

    intervals = reconstruct_timeline([], as_of)

    assert intervals == []


def test_naive_as_of_is_rejected(sample_events):
    as_of = datetime(2026, 12, 9, 22, 0)

    with pytest.raises(ValueError, match="timezone"):
        reconstruct_timeline(sample_events, as_of)


def test_same_timestamp_same_status_warning():
    timestamp = datetime(2026, 12, 9, 6, 0, tzinfo=timezone.utc)

    events = [
        make_event(1, timestamp, "OFF_DUTY"),
        make_event(2, timestamp, "OFF_DUTY"),
    ]

    warnings = validate_timeline_data(
        events,
        datetime(2026, 12, 9, 22, 0, tzinfo=timezone.utc),
    )

    assert any(
        "Multiple events with the same duty status" in warning
        for warning in warnings
    )


def test_conflicting_statuses_at_same_timestamp():
    timestamp = datetime(2026, 12, 9, 6, 0, tzinfo=timezone.utc)

    events = [
        make_event(1, timestamp, "OFF_DUTY"),
        make_event(2, timestamp, "DRIVING"),
    ]

    warnings = validate_timeline_data(
        events,
        datetime(2026, 12, 9, 22, 0, tzinfo=timezone.utc),
    )

    assert any(
        "Conflicting duty statuses" in warning
        for warning in warnings
    )


def test_future_event_is_flagged():
    events = [
        make_event(
            1,
            datetime(2026, 12, 9, 6, 0, tzinfo=timezone.utc),
            "OFF_DUTY",
        ),
        make_event(
            2,
            datetime(2026, 12, 10, 6, 0, tzinfo=timezone.utc),
            "DRIVING",
        ),
    ]

    as_of = datetime(2026, 12, 9, 22, 0, tzinfo=timezone.utc)

    warnings = validate_timeline_data(events, as_of)

    assert any(
        "occur after the audit endpoint" in warning
        for warning in warnings
    )


def test_first_event_history_warning(sample_events):
    warnings = validate_timeline_data(
        sample_events,
        datetime(2026, 12, 9, 22, 0, tzinfo=timezone.utc),
    )

    assert any(
        "first recorded event" in warning
        for warning in warnings
    )


def test_zero_length_intervals_are_not_created():
    timestamp = datetime(2026, 12, 9, 6, 0, tzinfo=timezone.utc)

    events = [
        make_event(1, timestamp, "OFF_DUTY"),
        make_event(2, timestamp, "DRIVING"),
    ]

    intervals = reconstruct_timeline(
        events,
        datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc),
    )

    assert all(
        interval.end_time > interval.start_time
        for interval in intervals
    )

def test_conflicting_timestamp_creates_ambiguous_gap():
    t1 = datetime(2026, 12, 9, 6, 0, tzinfo=timezone.utc)
    t2 = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)
    t3 = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)

    events = [
        make_event(1, t1, "OFF_DUTY"),
        make_event(2, t2, "DRIVING"),
        make_event(3, t2, "ON_DUTY_NOT_DRIVING"),
        make_event(4, t3, "OFF_DUTY"),
    ]

    as_of = datetime(2026, 12, 9, 14, 0, tzinfo=timezone.utc)

    intervals = reconstruct_timeline(events, as_of)

    # The first interval ends at the conflicting timestamp.
    assert intervals[0].start_time == t1
    assert intervals[0].end_time == t2
    assert intervals[0].status == "OFF_DUTY"

    # The ambiguous period must not be assigned a duty status.
    assert intervals[1].start_time == t3
    assert intervals[1].end_time == as_of
    assert intervals[1].status == "OFF_DUTY"


def test_same_status_timestamp_is_consolidated():
    timestamp = datetime(2026, 12, 9, 6, 0, tzinfo=timezone.utc)

    events = [
        make_event(1, timestamp, "OFF_DUTY"),
        make_event(2, timestamp, "OFF_DUTY"),
    ]

    as_of = datetime(2026, 12, 9, 10, 0, tzinfo=timezone.utc)

    intervals = reconstruct_timeline(events, as_of)

    assert len(intervals) == 1
    assert intervals[0].status == "OFF_DUTY"
    assert intervals[0].duration_seconds == 14400

from zoneinfo import ZoneInfo


def test_different_offsets_represent_same_instant():
    chicago = ZoneInfo("America/Chicago")

    events = [
        make_event(
            1,
            datetime(2026, 12, 9, 0, 0, tzinfo=chicago),
            "OFF_DUTY",
        ),
        make_event(
            2,
            datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc),
            "DRIVING",
        ),
    ]

    as_of = datetime(2026, 12, 9, 18, 0, tzinfo=timezone.utc)

    intervals = reconstruct_timeline(events, as_of)

    assert len(intervals) == 2
    assert intervals[0].duration_seconds == 21600
    assert intervals[1].duration_seconds == 21600


def test_spring_daylight_saving_transition():
    chicago = ZoneInfo("America/Chicago")

    events = [
        make_event(
            1,
            datetime(2026, 3, 8, 0, 0, tzinfo=chicago),
            "OFF_DUTY",
        ),
        make_event(
            2,
            datetime(2026, 3, 8, 4, 0, tzinfo=chicago),
            "DRIVING",
        ),
    ]

    as_of = datetime(2026, 3, 8, 6, 0, tzinfo=chicago)

    intervals = reconstruct_timeline(events, as_of)

    # Local clock advances from 00:00 CST to 04:00 CDT.
    # Only three actual hours have elapsed.
    assert intervals[0].duration_seconds == 10800
    assert intervals[1].duration_seconds == 7200


def test_fall_daylight_saving_transition():
    chicago = ZoneInfo("America/Chicago")

    events = [
        make_event(
            1,
            datetime(2026, 11, 1, 0, 0, tzinfo=chicago),
            "OFF_DUTY",
        ),
        make_event(
            2,
            datetime(2026, 11, 1, 4, 0, tzinfo=chicago),
            "DRIVING",
        ),
    ]

    as_of = datetime(2026, 11, 1, 6, 0, tzinfo=chicago)

    intervals = reconstruct_timeline(events, as_of)

    # Local clock moves backward, but five actual hours elapse.
    assert intervals[0].duration_seconds == 18000
    assert intervals[1].duration_seconds == 7200
def test_event_exactly_at_as_of_creates_no_zero_length_interval():
    as_of = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)

    events = [
        make_event(
            1,
            datetime(2026, 12, 9, 8, 0, tzinfo=timezone.utc),
            "OFF_DUTY",
        ),
        make_event(
            2,
            as_of,
            "DRIVING",
        ),
    ]

    intervals = reconstruct_timeline(events, as_of)

    assert len(intervals) == 1
    assert intervals[0].status == "OFF_DUTY"
    assert intervals[0].duration_seconds == 14400


def test_future_events_do_not_create_intervals():
    events = [
        make_event(
            1,
            datetime(2026, 12, 9, 8, 0, tzinfo=timezone.utc),
            "OFF_DUTY",
        ),
        make_event(
            2,
            datetime(2026, 12, 9, 14, 0, tzinfo=timezone.utc),
            "DRIVING",
        ),
    ]

    as_of = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)

    intervals = reconstruct_timeline(events, as_of)

    assert len(intervals) == 1
    assert intervals[0].end_time == as_of
    assert intervals[0].duration_seconds == 14400


def test_naive_event_timestamp_is_rejected():
    events = [
        make_event(
            1,
            datetime(2026, 12, 9, 8, 0),
            "OFF_DUTY",
        ),
    ]

    as_of = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)

    with pytest.raises(ValueError, match="event_time must include timezone"):
        reconstruct_timeline(events, as_of)
