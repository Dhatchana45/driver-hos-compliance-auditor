
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.driver import Driver
from app.models.source_coverage import SourceCoverage
from app.schemas.source_coverage import SourceCoverageCreate


def create_source_coverage(
    db: Session,
    driver_id: int,
    payload: SourceCoverageCreate,
) -> SourceCoverage:
    driver = db.query(Driver).filter(Driver.id == driver_id).first()

    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Driver with ID {driver_id} not found.",
        )

    source_name = payload.source.strip()
    verification_method = payload.verification_method.strip()

    if not source_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Source cannot be empty.",
        )

    if not verification_method:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Verification method cannot be empty.",
        )

    coverage = SourceCoverage(
        driver_id=driver_id,
        source=source_name,
        coverage_start=payload.coverage_start,
        complete_through=payload.complete_through,
        verified_at=None,
        verification_status="DECLARED",
        verification_method=verification_method,
        evidence_reference=(
            payload.evidence_reference.strip()
            if payload.evidence_reference
            else None
        ),
        notes=payload.notes,
    )

    db.add(coverage)
    db.commit()
    db.refresh(coverage)

    return coverage


def list_source_coverage(
    db: Session,
    driver_id: int,
) -> list[SourceCoverage]:
    driver = db.query(Driver).filter(Driver.id == driver_id).first()

    if not driver:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Driver with ID {driver_id} not found.",
        )

    return (
        db.query(SourceCoverage)
        .filter(SourceCoverage.driver_id == driver_id)
        .order_by(
            SourceCoverage.complete_through.desc(),
            SourceCoverage.id.desc(),
        )
        .all()
    )


def get_source_coverage(
    db: Session,
    driver_id: int,
    coverage_id: int,
) -> SourceCoverage:
    coverage = (
        db.query(SourceCoverage)
        .filter(
            SourceCoverage.id == coverage_id,
            SourceCoverage.driver_id == driver_id,
        )
        .first()
    )

    if not coverage:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source coverage record not found.",
        )

    return coverage
