
import json
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import require_driver_access
from app.db.database import get_db
from app.models.audit import Audit
from app.schemas.audit import (
    AuditDetailResponse,
    AuditViolationResponse,
    RuleEvaluationResponse,
)
from app.services.audit_investigation_service import (
    build_audit_investigation,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Audit Details"])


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


@router.get(
    "/hos/audits/{driver_id}/{audit_id}",
    response_model=AuditDetailResponse,
    dependencies=[
        Depends(
            require_driver_access(
                "ADMIN",
                "COMPLIANCE_MANAGER",
                "AUDITOR",
                "VIEWER",
            )
        )
    ],
)
def get_audit_details(
    driver_id: int,
    audit_id: int,
    db: Session = Depends(get_db),
):
    try:
        statement = (
            select(Audit)
            .options(
                joinedload(Audit.driver),
                joinedload(Audit.violations),
                joinedload(Audit.rule_evaluations),
            )
            .where(
                Audit.id == audit_id,
                Audit.driver_id == driver_id,
            )
        )

        audit = db.execute(statement).unique().scalar_one_or_none()

    except SQLAlchemyError:
        logger.exception(
            "Database error while retrieving audit details"
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve audit details.",
        )

    if audit is None:
        raise HTTPException(
            status_code=404,
            detail="Audit not found for this driver.",
        )

    driver = audit.driver

    violations = [
        AuditViolationResponse(
            rule_code=item.rule_code,
            title=item.title,
            occurred_at=item.occurred_at,
            limit_seconds=item.limit_seconds,
            observed_seconds=item.observed_seconds,
            description=item.description,
        )
        for item in audit.violations
    ]

    violations_by_rule = {}

    for violation in violations:
        violations_by_rule.setdefault(
            violation.rule_code, []
        ).append(violation)

    rules = [
        RuleEvaluationResponse(
            rule_code=item.rule_code,
            status=item.status,
            violations=violations_by_rule.get(
                item.rule_code, []
            ),
            warnings=parse_warnings(item.warnings),
        )
        for item in audit.rule_evaluations
    ]

    investigation = build_audit_investigation(audit)

    return AuditDetailResponse(
        audit_id=audit.id,
        driver_id=driver.id,
        driver_code=driver.driver_code,
        driver_name=driver.full_name,
        carrier_name=driver.carrier_name,
        cycle_type=driver.cycle_type,
        audit_started_at=audit.audit_started_at,
        audit_ended_at=audit.audit_ended_at,
        created_at=audit.created_at,
        overall_status=audit.overall_status,
        total_rules_evaluated=audit.total_rules_evaluated,
        total_violations=audit.total_violations,
        coverage_status=audit.coverage_status,
        coverage_verified=audit.coverage_verified,
        history_complete=audit.history_complete,
        rules=rules,
        violations=violations,
        warnings=parse_warnings(audit.warnings),
        investigation=investigation,
    )
