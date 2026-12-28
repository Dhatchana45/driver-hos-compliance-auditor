
from datetime import timedelta, timezone

from app.rules.base import RuleEvaluation, RuleViolation
from app.schemas.hos_timeline import DutyInterval


DRIVING_LIMIT_SECONDS = 11 * 60 * 60
REQUIRED_REST_SECONDS = 10 * 60 * 60

QUALIFYING_REST_STATUSES = {
    "OFF_DUTY",
    "SLEEPER_BERTH",
}


def evaluate_11_hour_driving_limit(
    intervals: list[DutyInterval],
    history_complete: bool = False,
) -> RuleEvaluation:

    rule_code = "HOS_11_HOUR_DRIVING_LIMIT"

    if not history_complete:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=[
                "Historical duty coverage has not been verified.",
                "The preceding 10-hour qualifying rest period "
                "cannot be established reliably.",
            ],
        )

    if not intervals:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=[
                "No duty intervals are available for evaluation."
            ],
        )

    driving_seconds = 0
    consecutive_rest_seconds = 0
    valid_rest_established = False

    violations = []
    warnings = []

    ordered_intervals = sorted(
        intervals,
        key=lambda item: item.start_time.astimezone(timezone.utc),
    )

    # Step 1: Validate interval durations.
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

    # Step 2: Detect gaps and overlapping intervals.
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
                f"{current_start.isoformat()}. "
                "HOS compliance cannot be established reliably."
            )

        elif current_start < previous_end:
            warnings.append(
                f"Overlapping duty intervals detected between "
                f"{current_start.isoformat()} and "
                f"{previous_end.isoformat()}. "
                "HOS compliance cannot be established reliably."
            )

    if warnings:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=warnings,
        )

    # Step 3: Evaluate the 11-hour driving limit.
    for interval in ordered_intervals:

        start = interval.start_time.astimezone(timezone.utc)
        end = interval.end_time.astimezone(timezone.utc)

        duration = int((end - start).total_seconds())

        if interval.status in QUALIFYING_REST_STATUSES:

            consecutive_rest_seconds += duration

            if consecutive_rest_seconds >= REQUIRED_REST_SECONDS:
                driving_seconds = 0
                valid_rest_established = True

            continue

        # Any non-qualifying status interrupts consecutive rest.
        consecutive_rest_seconds = 0

        if interval.status != "DRIVING":
            continue

        if not valid_rest_established:
            warnings.append(
                "Driving occurred before a qualifying 10-hour "
                "consecutive rest period was established. "
                "The available history cannot establish the "
                "applicable driving allowance."
            )
            continue

        remaining_seconds = (
            DRIVING_LIMIT_SECONDS - driving_seconds
        )

        # Driving beyond the remaining allowance is a violation.
        if remaining_seconds < duration:

            violation_start = start + timedelta(
                seconds=max(remaining_seconds, 0)
            )

            violations.append(
                RuleViolation(
                    rule_code=rule_code,
                    title="11-hour driving limit exceeded",
                    occurred_at=violation_start,
                    limit_seconds=DRIVING_LIMIT_SECONDS,
                    observed_seconds=driving_seconds + duration,
                    description=(
                        "Driving continued beyond the permitted "
                        "11-hour driving allowance."
                    ),
                )
            )

        driving_seconds += duration

    # Step 4: Determine the evaluation result.
    if violations:
        status = "VIOLATION"
    elif warnings:
        status = "INDETERMINATE"
    else:
        status = "COMPLIANT"

    return RuleEvaluation(
        rule_code=rule_code,
        status=status,
        violations=violations,
        warnings=warnings,
    )
