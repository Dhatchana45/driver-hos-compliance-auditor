
import json

from app.models.audit import Audit


class AuditDataIntegrityError(ValueError):
    """Raised when stored audit counts disagree with related records."""


def parse_warnings(value: str | None) -> list[str]:
    """Convert stored JSON warnings into a list of strings."""
    if not value:
        return []

    try:
        result = json.loads(value)

        if isinstance(result, list):
            return [str(item) for item in result]

    except (json.JSONDecodeError, TypeError):
        pass

    return ["Stored audit warnings could not be parsed."]


def validate_audit_integrity(audit: Audit) -> None:
    """Verify stored violation totals against related violation records."""
    actual_count = len(audit.violations)

    if audit.total_violations != actual_count:
        raise AuditDataIntegrityError(
            f"Audit {audit.id}: total_violations does not match "
            f"the actual violation records "
            f"(stored={audit.total_violations}, actual={actual_count})."
        )


def compare_audits(audit_1: Audit, audit_2: Audit) -> dict:
    """
    Compare two audits belonging to the same driver.

    audit_1: Baseline audit.
    audit_2: Comparison audit.
    """

    if audit_1.driver_id != audit_2.driver_id:
        raise ValueError(
            "Both audits must belong to the same driver."
        )

    if audit_1.id == audit_2.id:
        raise ValueError(
            "Cannot compare an audit with itself."
        )

    validate_audit_integrity(audit_1)
    validate_audit_integrity(audit_2)

    rules_1 = {
        item.rule_code: item
        for item in audit_1.rule_evaluations
    }

    rules_2 = {
        item.rule_code: item
        for item in audit_2.rule_evaluations
    }

    rule_comparisons = []

    for rule_code in sorted(set(rules_1) | set(rules_2)):
        old_rule = rules_1.get(rule_code)
        new_rule = rules_2.get(rule_code)

        old_status = old_rule.status if old_rule else None
        new_status = new_rule.status if new_rule else None

        rule_comparisons.append({
            "rule_code": rule_code,
            "audit_1_status": old_status,
            "audit_2_status": new_status,
            "status_changed": (
                old_status is not None
                and new_status is not None
                and old_status != new_status
            ),
        })

    def violation_signature(violation):
        return (
            violation.rule_code,
            violation.title,
            violation.occurred_at,
            violation.limit_seconds,
            violation.observed_seconds,
            violation.description,
        )

    old_violations = {
        violation_signature(item): item
        for item in audit_1.violations
    }

    new_violations = {
        violation_signature(item): item
        for item in audit_2.violations
    }

    new_keys = sorted(
        new_violations.keys() - old_violations.keys(),
        key=lambda item: (item[0], item[2], item[1]),
    )

    resolved_keys = sorted(
        old_violations.keys() - new_violations.keys(),
        key=lambda item: (item[0], item[2], item[1]),
    )

    newly_detected = [
        new_violations[key]
        for key in new_keys
    ]

    resolved = [
        old_violations[key]
        for key in resolved_keys
    ]

    def serialize_violation(item):
        return {
            "rule_code": item.rule_code,
            "title": item.title,
            "occurred_at": item.occurred_at,
            "limit_seconds": item.limit_seconds,
            "observed_seconds": item.observed_seconds,
            "description": item.description,
        }

    return {
        "driver_id": audit_1.driver_id,
        "driver_code": audit_1.driver.driver_code,

        "audit_1_id": audit_1.id,
        "audit_2_id": audit_2.id,

        "audit_1_ended_at": audit_1.audit_ended_at,
        "audit_2_ended_at": audit_2.audit_ended_at,

        "audit_1_status": audit_1.overall_status,
        "audit_2_status": audit_2.overall_status,

        "overall_status_changed": (
            audit_1.overall_status != audit_2.overall_status
        ),

        "audit_1_total_violations": audit_1.total_violations,
        "audit_2_total_violations": audit_2.total_violations,

        "violation_count_change": (
            audit_2.total_violations - audit_1.total_violations
        ),

        "audit_1_coverage_status": getattr(
            audit_1, "coverage_status", "NOT_ASSESSED"
        ),
        "audit_2_coverage_status": getattr(
            audit_2, "coverage_status", "NOT_ASSESSED"
        ),

        "audit_1_coverage_verified": getattr(
            audit_1, "coverage_verified", False
        ),
        "audit_2_coverage_verified": getattr(
            audit_2, "coverage_verified", False
        ),

        "audit_1_history_complete": getattr(
            audit_1, "history_complete", False
        ),
        "audit_2_history_complete": getattr(
            audit_2, "history_complete", False
        ),

        "rule_comparisons": rule_comparisons,

        "new_violations": [
            serialize_violation(item)
            for item in newly_detected
        ],

        "resolved_violations": [
            serialize_violation(item)
            for item in resolved
        ],

        "audit_1_warnings": parse_warnings(audit_1.warnings),
        "audit_2_warnings": parse_warnings(audit_2.warnings),
    }
