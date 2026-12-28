
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import require_driver_access
from app.db.database import get_db
from app.models.audit import Audit
from app.models.driver import Driver
from app.schemas.audit_analytics import AuditAnalyticsResponse
from app.services.audit_analytics_service import (
    build_driver_audit_analytics,
)
from app.services.audit_analytics_export_service import (
    build_driver_analytics_pdf,
)
from app.services.audit_analytics_csv_service import (
    build_driver_analytics_csv,
)
from app.services.audit_analytics_excel_service import (
    build_driver_analytics_excel,
)

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Driver Audit Analytics"])

ANALYTICS_READ_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
)


def get_driver_analytics_data(
    driver_id: int,
    db: Session,
):
    driver = db.execute(
        select(Driver).where(Driver.id == driver_id)
    ).scalar_one_or_none()

    if driver is None:
        raise HTTPException(
            status_code=404,
            detail="Driver not found.",
        )

    statement = (
        select(Audit)
        .options(
            joinedload(Audit.driver),
            joinedload(Audit.violations),
            joinedload(Audit.rule_evaluations),
        )
        .where(Audit.driver_id == driver_id)
        .order_by(Audit.audit_ended_at.asc())
    )

    audits = db.execute(statement).unique().scalars().all()

    return build_driver_audit_analytics(driver, audits)


@router.get(
    "/hos/drivers/{driver_id}/analytics",
    response_model=AuditAnalyticsResponse,
    dependencies=[
        Depends(require_driver_access(*ANALYTICS_READ_ROLES))
    ],
)
def get_driver_audit_analytics(
    driver_id: int,
    db: Session = Depends(get_db),
):
    try:
        return get_driver_analytics_data(driver_id, db)

    except HTTPException:
        raise
    except SQLAlchemyError:
        logger.exception(
            "Database error while retrieving driver audit analytics"
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve driver audit analytics.",
        )


@router.get(
    "/hos/drivers/{driver_id}/analytics/export/pdf",
    dependencies=[
        Depends(require_driver_access(*ANALYTICS_READ_ROLES))
    ],
)
def export_driver_analytics_pdf(
    driver_id: int,
    db: Session = Depends(get_db),
):
    try:
        analytics = get_driver_analytics_data(driver_id, db)
        content = build_driver_analytics_pdf(analytics)

        return Response(
            content=content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="driver_{driver_id}_analytics.pdf"'
                )
            },
        )

    except HTTPException:
        raise
    except SQLAlchemyError:
        logger.exception(
            "Database error while exporting driver analytics PDF"
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to export driver analytics PDF.",
        )


@router.get(
    "/hos/drivers/{driver_id}/analytics/export/csv",
    dependencies=[
        Depends(require_driver_access(*ANALYTICS_READ_ROLES))
    ],
)
def export_driver_analytics_csv(
    driver_id: int,
    db: Session = Depends(get_db),
):
    try:
        analytics = get_driver_analytics_data(driver_id, db)
        content = build_driver_analytics_csv(analytics)

        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="driver_{driver_id}_analytics.csv"'
                )
            },
        )

    except HTTPException:
        raise
    except SQLAlchemyError:
        logger.exception(
            "Database error while exporting driver analytics CSV"
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to export driver analytics CSV.",
        )


@router.get(
    "/hos/drivers/{driver_id}/analytics/export/excel",
    dependencies=[
        Depends(require_driver_access(*ANALYTICS_READ_ROLES))
    ],
)
def export_driver_analytics_excel(
    driver_id: int,
    db: Session = Depends(get_db),
):
    try:
        analytics = get_driver_analytics_data(driver_id, db)
        content = build_driver_analytics_excel(analytics)

        return Response(
            content=content,
            media_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            headers={
                "Content-Disposition": (
                    f'attachment; filename="driver_{driver_id}_analytics.xlsx"'
                )
            },
        )

    except HTTPException:
        raise
    except SQLAlchemyError:
        logger.exception(
            "Database error while exporting driver analytics Excel"
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to export driver analytics Excel.",
        )
