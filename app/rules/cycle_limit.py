
from datetime import timedelta, timezone

from app.rules.base import RuleEvaluation, RuleViolation
from app.schemas.hos_timeline import DutyInterval
from app.rules.restart_rule import find_34_hour_restart


CYCLE_LIMITS = {
    "60_7": {
        "limit_seconds": 60 * 60 * 60,
        "window_days": 7,
    },
    "70_8": {
        "limit_seconds": 70 * 60 * 60,
        "window_days": 8,
    },
}

ON_DUTY_STATUSES = {
    "DRIVING",
    "ON_DUTY_NOT_DRIVING",
}


def evaluate_cycle_limit(
    intervals: list[DutyInterval],
    cycle_type: str,
    history_complete: bool = False,
) -> RuleEvaluation:

    rule_code = "HOS_CYCLE_LIMIT"

    if cycle_type not in CYCLE_LIMITS:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=[f"Unsupported cycle type: {cycle_type}."],
        )

    if not history_complete:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=[
                "Historical duty coverage has not been verified.",
                "The complete rolling cycle window cannot be established.",
            ],
        )

    if not intervals:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=["No duty intervals are available for evaluation."],
        )

    cycle_config = CYCLE_LIMITS[cycle_type]
    limit_seconds = cycle_config["limit_seconds"]
    window_days = cycle_config["window_days"]

    ordered_intervals = sorted(
        intervals,
        key=lambda item: item.start_time.astimezone(timezone.utc),
    )

    warnings = []

    # Validate durations.
    for interval in ordered_intervals:
        start = interval.start_time.astimezone(timezone.utc)
        end = interval.end_time.astimezone(timezone.utc)

        if end <= start:
            warnings.append(
                f"Invalid or zero-length interval at {start.isoformat()}."
            )

    # Validate continuity.
    for previous, current in zip(
        ordered_intervals,
        ordered_intervals[1:],
    ):
        previous_end = previous.end_time.astimezone(timezone.utc)
        current_start = current.start_time.astimezone(timezone.utc)

        if current_start > previous_end:
            warnings.append(
                f"Missing duty history between {previous_end.isoformat()} "
                f"and {current_start.isoformat()}."
            )
        elif current_start < previous_end:
            warnings.append(
                f"Overlapping duty intervals between "
                f"{current_start.isoformat()} and {previous_end.isoformat()}."
            )

    if warnings:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=warnings,
        )

    # Identify completed 34-hour restart timestamps.
    restart_timestamps = find_34_hour_restart(ordered_intervals)

    violations = []

    # Evaluate the cycle at every on-duty interval endpoint.
    for interval in ordered_intervals:
        if interval.status not in ON_DUTY_STATUSES:
            continue

        start = interval.start_time.astimezone(timezone.utc)
        end = interval.end_time.astimezone(timezone.utc)

        # Only the most recent completed restart before this endpoint
        # applies to the current cycle.
        applicable_restarts = [
            restart
            for restart in restart_timestamps
            if restart <= end
        ]

        latest_restart = (
            applicable_restarts[-1]
            if applicable_restarts
            else None
        )

        window_start = end - timedelta(days=window_days)

        if latest_restart is not None:
            window_start = max(window_start, latest_restart)

        cycle_seconds = 0

        for previous in ordered_intervals:
            if previous.status not in ON_DUTY_STATUSES:
                continue

            previous_start = (
                previous.start_time.astimezone(timezone.utc)
            )
            previous_end = (
                previous.end_time.astimezone(timezone.utc)
            )

            overlap_start = max(previous_start, window_start)
            overlap_end = min(previous_end, end)

            if overlap_end > overlap_start:
                cycle_seconds += int(
                    (overlap_end - overlap_start).total_seconds()
                )

        if cycle_seconds <= limit_seconds:
            continue

        # Determine when the applicable cycle allowance was exceeded.
        excess_seconds = cycle_seconds - limit_seconds

        violation_start = end - timedelta(seconds=excess_seconds)

        violations.append(
            RuleViolation(
                rule_code=rule_code,
                title=f"{cycle_type.replace('_', '/')} cycle limit exceeded",
                occurred_at=violation_start,
                limit_seconds=limit_seconds,
                observed_seconds=cycle_seconds,
                description=(
                    f"On-duty time exceeded the {cycle_type.replace('_', '/')}"
                    " rolling cycle limit."
                ),
            )
        )

    # Keep only the first occurrence of each violation timestamp.
    unique_violations = {
        violation.occurred_at: violation
        for violation in violations
    }

    violations = list(unique_violations.values())

    return RuleEvaluation(
        rule_code=rule_code,
        status="VIOLATION" if violations else "COMPLIANT",
        violations=violations,
        warnings=warnings,
    )
