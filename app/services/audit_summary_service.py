import json

from app.models.audit import Audit


def parse_warnings(value: str | None) -> list[str]:
    if not value:
        return []

    try:
        result = json.loads(value)

        if isinstance(result, list):
            return [str(item) for item in result]

    except (json.JSONDecodeError, TypeError):
        pass

    return ["Stored warnings could not be parsed."]


def build_audit_risk_summary(audit: Audit) -> dict:
    rules = audit.rule_evaluations
    violations = audit.violations

    compliant_rules = sum(
        item.status == "COMPLIANT"
        for item in rules
    )

    violation_rules = sum(
        item.status == "VIOLATION"
        for item in rules
    )

    indeterminate_rules = sum(
        item.status == "INDETERMINATE"
        for item in rules
    )

    evidence_gaps = []

    if not audit.coverage_verified:
        evidence_gaps.append(
            "Historical duty coverage has not been verified."
        )

    if not audit.history_complete:
        evidence_gaps.append(
            "Complete historical duty records are not established."
        )

    if audit.coverage_status != "VERIFIED_WINDOW":
        evidence_gaps.append(
            f"Coverage status is {audit.coverage_status}."
        )

    if indeterminate_rules:
        evidence_gaps.append(
            f"{indeterminate_rules} rule evaluation(s) are indeterminate."
        )

    if len(rules) != audit.total_rules_evaluated:
        evidence_gaps.append(
            "Stored rule evaluation count does not match the audit summary."
        )

    if audit.total_violations != len(violations):
        evidence_gaps.append(
            "Stored violation count does not match the audit records."
        )

    if violations or violation_rules:
        risk_classification = "HIGH"
        risk_explanation = (
            "One or more HOS violations were recorded. "
            "The audit requires review."
        )

    elif (
        audit.overall_status == "COMPLIANT"
        and rules
        and compliant_rules == len(rules)
        and not indeterminate_rules
        and audit.coverage_verified
        and audit.history_complete
        and audit.coverage_status == "VERIFIED_WINDOW"
        and len(rules) == audit.total_rules_evaluated
        and audit.total_violations == len(violations) == 0
    ):
        risk_classification = "LOW"
        risk_explanation = (
            "All evaluated rules are compliant, with verified "
            "coverage and complete historical records."
        )

    else:
        risk_classification = "INDETERMINATE"
        risk_explanation = (
            "The available evidence is insufficient to establish "
            "a fully compliant result."
        )

    return {
        "audit_id": audit.id,
        "driver_id": audit.driver_id,
        "driver_code": audit.driver.driver_code,
        "overall_status": audit.overall_status,
        "risk_classification": risk_classification,
        "risk_explanation": risk_explanation,
        "total_rules_evaluated": audit.total_rules_evaluated,
        "compliant_rules": compliant_rules,
        "violation_rules": violation_rules,
        "indeterminate_rules": indeterminate_rules,
        "total_violations": len(violations),
        "coverage_status": audit.coverage_status,
        "coverage_verified": audit.coverage_verified,
        "history_complete": audit.history_complete,
        "evidence_gaps": evidence_gaps,
        "warnings": parse_warnings(audit.warnings),
    }
