
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import require_driver_access
from app.db.database import get_db
from app.models.audit import Audit
from app.services.audit_investigation_export_service import (
    build_audit_investigation_csv,
    build_audit_investigation_pdf,
)
from app.services.audit_investigation_excel_service import (
    build_audit_investigation_excel,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Audit Investigation Export"])

INVESTIGATION_EXPORT_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
)


def get_audit_for_investigation_export(
    driver_id: int,
    audit_id: int,
    db: Session,
):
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

    return db.execute(statement).unique().scalar_one_or_none()


@router.get(
    "/hos/drivers/{driver_id}/audits/{audit_id}/investigation/export/csv",
    dependencies=[
        Depends(
            require_driver_access(*INVESTIGATION_EXPORT_ROLES)
        )
    ],
)
def export_audit_investigation_csv(
    driver_id: int,
    audit_id: int,
    db: Session = Depends(get_db),
):
    try:
        audit = get_audit_for_investigation_export(
            driver_id,
            audit_id,
            db,
        )

        if audit is None:
            raise HTTPException(
                status_code=404,
                detail="Audit not found for this driver.",
            )

        content = build_audit_investigation_csv(audit)

        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="hos_investigation_{audit_id}.csv"'
                )
            },
        )

    except HTTPException:
        raise
    except SQLAlchemyError:
        logger.exception(
            "Database error while exporting audit investigation CSV"
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to export audit investigation CSV.",
        )


@router.get(
    "/hos/drivers/{driver_id}/audits/{audit_id}/investigation/export/pdf",
    dependencies=[
        Depends(
            require_driver_access(*INVESTIGATION_EXPORT_ROLES)
        )
    ],
)
def export_audit_investigation_pdf(
    driver_id: int,
    audit_id: int,
    db: Session = Depends(get_db),
):
    try:
        audit = get_audit_for_investigation_export(
            driver_id,
            audit_id,
            db,
        )

        if audit is None:
            raise HTTPException(
                status_code=404,
                detail="Audit not found for this driver.",
            )

        content = build_audit_investigation_pdf(audit)

        return Response(
            content=content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="hos_investigation_{audit_id}.pdf"'
                )
            },
        )

    except HTTPException:
        raise
    except SQLAlchemyError:
        logger.exception(
            "Database error while exporting audit investigation PDF"
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to export audit investigation PDF.",
        )


@router.get(
    "/hos/drivers/{driver_id}/audits/{audit_id}/investigation/export/excel",
    dependencies=[
        Depends(
            require_driver_access(*INVESTIGATION_EXPORT_ROLES)
        )
    ],
)
def export_audit_investigation_excel(
    driver_id: int,
    audit_id: int,
    db: Session = Depends(get_db),
):
    try:
        audit = get_audit_for_investigation_export(
            driver_id,
            audit_id,
            db,
        )

        if audit is None:
            raise HTTPException(
                status_code=404,
                detail="Audit not found for this driver.",
            )

        content = build_audit_investigation_excel(audit)

        return Response(
            content=content,
            media_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            headers={
                "Content-Disposition": (
                    f'attachment; filename="hos_investigation_{audit_id}.xlsx"'
                )
            },
        )

    except HTTPException:
        raise
    except SQLAlchemyError:
        logger.exception(
            "Database error while exporting audit investigation Excel"
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to export audit investigation Excel.",
        )
