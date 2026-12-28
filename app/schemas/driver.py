
from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


class DriverCreate(BaseModel):
    driver_code: str = Field(min_length=2, max_length=50)
    full_name: str = Field(min_length=2, max_length=150)
    carrier_name: str = Field(min_length=2, max_length=150)
    cycle_type: Literal["60_7", "70_8"] = "70_8"
    timezone: str = "America/Chicago"


class DriverUpdate(BaseModel):
    driver_code: str | None = Field(
        default=None,
        min_length=2,
        max_length=50,
    )
    full_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )
    carrier_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )
    cycle_type: Literal["60_7", "70_8"] | None = None
    timezone: str | None = None

    @model_validator(mode="before")
    @classmethod
    def reject_explicit_nulls(cls, values):
        if isinstance(values, dict):
            null_fields = [
                field for field, value in values.items()
                if value is None
            ]

            if null_fields:
                raise ValueError(
                    f"Fields cannot be null: {', '.join(null_fields)}."
                )

        return values


class DriverResponse(BaseModel):
    id: int
    driver_code: str
    full_name: str
    carrier_name: str
    cycle_type: str
    timezone: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
