
from datetime import timedelta, timezone

from app.rules.base import RuleEvaluation, RuleViolation
from app.schemas.hos_timeline import DutyInterval


SHIFT_WINDOW_SECONDS = 14 * 60 * 60
REQUIRED_REST_SECONDS = 10 * 60 * 60

QUALIFYING_REST_STATUSES = {
    "OFF_DUTY",
    "SLEEPER_BERTH",
}


def evaluate_14_hour_window(
    intervals: list[DutyInterval],
    history_complete: bool = False,
) -> RuleEvaluation:

    rule_code = "HOS_14_HOUR_DRIVING_WINDOW"

    if not history_complete:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=[
                "Historical duty coverage has not been verified.",
                "The beginning of the applicable 14-hour window "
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

    warnings = []
    violations = []

    # Validate interval durations.
    for interval in ordered_intervals:
        start = interval.start_time.astimezone(timezone.utc)
        end = interval.end_time.astimezone(timezone.utc)

        if end <= start:
            warnings.append(
                f"Invalid or zero-length interval detected at "
                f"{start.isoformat()}."
            )

    if warnings:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=warnings,
        )

    # Validate timeline continuity.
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

    shift_start = None
    consecutive_rest_seconds = 0

    for interval in ordered_intervals:

        start = interval.start_time.astimezone(timezone.utc)
        end = interval.end_time.astimezone(timezone.utc)

        duration = int((end - start).total_seconds())

        if interval.status in QUALIFYING_REST_STATUSES:

            consecutive_rest_seconds += duration

            if consecutive_rest_seconds >= REQUIRED_REST_SECONDS:
                # A qualifying 10-hour rest ends the previous shift.
                shift_start = None

            continue

        # A non-qualifying status interrupts consecutive rest.
        if shift_start is None:

            if consecutive_rest_seconds >= REQUIRED_REST_SECONDS:
                # First work activity after qualifying rest.
                shift_start = start

            elif interval.status in {
                "DRIVING",
                "ON_DUTY_NOT_DRIVING",
            }:
                warnings.append(
                    "Work activity occurred without an established "
                    "preceding 10-hour qualifying rest period. "
                    "The 14-hour window cannot be established."
                )

        consecutive_rest_seconds = 0

        if interval.status != "DRIVING":
            continue

        if shift_start is None:
            continue

        window_end = shift_start + timedelta(
            seconds=SHIFT_WINDOW_SECONDS
        )

        if end <= window_end:
            continue

        violation_start = max(start, window_end)

        violations.append(
            RuleViolation(
                rule_code=rule_code,
                title="14-hour driving window exceeded",
                occurred_at=violation_start,
                limit_seconds=SHIFT_WINDOW_SECONDS,
                observed_seconds=int(
                    (violation_start - shift_start).total_seconds()
                ),
                description=(
                    "Driving occurred after the end of the "
                    "14-consecutive-hour driving window."
                ),
            )
        )

    if violations:
        status = "VIOLATION"
    elif warnings:
        status = "INDETERMINATE"
    elif shift_start is None:
        status = "COMPLIANT"
    else:
        status = "COMPLIANT"

    return RuleEvaluation(
        rule_code=rule_code,
        status=status,
        violations=violations,
        warnings=warnings,
    )
