
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.audit import Audit
from app.models.audit_review import AuditReview, AuditReviewHistory
from app.schemas.audit_review import (
    AuditReviewCreate,
    AuditReviewUpdate,
    AuditReviewStatusUpdate,
)


ALLOWED_TRANSITIONS = {
    "PENDING": {
        "IN_REVIEW",
        "APPROVED",
        "REJECTED",
        "ACTION_REQUIRED",
    },
    "IN_REVIEW": {
        "APPROVED",
        "REJECTED",
        "ACTION_REQUIRED",
    },
    "ACTION_REQUIRED": {
        "IN_REVIEW",
        "RESOLVED",
    },
    "REJECTED": {
        "IN_REVIEW",
    },
    "APPROVED": set(),
    "RESOLVED": set(),
}

COMPLETED_STATUSES = {
    "APPROVED",
    "REJECTED",
    "RESOLVED",
}


def get_audit_review(
    db: Session,
    audit_id: int,
) -> AuditReview | None:
    statement = (
        select(AuditReview)
        .options(selectinload(AuditReview.history))
        .where(AuditReview.audit_id == audit_id)
    )

    return db.scalars(statement).first()


def create_audit_review(
    db: Session,
    audit_id: int,
    payload: AuditReviewCreate,
) -> AuditReview:
    audit = db.get(Audit, audit_id)

    if audit is None:
        raise ValueError("Audit not found.")

    existing_review = get_audit_review(db, audit_id)

    if existing_review is not None:
        raise ValueError("A review already exists for this audit.")

    review = AuditReview(
        audit_id=audit_id,
        assigned_reviewer=payload.assigned_reviewer,
        status="PENDING",
        findings=payload.findings,
        reviewer_comments=payload.reviewer_comments,
        corrective_action_required=payload.corrective_action_required,
        corrective_action_description=(
            payload.corrective_action_description
        ),
        corrective_action_due_at=payload.corrective_action_due_at,
    )

    db.add(review)
    db.flush()

    history = AuditReviewHistory(
        review_id=review.id,
        action_type="CREATED",
        previous_status=None,
        new_status="PENDING",
        actor_name=payload.actor_name.strip(),
        comments=payload.comments,
    )

    db.add(history)
    db.commit()

    return get_audit_review(db, audit_id)


def update_audit_review(
    db: Session,
    audit_id: int,
    payload: AuditReviewUpdate,
) -> AuditReview | None:
    review = get_audit_review(db, audit_id)

    if review is None:
        return None

    update_data = payload.model_dump(
        exclude_unset=True,
        exclude={"actor_name", "comments"},
    )

    for field, value in update_data.items():
        setattr(review, field, value)

    history = AuditReviewHistory(
        review_id=review.id,
        action_type="UPDATED",
        previous_status=review.status,
        new_status=review.status,
        actor_name=payload.actor_name.strip(),
        comments=payload.comments,
    )

    db.add(history)
    db.commit()

    return get_audit_review(db, audit_id)


def update_audit_review_status(
    db: Session,
    audit_id: int,
    payload: AuditReviewStatusUpdate,
) -> AuditReview | None:
    review = get_audit_review(db, audit_id)

    if review is None:
        return None

    previous_status = review.status
    new_status = payload.new_status

    allowed = ALLOWED_TRANSITIONS.get(previous_status, set())

    if new_status not in allowed:
        raise ValueError(
            f"Invalid review status transition: "
            f"{previous_status} -> {new_status}."
        )

    if (
        new_status in {"APPROVED", "RESOLVED"}
        and review.corrective_action_required
        and not (review.resolution_notes or "").strip()
    ):
        raise ValueError(
            "Corrective action resolution notes are required "
            "before approval or resolution."
        )

    review.status = new_status

    if new_status in COMPLETED_STATUSES:
        review.completed_at = datetime.now(timezone.utc)
    else:
        review.completed_at = None

    history = AuditReviewHistory(
        review_id=review.id,
        action_type="STATUS_CHANGED",
        previous_status=previous_status,
        new_status=new_status,
        actor_name=payload.actor_name.strip(),
        comments=payload.comments,
    )

    db.add(history)
    db.commit()

    return get_audit_review(db, audit_id)
