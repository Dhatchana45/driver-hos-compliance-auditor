
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import require_driver_access
from app.db.database import get_db
from app.models.audit import Audit
from app.schemas.audit_summary import AuditRiskSummaryResponse
from app.services.audit_summary_service import (
    build_audit_risk_summary,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Audit Summary"])


@router.get(
    "/hos/audits/{driver_id}/{audit_id}/summary",
    response_model=AuditRiskSummaryResponse,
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
def get_audit_risk_summary(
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
            "Database error while retrieving audit summary"
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve audit summary.",
        )

    if audit is None:
        raise HTTPException(
            status_code=404,
            detail="Audit not found for this driver.",
        )

    return build_audit_risk_summary(audit)
