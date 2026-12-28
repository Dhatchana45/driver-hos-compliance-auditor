
from datetime import datetime, timezone

from app.models.driver import Driver
from app.schemas.hos_timeline import DutyInterval
from app.rules.base import RuleEvaluation

from app.rules.driving_limit import evaluate_11_hour_driving_limit
from app.rules.shift_window import evaluate_14_hour_window
from app.rules.break_rule import evaluate_30_minute_break
from app.rules.cycle_limit import evaluate_cycle_limit
from app.rules.restart_rule import evaluate_34_hour_restart


def evaluate_driver_hos(
    driver: Driver,
    intervals: list[DutyInterval],
    as_of: datetime,
    history_complete: bool = False,
) -> dict:

    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("as_of must include timezone information.")

    as_of_utc = as_of.astimezone(timezone.utc)

    if not intervals:
        history_complete = False

    # Evaluate all applicable HOS rules.
    rule_results: list[RuleEvaluation] = [
        evaluate_11_hour_driving_limit(
            intervals,
            history_complete=history_complete,
        ),
        evaluate_14_hour_window(
            intervals,
            history_complete=history_complete,
        ),
        evaluate_30_minute_break(
            intervals,
            history_complete=history_complete,
        ),
        evaluate_cycle_limit(
            intervals,
            cycle_type=driver.cycle_type,
            history_complete=history_complete,
        ),
        evaluate_34_hour_restart(
            intervals,
            history_complete=history_complete,
        ),
    ]

    # Collect all violations and warnings.
    all_violations = []
    all_warnings = []

    for result in rule_results:
        all_violations.extend(result.violations)

        for warning in result.warnings:
            all_warnings.append(
                f"{result.rule_code}: {warning}"
            )

    # Determine overall audit status.
    has_violation = any(
        result.status == "VIOLATION"
        for result in rule_results
    )

    has_indeterminate = any(
        result.status == "INDETERMINATE"
        for result in rule_results
    )

    if has_violation:
        overall_status = "VIOLATION"
    elif has_indeterminate:
        overall_status = "INDETERMINATE"
    else:
        overall_status = "COMPLIANT"

    # Convert intervals to JSON-compatible response data.
    return {
        "driver_id": driver.id,
        "driver_code": driver.driver_code,
        "driver_name": driver.full_name,
        "carrier_name": driver.carrier_name,
        "cycle_type": driver.cycle_type,
        "audit_started_at": (
            intervals[0].start_time.astimezone(timezone.utc)
            if intervals
            else None
        ),
        "audit_ended_at": as_of_utc,
        "overall_status": overall_status,
        "total_rules_evaluated": len(rule_results),
        "total_violations": len(all_violations),
        "rules": [
            {
                "rule_code": result.rule_code,
                "status": result.status,
                "violations": [
                    {
                        "rule_code": violation.rule_code,
                        "title": violation.title,
                        "occurred_at": violation.occurred_at,
                        "limit_seconds": violation.limit_seconds,
                        "observed_seconds": violation.observed_seconds,
                        "description": violation.description,
                    }
                    for violation in result.violations
                ],
                "warnings": result.warnings,
            }
            for result in rule_results
        ],
        "violations": [
            {
                "rule_code": violation.rule_code,
                "title": violation.title,
                "occurred_at": violation.occurred_at,
                "limit_seconds": violation.limit_seconds,
                "observed_seconds": violation.observed_seconds,
                "description": violation.description,
            }
            for violation in all_violations
        ],
        "warnings": all_warnings,
    }
