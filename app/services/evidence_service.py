
from datetime import datetime, timezone
import math

from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.audit import Audit
from app.models.evidence import Evidence
from app.schemas.evidence import (
    EvidenceCreate,
    EvidenceUpdate,
    EvidenceVerificationUpdate,
)


def create_evidence(db: Session, payload: EvidenceCreate) -> Evidence:
    audit = db.get(Audit, payload.audit_id)

    if audit is None:
        raise ValueError("Audit not found.")

    evidence = Evidence(
        **payload.model_dump(),
        verification_status="PENDING",
    )

    db.add(evidence)

    try:
        db.commit()
        db.refresh(evidence)
    except IntegrityError:
        db.rollback()
        raise ValueError("Unable to create evidence record.")

    return evidence


def get_evidence(db: Session, evidence_id: int) -> Evidence | None:
    return db.get(Evidence, evidence_id)


def list_evidence(
    db: Session,
    page: int = 1,
    page_size: int = 20,
    audit_id: int | None = None,
    evidence_type: str | None = None,
    verification_status: str | None = None,
    search: str | None = None,
):
    if page < 1:
        raise ValueError("Page must be greater than zero.")

    if page_size < 1 or page_size > 100:
        raise ValueError("Page size must be between 1 and 100.")

    query = select(Evidence)

    if audit_id is not None:
        query = query.where(Evidence.audit_id == audit_id)

    if evidence_type:
        query = query.where(Evidence.evidence_type == evidence_type)

    if verification_status:
        query = query.where(
            Evidence.verification_status == verification_status
        )

    if search:
        search_term = f"%{search.strip()}%"
        query = query.where(
            or_(
                Evidence.evidence_name.ilike(search_term),
                Evidence.source.ilike(search_term),
                Evidence.reference_number.ilike(search_term),
            )
        )

    count_query = select(func.count()).select_from(query.subquery())
    total_records = db.scalar(count_query) or 0

    total_pages = math.ceil(total_records / page_size) if total_records else 0

    records = db.scalars(
        query.order_by(Evidence.created_at.desc(), Evidence.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return {
        "total_records": total_records,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "returned_count": len(records),
        "has_next": page < total_pages,
        "has_previous": page > 1 and total_pages > 0,
        "data": records,
    }


def update_evidence(
    db: Session,
    evidence_id: int,
    payload: EvidenceUpdate,
) -> Evidence | None:
    evidence = db.get(Evidence, evidence_id)

    if evidence is None:
        return None

    updates = payload.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(evidence, field, value)

    evidence.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(evidence)

    return evidence


def update_evidence_verification(
    db: Session,
    evidence_id: int,
    payload: EvidenceVerificationUpdate,
) -> Evidence | None:
    evidence = db.get(Evidence, evidence_id)

    if evidence is None:
        return None

    evidence.verification_status = payload.verification_status
    evidence.verified_by = payload.verified_by
    evidence.verification_notes = payload.verification_notes
    evidence.verified_at = datetime.now(timezone.utc)
    evidence.updated_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(evidence)

    return evidence


def delete_evidence(db: Session, evidence_id: int) -> bool:
    evidence = db.get(Evidence, evidence_id)

    if evidence is None:
        return False

    db.delete(evidence)
    db.commit()

    return True
