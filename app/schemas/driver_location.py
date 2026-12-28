from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DriverLocationCreate(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy_meters: float | None = Field(default=None, ge=0)
    speed_kmh: float | None = Field(default=None, ge=0)
    heading: float | None = Field(default=None, ge=0, lt=360)
    network_type: str | None = Field(default=None, max_length=20)
    recorded_at: datetime


class DriverLocationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    driver_id: int
    latitude: float
    longitude: float
    accuracy_meters: float | None
    speed_kmh: float | None
    heading: float | None
    network_type: str | None
    recorded_at: datetime
    received_at: datetime


class DriverLocationListResponse(BaseModel):
    total: int
    items: list[DriverLocationResponse]