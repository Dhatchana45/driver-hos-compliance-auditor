
from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class GPSDeviceTelemetryCreate(BaseModel):
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)

    accuracy_meters: float | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
    )

    speed_kmh: float | None = Field(
        default=None,
        ge=0,
        allow_inf_nan=False,
    )

    heading: float | None = Field(
        default=None,
        ge=0,
        lt=360,
        allow_inf_nan=False,
    )

    network_type: str | None = Field(
        default=None,
        max_length=20,
    )

    recorded_at: datetime

    @field_validator("recorded_at")
    @classmethod
    def require_timezone(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "recorded_at must include a timezone."
            )
        return value

    @field_validator("network_type")
    @classmethod
    def strip_network_type(cls, value):
        if value is None:
            return value

        value = value.strip()

        if not value:
            return None

        return value


class GPSDeviceTelemetryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    gps_device_id: int
    latitude: float
    longitude: float
    accuracy_meters: float | None
    speed_kmh: float | None
    heading: float | None
    network_type: str | None
    recorded_at: datetime
    received_at: datetime
