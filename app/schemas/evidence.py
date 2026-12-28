
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


EvidenceType = Literal[
    "ELD_LOG",
    "DRIVER_STATEMENT",
    "DISPATCH_RECORD",
    "FUEL_RECEIPT",
    "INSPECTION_REPORT",
    "SUPPORTING_DOCUMENT",
    "OTHER",
]

VerificationStatus = Literal[
    "PENDING",
    "VERIFIED",
    "REJECTED",
    "PARTIALLY_VERIFIED",
]


class EvidenceCreate(BaseModel):
    audit_id: int = Field(gt=0)
    evidence_type: EvidenceType
    evidence_name: str = Field(min_length=2, max_length=200)
    source: str | None = Field(default=None, max_length=150)
    reference_number: str | None = Field(default=None, max_length=150)
    file_path: str | None = Field(default=None, max_length=500)
    description: str | None = None

    @field_validator("evidence_name", "source", "reference_number", "file_path")
    @classmethod
    def strip_optional_strings(cls, value):
        if value is None:
            return value
        value = value.strip()
        return value or None


class EvidenceUpdate(BaseModel):
    evidence_type: EvidenceType | None = None
    evidence_name: str | None = Field(default=None, min_length=2, max_length=200)
    source: str | None = Field(default=None, max_length=150)
    reference_number: str | None = Field(default=None, max_length=150)
    file_path: str | None = Field(default=None, max_length=500)
    description: str | None = None

    @field_validator(
        "evidence_type",
        "evidence_name",
        "source",
        "reference_number",
        "file_path",
    )
    @classmethod
    def validate_optional_values(cls, value):
        if isinstance(value, str):
            value = value.strip()
            if not value:
                raise ValueError("Field cannot be empty.")
        return value


class EvidenceVerificationUpdate(BaseModel):
    verification_status: Literal[
        "VERIFIED",
        "REJECTED",
        "PARTIALLY_VERIFIED",
    ]
    verified_by: str = Field(min_length=2, max_length=150)
    verification_notes: str | None = None

    @field_validator("verified_by")
    @classmethod
    def strip_verified_by(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Verifier name cannot be empty.")
        return value


class EvidenceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    audit_id: int
    evidence_type: str
    evidence_name: str
    source: str | None
    reference_number: str | None
    file_path: str | None
    description: str | None
    verification_status: str
    verified_by: str | None
    verification_notes: str | None
    verified_at: datetime | None
    created_at: datetime
    updated_at: datetime


class EvidenceListResponse(BaseModel):
    total_records: int
    page: int
    page_size: int
    total_pages: int
    returned_count: int
    has_next: bool
    has_previous: bool
    data: list[EvidenceResponse]
