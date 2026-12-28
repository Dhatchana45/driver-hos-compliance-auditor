
from datetime import timedelta, timezone

from app.rules.base import RuleEvaluation, RuleViolation
from app.schemas.hos_timeline import DutyInterval


BREAK_THRESHOLD_SECONDS = 8 * 60 * 60
REQUIRED_BREAK_SECONDS = 30 * 60

QUALIFYING_BREAK_STATUSES = {
    "OFF_DUTY",
    "SLEEPER_BERTH",
    "ON_DUTY_NOT_DRIVING",
}


def evaluate_30_minute_break(
    intervals: list[DutyInterval],
    history_complete: bool = False,
) -> RuleEvaluation:

    rule_code = "HOS_30_MINUTE_BREAK"

    if not history_complete:
        return RuleEvaluation(
            rule_code=rule_code,
            status="INDETERMINATE",
            warnings=[
                "Historical duty coverage has not been verified.",
                "The preceding driving and break history cannot "
                "be established reliably.",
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

    # Step 2: Validate timeline continuity.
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

    driving_seconds = 0
    consecutive_break_seconds = 0

    for interval in ordered_intervals:
        start = interval.start_time.astimezone(timezone.utc)
        end = interval.end_time.astimezone(timezone.utc)

        duration = int((end - start).total_seconds())

        if interval.status in QUALIFYING_BREAK_STATUSES:
            consecutive_break_seconds += duration

            if consecutive_break_seconds >= REQUIRED_BREAK_SECONDS:
                # A qualifying break resets the driving counter.
                driving_seconds = 0

            continue

        # Driving interrupts a consecutive qualifying break.
        consecutive_break_seconds = 0

        if interval.status == "DRIVING":
            remaining_seconds = (
                BREAK_THRESHOLD_SECONDS - driving_seconds
            )

            if remaining_seconds < duration:
                violation_start = start + timedelta(
                    seconds=max(remaining_seconds, 0)
                )

                violations.append(
                    RuleViolation(
                        rule_code=rule_code,
                        title="30-minute break required",
                        occurred_at=violation_start,
                        limit_seconds=BREAK_THRESHOLD_SECONDS,
                        observed_seconds=(
                            driving_seconds + duration
                        ),
                        description=(
                            "Driving continued beyond 8 cumulative "
                            "hours without a qualifying 30-minute "
                            "consecutive interruption."
                        ),
                    )
                )

            driving_seconds += duration

    if violations:
        status = "VIOLATION"
    else:
        status = "COMPLIANT"

    return RuleEvaluation(
        rule_code=rule_code,
        status=status,
        violations=violations,
        warnings=warnings,
    )
