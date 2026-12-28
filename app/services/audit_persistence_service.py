
import json

from sqlalchemy.orm import Session

from app.models.audit import Audit
from app.models.violation import Violation
from app.models.audit_rule_evaluation import AuditRuleEvaluation


def save_audit_result(db: Session, audit_result: dict) -> Audit:
    required_fields = [
        "driver_id",
        "audit_started_at",
        "audit_ended_at",
        "overall_status",
        "total_rules_evaluated",
        "total_violations",
        "coverage_status",
        "coverage_verified",
        "history_complete",
    ]

    missing_fields = [
        field for field in required_fields
        if field not in audit_result
    ]

    if missing_fields:
        raise ValueError(
            f"Missing required audit fields: {', '.join(missing_fields)}"
        )

    violations_data = audit_result.get("violations", [])
    rules_data = audit_result.get("rules", [])

    if len(violations_data) != audit_result["total_violations"]:
        raise ValueError(
            "The total_violations count does not match the violations list."
        )

    if len(rules_data) != audit_result["total_rules_evaluated"]:
        raise ValueError(
            "The total_rules_evaluated count does not match the rules list."
        )

    try:
        audit = Audit(
            driver_id=audit_result["driver_id"],
            audit_started_at=audit_result["audit_started_at"],
            audit_ended_at=audit_result["audit_ended_at"],
            overall_status=audit_result["overall_status"],
            total_rules_evaluated=audit_result["total_rules_evaluated"],
            total_violations=audit_result["total_violations"],
            coverage_status=audit_result["coverage_status"],
            coverage_verified=audit_result["coverage_verified"],
            history_complete=audit_result["history_complete"],
            warnings=json.dumps(
                audit_result.get("warnings", []),
                ensure_ascii=False,
            ),
        )

        db.add(audit)
        db.flush()

        for item in rules_data:
            rule_evaluation = AuditRuleEvaluation(
                audit_id=audit.id,
                rule_code=item["rule_code"],
                status=item["status"],
                warnings=json.dumps(
                    item.get("warnings", []),
                    ensure_ascii=False,
                ),
            )
            db.add(rule_evaluation)

        for item in violations_data:
            violation = Violation(
                audit_id=audit.id,
                rule_code=item["rule_code"],
                title=item["title"],
                occurred_at=item["occurred_at"],
                limit_seconds=item["limit_seconds"],
                observed_seconds=item["observed_seconds"],
                description=item["description"],
            )
            db.add(violation)

        db.commit()
        db.refresh(audit)

        return audit

    except Exception:
        db.rollback()
        raise
