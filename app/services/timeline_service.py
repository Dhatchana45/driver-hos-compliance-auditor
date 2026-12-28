
from collections import defaultdict
from datetime import datetime, timezone

from app.models.hos_event import HOSEvent
from app.schemas.hos_timeline import DutyInterval


def _validate_aware_datetime(value: datetime, field_name: str):
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must include timezone information.")


def reconstruct_timeline(
    events: list[HOSEvent],
    as_of: datetime,
) -> list[DutyInterval]:

    _validate_aware_datetime(as_of, "as_of")

    as_of_utc = as_of.astimezone(timezone.utc)

    if not events:
        return []

    # Group events by their normalized UTC timestamp.
    events_by_timestamp = defaultdict(list)

    for event in events:
        _validate_aware_datetime(event.event_time, "event_time")

        timestamp = event.event_time.astimezone(timezone.utc)

        if timestamp <= as_of_utc:
            events_by_timestamp[timestamp].append(event)

    timestamps = sorted(events_by_timestamp.keys())

    intervals = []

    for index, timestamp in enumerate(timestamps):

        grouped_events = events_by_timestamp[timestamp]

        # Determine whether this timestamp has an unambiguous status.
        statuses = {event.status for event in grouped_events}

        if len(statuses) > 1:
            # Do not invent a duty status for conflicting events.
            continue

        status = next(iter(statuses))

        # Determine the next event timestamp or audit endpoint.
        if index + 1 < len(timestamps):
            end_time = timestamps[index + 1]
        else:
            end_time = as_of_utc

        if end_time <= timestamp:
            continue

        duration_seconds = int(
            (end_time - timestamp).total_seconds()
        )

        intervals.append(
            DutyInterval(
                start_time=timestamp,
                end_time=end_time,
                status=status,
                duration_seconds=duration_seconds,
            )
        )

    return intervals


def validate_timeline_data(
    events: list[HOSEvent],
    as_of: datetime,
) -> list[str]:

    _validate_aware_datetime(as_of, "as_of")

    warnings = []
    as_of_utc = as_of.astimezone(timezone.utc)

    eligible_events = []
    future_events = []

    for event in events:
        _validate_aware_datetime(event.event_time, "event_time")

        event_time = event.event_time.astimezone(timezone.utc)

        if event_time > as_of_utc:
            future_events.append(event)
        else:
            eligible_events.append(event)

    if future_events:
        warnings.append(
            f"{len(future_events)} event(s) occur after the audit endpoint "
            "and were excluded from this timeline."
        )

    if not eligible_events:
        warnings.append(
            "No events are available within the requested audit period."
        )
        return warnings

    events_by_timestamp = defaultdict(list)

    for event in eligible_events:
        timestamp = event.event_time.astimezone(timezone.utc)
        events_by_timestamp[timestamp].append(event)

    for timestamp, grouped_events in events_by_timestamp.items():

        if len(grouped_events) > 1:
            statuses = {event.status for event in grouped_events}

            if len(statuses) > 1:
                warnings.append(
                    f"Conflicting duty statuses found at "
                    f"{timestamp.isoformat()}. "
                    "The timeline is ambiguous at this timestamp."
                )
            else:
                warnings.append(
                    f"Multiple events with the same duty status found at "
                    f"{timestamp.isoformat()}. Review the source records."
                )

    warnings.append(
        "The first recorded event does not establish that earlier duty "
        "history is available."
    )

    return warnings
