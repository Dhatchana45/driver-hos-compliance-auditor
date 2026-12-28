import json

from app.models.audit import Audit
from app.models.violation import Violation
from app.models.audit_rule_evaluation import AuditRuleEvaluation


def parse_warnings(value: str | None) -> list[str]:
    if not value:
        return []

    try:
        parsed = json.loads(value)

        if isinstance(parsed, list):
            return [
                str(item)
                for item in parsed
            ]

        return [str(parsed)]

    except (json.JSONDecodeError, TypeError):
        return [value]


def build_audit_timeline_events(
    audits: list[Audit],
) -> tuple[list[dict], list[str]]:
    """Build chronological events from stored audit records."""

    events = []
    warnings = set()

    for audit in audits:
        if not audit.history_complete:
            warnings.add(
                f"Audit {audit.id}: source history completeness "
                "has not been verified."
            )

        if not audit.coverage_verified:
            warnings.add(
                f"Audit {audit.id}: evidence coverage is unverified."
            )

        for warning in parse_warnings(audit.warnings):
            warnings.add(
                f"Audit {audit.id}: {warning}"
            )

        if audit.audit_started_at:
            events.append({
                "event_id": f"audit-{audit.id}-started",
                "event_type": "AUDIT_STARTED",
                "occurred_at": audit.audit_started_at,
                "audit_id": audit.id,
                "audit_status": audit.overall_status,
                "rule_code": None,
                "rule_status": None,
                "violation": None,
                "coverage_status": audit.coverage_status,
                "coverage_verified": audit.coverage_verified,
                "history_complete": audit.history_complete,
                "description": "HOS audit started.",
            })

        events.append({
            "event_id": f"audit-{audit.id}-completed",
            "event_type": "AUDIT_COMPLETED",
            "occurred_at": audit.audit_ended_at,
            "audit_id": audit.id,
            "audit_status": audit.overall_status,
            "rule_code": None,
            "rule_status": None,
            "violation": None,
            "coverage_status": audit.coverage_status,
            "coverage_verified": audit.coverage_verified,
            "history_complete": audit.history_complete,
            "description": (
                f"Audit completed with status "
                f"{audit.overall_status}."
            ),
        })

        for evaluation in audit.rule_evaluations:
            events.append({
                "event_id": (
                    f"audit-{audit.id}-rule-{evaluation.id}"
                ),
                "event_type": "RULE_EVALUATED",
                "occurred_at": audit.audit_ended_at,
                "audit_id": audit.id,
                "audit_status": audit.overall_status,
                "rule_code": evaluation.rule_code,
                "rule_status": evaluation.status,
                "violation": None,
                "coverage_status": audit.coverage_status,
                "coverage_verified": audit.coverage_verified,
                "history_complete": audit.history_complete,
                "description": (
                    f"Rule {evaluation.rule_code} evaluated as "
                    f"{evaluation.status}."
                ),
            })

            for warning in parse_warnings(evaluation.warnings):
                warnings.add(
                    f"Audit {audit.id}, rule "
                    f"{evaluation.rule_code}: {warning}"
                )

        for violation in audit.violations:
            events.append({
                "event_id": (
                    f"audit-{audit.id}-violation-{violation.id}"
                ),
                "event_type": "VIOLATION_DETECTED",
                "occurred_at": violation.occurred_at,
                "audit_id": audit.id,
                "audit_status": audit.overall_status,
                "rule_code": violation.rule_code,
                "rule_status": "VIOLATION",
                "violation": {
                    "rule_code": violation.rule_code,
                    "title": violation.title,
                    "occurred_at": violation.occurred_at,
                    "limit_seconds": violation.limit_seconds,
                    "observed_seconds": violation.observed_seconds,
                    "description": violation.description,
                },
                "coverage_status": audit.coverage_status,
                "coverage_verified": audit.coverage_verified,
                "history_complete": audit.history_complete,
                "description": violation.title,
            })

    events.sort(
        key=lambda item: (
            item["occurred_at"],
            item["audit_id"],
            item["event_id"],
        )
    )

    return events, sorted(warnings)