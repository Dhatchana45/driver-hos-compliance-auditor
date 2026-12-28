
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class CarrierCreate(BaseModel):
    carrier_code: str = Field(min_length=2, max_length=50)
    carrier_name: str = Field(min_length=2, max_length=150)
    contact_person: str | None = Field(default=None, max_length=150)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=500)

    @field_validator(
        "carrier_code",
        "carrier_name",
        "contact_person",
        "phone",
        "address",
    )
    @classmethod
    def strip_text(cls, value):
        if value is None:
            return value

        value = value.strip()

        if not value:
            raise ValueError("Value cannot be blank.")

        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.lower() if value else value


class CarrierUpdate(BaseModel):
    carrier_name: str | None = Field(default=None, min_length=2, max_length=150)
    contact_person: str | None = Field(default=None, max_length=150)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=500)

    @field_validator(
        "carrier_name",
        "contact_person",
        "phone",
        "address",
    )
    @classmethod
    def strip_text(cls, value):
        if value is None:
            return value

        value = value.strip()

        if not value:
            raise ValueError("Value cannot be blank.")

        return value

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.lower() if value else value


class CarrierStatusUpdate(BaseModel):
    is_active: bool


class CarrierResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    carrier_code: str
    carrier_name: str
    contact_person: str | None
    email: str | None
    phone: str | None
    address: str | None
    is_active: bool
    created_at: datetime


class CarrierListResponse(BaseModel):
    total_records: int
    page: int
    page_size: int
    total_pages: int
    returned_count: int
    has_next: bool
    has_previous: bool
    data: list[CarrierResponse]
