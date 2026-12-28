
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ReviewStatus = Literal[
    "PENDING",
    "IN_REVIEW",
    "APPROVED",
    "REJECTED",
    "ACTION_REQUIRED",
    "RESOLVED",
]


class AuditReviewCreate(BaseModel):
    assigned_reviewer: str | None = Field(
        default=None,
        max_length=150,
    )

    findings: str | None = None
    reviewer_comments: str | None = None

    corrective_action_required: bool = False
    corrective_action_description: str | None = None
    corrective_action_due_at: datetime | None = None

    actor_name: str = Field(
        min_length=1,
        max_length=150,
    )

    comments: str | None = None


class AuditReviewUpdate(BaseModel):
    assigned_reviewer: str | None = Field(
        default=None,
        max_length=150,
    )

    findings: str | None = None
    reviewer_comments: str | None = None

    corrective_action_required: bool | None = None
    corrective_action_description: str | None = None
    corrective_action_due_at: datetime | None = None

    resolution_notes: str | None = None

    actor_name: str = Field(
        min_length=1,
        max_length=150,
    )

    comments: str | None = None


class AuditReviewStatusUpdate(BaseModel):
    new_status: ReviewStatus

    actor_name: str = Field(
        min_length=1,
        max_length=150,
    )

    comments: str | None = None


class AuditReviewHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    review_id: int
    action_type: str
    previous_status: str | None
    new_status: str | None
    actor_name: str
    comments: str | None
    created_at: datetime


class AuditReviewResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    audit_id: int
    assigned_reviewer: str | None
    status: ReviewStatus
    findings: str | None
    reviewer_comments: str | None
    corrective_action_required: bool
    corrective_action_description: str | None
    corrective_action_due_at: datetime | None
    resolution_notes: str | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None

    history: list[AuditReviewHistoryResponse] = Field(
        default_factory=list,
    )
