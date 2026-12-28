
from datetime import timedelta, timezone

from app.rules.base import RuleEvaluation
from app.schemas.hos_timeline import DutyInterval


RESTART_REQUIRED_SECONDS = 34 * 60 * 60

QUALIFYING_RESTART_STATUSES = {
    "OFF_DUTY",
    "SLEEPER_BERTH",
}


def find_34_hour_restart(
    intervals: list[DutyInterval],
) -> list:
    """
    Return the UTC completion timestamps of qualifying
    consecutive 34-hour off-duty/sleeper-berth periods.

    Any driving or on-duty interval interrupts the restart.
    """

    ordered_intervals = sorted(
        intervals,
        key=lambda item: item.start_time.astimezone(timezone.utc),
    )

    restart_timestamps = []
    rest_start = None
    previous_end = None

    for interval in ordered_intervals:
        start = interval.start_time.astimezone(timezone.utc)
        end = interval.end_time.astimezone(timezone.utc)

        if end <= start:
            continue

        if (
            previous_end is not None
            and start != previous_end
        ):
            # A missing interval breaks the provable rest period.
            rest_start = None

        if interval.status in QUALIFYING_RESTART_STATUSES:
            if rest_start is None:
                rest_start = start

            rest_duration = int((end - rest_start).total_seconds())

            if rest_duration >= RESTART_REQUIRED_SECONDS:
                completion_time = (
                    rest_start + timedelta(
                        seconds=RESTART_REQUIRED_SECONDS
                    )
                )

                restart_timestamps.append(completion_time)

                # Start tracking the next possible restart after
                # this completed 34-hour period.
                rest_start = completion_time

        else:
            rest_start = None

        previous_end = end

    return restart_timestamps


def evaluate_34_hour_restart(
    intervals: list[DutyInterval],
    history_complete: bool = False,
) -> RuleEvaluation:

    rule_code = "HOS_34_HOUR_RESTART"

    if not history_complete:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=[
                "Historical duty coverage has not been verified.",
                "A complete 34-hour qualifying rest period "
                "cannot be established reliably.",
            ],
        )

    if not intervals:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=["No duty intervals are available for evaluation."],
        )

    ordered_intervals = sorted(
        intervals,
        key=lambda item: item.start_time.astimezone(timezone.utc),
    )

    # Validate intervals and continuity.
    warnings = []

    for interval in ordered_intervals:
        start = interval.start_time.astimezone(timezone.utc)
        end = interval.end_time.astimezone(timezone.utc)

        if end <= start:
            warnings.append(
                f"Invalid or zero-length interval detected at "
                f"{start.isoformat()}."
            )

    for previous, current in zip(
        ordered_intervals,
        ordered_intervals[1:],
    ):
        previous_end = previous.end_time.astimezone(timezone.utc)
        current_start = current.start_time.astimezone(timezone.utc)

        if current_start > previous_end:
            warnings.append(
                f"Missing duty-status history between "
                f"{previous_end.isoformat()} and "
                f"{current_start.isoformat()}."
            )

        elif current_start < previous_end:
            warnings.append(
                f"Overlapping duty intervals detected between "
                f"{current_start.isoformat()} and "
                f"{previous_end.isoformat()}."
            )

    if warnings:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=warnings,
        )

    restart_timestamps = find_34_hour_restart(ordered_intervals)

    if restart_timestamps:
        latest_restart = restart_timestamps[-1]

        return RuleEvaluation(
            rule_code=rule_code,
            status="COMPLIANT",
            warnings=[
                f"Qualifying 34-hour restart completed at "
                f"{latest_restart.isoformat()}."
            ],
        )

    return RuleEvaluation(
        rule_code=rule_code,
        status="COMPLIANT",
        warnings=[
            "No qualifying 34-hour restart was identified "
            "in the supplied timeline."
        ],
    )
