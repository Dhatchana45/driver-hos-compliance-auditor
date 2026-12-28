
from datetime import date, datetime
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


RegistrationStatus = Literal[
    "PENDING",
    "APPROVED",
    "REJECTED",
]


class DriverRegistrationCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=30)
    password: str = Field(min_length=12, max_length=128)
    driving_license_number: str = Field(
        min_length=3,
        max_length=100,
    )
    license_expiry_date: date
    carrier_id: int | None = None
    cycle_type: Literal["60_7", "70_8"] = "70_8"
    timezone: str = "America/Chicago"

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value):
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError:
            raise ValueError("Invalid IANA timezone.")
        return value

    @field_validator("license_expiry_date")
    @classmethod
    def validate_license_expiry(cls, value):
        if value < date.today():
            raise ValueError("Driving licence has expired.")
        return value


class DriverRegistrationReview(BaseModel):
    status: Literal["APPROVED", "REJECTED"]
    rejection_reason: str | None = Field(
        default=None,
        max_length=1000,
    )

    @model_validator(mode="after")
    def validate_rejection_reason(self):
        if self.status == "REJECTED" and not self.rejection_reason:
            raise ValueError(
                "A rejection reason is required when rejecting."
            )

        if self.status == "APPROVED" and self.rejection_reason:
            raise ValueError(
                "Rejection reason must not be provided when approving."
            )

        return self


class DriverRegistrationResponse(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    phone: str
    driving_license_number: str
    license_expiry_date: date
    carrier_id: int | None
    cycle_type: str
    timezone: str
    status: RegistrationStatus
    rejection_reason: str | None
    user_id: int | None
    driver_id: int | None
    reviewed_by: int | None
    created_at: datetime
    reviewed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class DriverRegistrationListResponse(BaseModel):
    total_records: int
    page: int
    page_size: int
    total_pages: int
    returned_count: int
    has_next: bool
    has_previous: bool
    data: list[DriverRegistrationResponse]
