
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.db.database import get_db

from app.schemas.audit_review import (
    AuditReviewCreate,
    AuditReviewUpdate,
    AuditReviewStatusUpdate,
    AuditReviewResponse,
)

from app.services.audit_review_service import (
    create_audit_review,
    get_audit_review,
    update_audit_review,
    update_audit_review_status,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/hos/audit-reviews",
    tags=["Audit Review Workflow"],
)


@router.post(
    "/{audit_id}/review",
    response_model=AuditReviewResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[
        Depends(
            require_roles(
                "ADMIN",
                "COMPLIANCE_MANAGER",
                "AUDITOR",
            )
        )
    ],
)
def create_review(
    audit_id: int,
    payload: AuditReviewCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_audit_review(db, audit_id, payload)

    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND
            if str(exc) == "Audit not found."
            else status.HTTP_409_CONFLICT,
            detail=str(exc),
        )

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A review already exists for this audit.",
        )

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Failed to create audit review.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create audit review.",
        )


@router.get(
    "/{audit_id}/review",
    response_model=AuditReviewResponse,
    dependencies=[
        Depends(
            require_roles(
                "ADMIN",
                "COMPLIANCE_MANAGER",
                "AUDITOR",
                "VIEWER",
            )
        )
    ],
)
def retrieve_review(
    audit_id: int,
    db: Session = Depends(get_db),
):
    try:
        review = get_audit_review(db, audit_id)

        if review is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Audit review not found.",
            )

        return review

    except HTTPException:
        raise

    except SQLAlchemyError:
        logger.exception("Failed to retrieve audit review.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve audit review.",
        )


@router.patch(
    "/{audit_id}/review",
    response_model=AuditReviewResponse,
    dependencies=[
        Depends(
            require_roles(
                "ADMIN",
                "COMPLIANCE_MANAGER",
                "AUDITOR",
            )
        )
    ],
)
def update_review(
    audit_id: int,
    payload: AuditReviewUpdate,
    db: Session = Depends(get_db),
):
    try:
        review = update_audit_review(db, audit_id, payload)

        if review is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Audit review not found.",
            )

        return review

    except HTTPException:
        raise

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Failed to update audit review.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update audit review.",
        )


@router.patch(
    "/{audit_id}/review/status",
    response_model=AuditReviewResponse,
    dependencies=[
        Depends(
            require_roles(
                "ADMIN",
                "COMPLIANCE_MANAGER",
                "AUDITOR",
            )
        )
    ],
)
def change_review_status(
    audit_id: int,
    payload: AuditReviewStatusUpdate,
    db: Session = Depends(get_db),
):
    try:
        review = update_audit_review_status(
            db,
            audit_id,
            payload,
        )

        if review is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Audit review not found.",
            )

        return review

    except HTTPException:
        raise

    except ValueError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )

    except SQLAlchemyError:
        db.rollback()
        logger.exception("Failed to change audit review status.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to change audit review status.",
        )
