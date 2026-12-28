
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class GPSDeviceCreate(BaseModel):
    device_name: str = Field(min_length=2, max_length=150)
    device_identifier: str = Field(min_length=5, max_length=50)
    manufacturer: str | None = Field(default=None, max_length=100)
    model: str | None = Field(default=None, max_length=100)
    vehicle_number: str = Field(min_length=1, max_length=50)

    @field_validator(
        "device_name",
        "device_identifier",
        "manufacturer",
        "model",
        "vehicle_number",
    )
    @classmethod
    def strip_text(cls, value):
        if value is None:
            return value

        value = value.strip()

        if not value:
            raise ValueError("Value cannot be blank.")

        return value

    @field_validator("device_identifier")
    @classmethod
    def normalize_identifier(cls, value):
        return value.upper()


class GPSDeviceUpdate(BaseModel):
    device_name: str | None = Field(default=None, min_length=2, max_length=150)
    device_identifier: str | None = Field(default=None, min_length=5, max_length=50)
    manufacturer: str | None = Field(default=None, max_length=100)
    model: str | None = Field(default=None, max_length=100)
    vehicle_number: str | None = Field(default=None, min_length=1, max_length=50)

    @field_validator(
        "device_name",
        "device_identifier",
        "manufacturer",
        "model",
        "vehicle_number",
    )
    @classmethod
    def strip_text(cls, value):
        if value is None:
            return value

        value = value.strip()

        if not value:
            raise ValueError("Value cannot be blank.")

        return value

    @field_validator("device_identifier")
    @classmethod
    def normalize_identifier(cls, value):
        return value.upper() if value else value


class GPSDeviceStatusUpdate(BaseModel):
    is_active: bool


class GPSDeviceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_name: str
    device_identifier: str
    manufacturer: str | None
    model: str | None
    vehicle_number: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class GPSDeviceProvisionResponse(GPSDeviceResponse):
    device_token: str


class GPSDeviceListResponse(BaseModel):
    total_records: int
    page: int
    page_size: int
    total_pages: int
    returned_count: int
    has_next: bool
    has_previous: bool
    data: list[GPSDeviceResponse]
