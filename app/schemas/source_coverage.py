
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SourceCoverageCreate(BaseModel):
    source: str = Field(min_length=2, max_length=100)
    coverage_start: datetime
    complete_through: datetime
    verification_method: str = Field(min_length=2, max_length=50)
    evidence_reference: str | None = Field(default=None, max_length=255)
    notes: str | None = None

    @model_validator(mode="after")
    def validate_coverage(self):
        for field_name in ("coverage_start", "complete_through"):
            value = getattr(self, field_name)

            if value.tzinfo is None or value.utcoffset() is None:
                raise ValueError(
                    f"{field_name} must include timezone information."
                )

        if self.coverage_start > self.complete_through:
            raise ValueError(
                "coverage_start cannot be later than complete_through."
            )

        return self


class SourceCoverageResponse(BaseModel):
    id: int
    driver_id: int
    source: str
    coverage_start: datetime
    complete_through: datetime
    verified_at: datetime | None
    verification_status: str
    verification_method: str
    evidence_reference: str | None
    notes: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SourceCoverageListResponse(BaseModel):
    driver_id: int
    driver_code: str
    total_records: int
    coverage_records: list[SourceCoverageResponse] = Field(
        default_factory=list
    )
