
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.db.database import get_db
from app.schemas.evidence import (
    EvidenceCreate,
    EvidenceListResponse,
    EvidenceResponse,
    EvidenceUpdate,
    EvidenceVerificationUpdate,
)
from app.services.evidence_service import (
    create_evidence,
    delete_evidence,
    get_evidence,
    list_evidence,
    update_evidence,
    update_evidence_verification,
)

router = APIRouter(
    prefix="/evidence",
    tags=["Evidence Management"],
)


@router.post(
    "/",
    response_model=EvidenceResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))],
)
def create_evidence_endpoint(
    payload: EvidenceCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_evidence(db, payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


@router.get(
    "/",
    response_model=EvidenceListResponse,
    dependencies=[
        Depends(require_roles(
            "ADMIN", "COMPLIANCE_MANAGER", "AUDITOR", "VIEWER"
        ))
    ],
)
def list_evidence_endpoint(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    audit_id: int | None = Query(None, gt=0),
    evidence_type: str | None = None,
    verification_status: str | None = None,
    search: str | None = None,
    db: Session = Depends(get_db),
):
    return list_evidence(
        db=db,
        page=page,
        page_size=page_size,
        audit_id=audit_id,
        evidence_type=evidence_type,
        verification_status=verification_status,
        search=search,
    )


@router.get(
    "/{evidence_id}",
    response_model=EvidenceResponse,
    dependencies=[
        Depends(require_roles(
            "ADMIN", "COMPLIANCE_MANAGER", "AUDITOR", "VIEWER"
        ))
    ],
)
def get_evidence_endpoint(
    evidence_id: int,
    db: Session = Depends(get_db),
):
    evidence = get_evidence(db, evidence_id)

    if evidence is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence not found.",
        )

    return evidence


@router.patch(
    "/{evidence_id}",
    response_model=EvidenceResponse,
    dependencies=[Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))],
)
def update_evidence_endpoint(
    evidence_id: int,
    payload: EvidenceUpdate,
    db: Session = Depends(get_db),
):
    evidence = update_evidence(db, evidence_id, payload)

    if evidence is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence not found.",
        )

    return evidence


@router.patch(
    "/{evidence_id}/verification",
    response_model=EvidenceResponse,
    dependencies=[
        Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER", "AUDITOR"))
    ],
)
def update_evidence_verification_endpoint(
    evidence_id: int,
    payload: EvidenceVerificationUpdate,
    db: Session = Depends(get_db),
):
    evidence = update_evidence_verification(
        db,
        evidence_id,
        payload,
    )

    if evidence is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence not found.",
        )

    return evidence


@router.delete(
    "/{evidence_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_roles("ADMIN", "COMPLIANCE_MANAGER"))],
)
def delete_evidence_endpoint(
    evidence_id: int,
    db: Session = Depends(get_db),
):
    deleted = delete_evidence(db, evidence_id)

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Evidence not found.",
        )

    return None
