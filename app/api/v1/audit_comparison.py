
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import require_driver_access
from app.db.database import get_db
from app.models.audit import Audit
from app.schemas.audit_comparison import AuditComparisonResponse
from app.services.audit_comparison_service import (
    AuditDataIntegrityError,
    compare_audits,
)
from app.services.audit_comparison_export_service import (
    build_audit_comparison_pdf,
    build_audit_comparison_csv,
)
from app.services.audit_comparison_excel_service import (
    build_audit_comparison_excel,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/hos",
    tags=["HOS Audit Comparison"],
)

AUDIT_READ_ROLES = (
    "ADMIN",
    "COMPLIANCE_MANAGER",
    "AUDITOR",
    "VIEWER",
)


def get_audit_comparison(
    driver_id: int,
    audit_1_id: int,
    audit_2_id: int,
    db: Session,
) -> dict:
    if audit_1_id == audit_2_id:
        raise ValueError("Audit IDs must be different.")

    audits = db.execute(
        select(Audit)
        .options(
            joinedload(Audit.driver),
            joinedload(Audit.violations),
            joinedload(Audit.rule_evaluations),
        )
        .where(
            Audit.id.in_([audit_1_id, audit_2_id]),
            Audit.driver_id == driver_id,
        )
    ).unique().scalars().all()

    audit_map = {audit.id: audit for audit in audits}

    audit_1 = audit_map.get(audit_1_id)
    audit_2 = audit_map.get(audit_2_id)

    if audit_1 is None or audit_2 is None:
        raise HTTPException(
            status_code=404,
            detail="One or both audits were not found for this driver.",
        )

    return compare_audits(audit_1, audit_2)


@router.get(
    "/drivers/{driver_id}/audits/compare",
    response_model=AuditComparisonResponse,
    dependencies=[
        Depends(
            require_driver_access(*AUDIT_READ_ROLES)
        )
    ],
)
def compare_driver_audits(
    driver_id: int,
    audit_1_id: int,
    audit_2_id: int,
    db: Session = Depends(get_db),
):
    try:
        return get_audit_comparison(
            driver_id,
            audit_1_id,
            audit_2_id,
            db,
        )
    except AuditDataIntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except HTTPException:
        raise
    except SQLAlchemyError:
        logger.exception("Database error while comparing audits")
        raise HTTPException(
            status_code=500,
            detail="Unable to compare audits.",
        )


@router.get(
    "/drivers/{driver_id}/audits/compare/export/pdf",
    dependencies=[
        Depends(
            require_driver_access(*AUDIT_READ_ROLES)
        )
    ],
)
def export_audit_comparison_pdf(
    driver_id: int,
    audit_1_id: int,
    audit_2_id: int,
    db: Session = Depends(get_db),
):
    try:
        comparison = get_audit_comparison(
            driver_id,
            audit_1_id,
            audit_2_id,
            db,
        )

        content = build_audit_comparison_pdf(comparison)

        return Response(
            content=content,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="hos_audit_comparison_'
                    f'{audit_1_id}_vs_{audit_2_id}.pdf"'
                )
            },
        )
    except AuditDataIntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except HTTPException:
        raise
    except SQLAlchemyError:
        logger.exception(
            "Database error while exporting audit comparison PDF"
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to export audit comparison PDF.",
        )


@router.get(
    "/drivers/{driver_id}/audits/compare/export/csv",
    dependencies=[
        Depends(
            require_driver_access(*AUDIT_READ_ROLES)
        )
    ],
)
def export_audit_comparison_csv(
    driver_id: int,
    audit_1_id: int,
    audit_2_id: int,
    db: Session = Depends(get_db),
):
    try:
        comparison = get_audit_comparison(
            driver_id,
            audit_1_id,
            audit_2_id,
            db,
        )

        content = build_audit_comparison_csv(comparison)

        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": (
                    f'attachment; filename="hos_audit_comparison_'
                    f'{audit_1_id}_vs_{audit_2_id}.csv"'
                )
            },
        )
    except AuditDataIntegrityError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except HTTPException:
        raise
    except SQLAlchemyError:
        logger.exception(
            "Database error while exporting audit comparison CSV"
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to export audit comparison CSV.",
        )


@router.get(
    "/drivers/{driver_id}/audits/compare/export/excel",
    dependencies=[
        Depends(
            require_driver_access(*AUDIT_READ_ROLES)
        )
    ],
)
def export_audit_comparison_excel(
    driver_id: int,
    audit_1_id: int,
    audit_2_id: int,
    db: Session = Depends(get_db),
):
    try:
        comparison = get_audit_comparison(
            driver_id,
            audit_1_id,
            audit_2_id,
            db,
        )

        content = build_audit_comparison_excel(comparison)

        return Response(
            content=content,
            media_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            headers={
                "Content-Disposition": (
                    f'attachment; filename="hos_audit_comparison_'
                    f'{audit_1_id}_vs_{audit_2_id}.xlsx"'
                )
            },
        )

    except AuditDataIntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except HTTPException:
        raise

    except SQLAlchemyError:
        logger.exception(
            "Database error while exporting audit comparison Excel"
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to export audit comparison Excel.",
        )
