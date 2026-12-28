
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.models.audit_review import AuditReview
from app.schemas.audit_review import (
    AuditReviewCreate,
    AuditReviewUpdate,
    AuditReviewStatusUpdate,
)
from app.services.audit_review_service import (
    create_audit_review,
    get_audit_review,
    update_audit_review,
    update_audit_review_status,
)


class FakeDB:
    def __init__(self, audit_exists=True):
        self.audit_exists = audit_exists
        self.review = None
        self.history = []
        self.next_id = 1

    def get(self, model, record_id):
        if model.__name__ == "Audit":
            return (
                SimpleNamespace(id=record_id)
                if self.audit_exists
                else None
            )
        return None

    def scalars(self, statement):
        return SimpleNamespace(first=lambda: self.review)

    def add(self, obj):
        if isinstance(obj, AuditReview):
            obj.id = self.next_id
            self.next_id += 1
            self.review = obj
        else:
            obj.id = len(self.history) + 1
            self.history.append(obj)

    def flush(self):
        pass

    def commit(self):
        pass


def test_create_audit_review():
    db = FakeDB()

    payload = AuditReviewCreate(
        assigned_reviewer="Reviewer One",
        actor_name="Admin",
        comments="Review created",
    )

    review = create_audit_review(db, 1, payload)

    assert review.audit_id == 1
    assert review.status == "PENDING"
    assert review.assigned_reviewer == "Reviewer One"
    assert len(db.history) == 1
    assert db.history[0].action_type == "CREATED"


def test_create_review_for_missing_audit():
    db = FakeDB(audit_exists=False)

    payload = AuditReviewCreate(actor_name="Admin")

    with pytest.raises(ValueError, match="Audit not found"):
        create_audit_review(db, 1, payload)


def test_prevent_duplicate_review():
    db = FakeDB()

    db.review = AuditReview(
        id=1,
        audit_id=1,
        status="PENDING",
    )

    payload = AuditReviewCreate(actor_name="Admin")

    with pytest.raises(ValueError, match="already exists"):
        create_audit_review(db, 1, payload)


def test_update_audit_review():
    db = FakeDB()

    db.review = AuditReview(
        id=1,
        audit_id=1,
        status="PENDING",
        findings=None,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        corrective_action_required=False,
    )

    payload = AuditReviewUpdate(
        findings="Reviewed the available evidence.",
        actor_name="Reviewer One",
        comments="Findings updated",
    )

    review = update_audit_review(db, 1, payload)

    assert review.findings == "Reviewed the available evidence."
    assert len(db.history) == 1
    assert db.history[0].action_type == "UPDATED"


def test_valid_status_transition():
    db = FakeDB()

    db.review = AuditReview(
        id=1,
        audit_id=1,
        status="PENDING",
        corrective_action_required=False,
    )

    payload = AuditReviewStatusUpdate(
        new_status="IN_REVIEW",
        actor_name="Reviewer One",
    )

    review = update_audit_review_status(db, 1, payload)

    assert review.status == "IN_REVIEW"
    assert review.completed_at is None
    assert db.history[0].previous_status == "PENDING"
    assert db.history[0].new_status == "IN_REVIEW"


def test_invalid_status_transition():
    db = FakeDB()

    db.review = AuditReview(
        id=1,
        audit_id=1,
        status="PENDING",
        corrective_action_required=False,
    )

    payload = AuditReviewStatusUpdate(
        new_status="RESOLVED",
        actor_name="Reviewer One",
    )

    with pytest.raises(ValueError, match="Invalid review status transition"):
        update_audit_review_status(db, 1, payload)


def test_completed_status_sets_timestamp():
    db = FakeDB()

    db.review = AuditReview(
        id=1,
        audit_id=1,
        status="IN_REVIEW",
        corrective_action_required=False,
    )

    payload = AuditReviewStatusUpdate(
        new_status="APPROVED",
        actor_name="Reviewer One",
    )

    review = update_audit_review_status(db, 1, payload)

    assert review.status == "APPROVED"
    assert review.completed_at is not None


def test_missing_review_returns_none():
    db = FakeDB()

    assert get_audit_review(db, 999) is None
    assert update_audit_review(
        db,
        999,
        AuditReviewUpdate(actor_name="Reviewer"),
    ) is None


def test_missing_review_status_update_returns_none():
    db = FakeDB()

    assert update_audit_review_status(
        db,
        999,
        AuditReviewStatusUpdate(
            new_status="IN_REVIEW",
            actor_name="Reviewer",
        ),
    ) is None


def test_approval_rejected_when_corrective_action_is_unresolved():
    db = FakeDB()

    db.review = AuditReview(
        id=1,
        audit_id=1,
        status="IN_REVIEW",
        corrective_action_required=True,
        resolution_notes=None,
    )

    payload = AuditReviewStatusUpdate(
        new_status="APPROVED",
        actor_name="Reviewer One",
    )

    with pytest.raises(
        ValueError,
        match="Corrective action resolution notes are required",
    ):
        update_audit_review_status(db, 1, payload)

    assert db.review.status == "IN_REVIEW"
    assert len(db.history) == 0


def test_approval_succeeds_with_resolution_notes():
    db = FakeDB()

    db.review = AuditReview(
        id=1,
        audit_id=1,
        status="IN_REVIEW",
        corrective_action_required=True,
        resolution_notes="Historical duty records received and verified.",
    )

    payload = AuditReviewStatusUpdate(
        new_status="APPROVED",
        actor_name="Reviewer One",
    )

    review = update_audit_review_status(db, 1, payload)

    assert review.status == "APPROVED"
    assert review.completed_at is not None
    assert db.history[0].new_status == "APPROVED"


def test_resolution_requires_corrective_action_notes():
    db = FakeDB()

    db.review = AuditReview(
        id=1,
        audit_id=1,
        status="ACTION_REQUIRED",
        corrective_action_required=True,
        resolution_notes=None,
    )

    payload = AuditReviewStatusUpdate(
        new_status="RESOLVED",
        actor_name="Reviewer One",
    )

    with pytest.raises(
        ValueError,
        match="Corrective action resolution notes are required",
    ):
        update_audit_review_status(db, 1, payload)

    assert db.review.status == "ACTION_REQUIRED"
    assert len(db.history) == 0
