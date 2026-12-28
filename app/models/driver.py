
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Driver(Base):
    __tablename__ = "drivers"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    driver_code: Mapped[str] = mapped_column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
    )

    full_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    carrier_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    carrier_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("carriers.id"),
        nullable=True,
        index=True,
    )

    cycle_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="70_8",
    )

    timezone: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="America/Chicago",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    carrier = relationship(
        "Carrier",
        back_populates="drivers",
    )

    hos_events = relationship(
        "HOSEvent",
        back_populates="driver",
        cascade="all, delete-orphan",
    )

    audits = relationship(
        "Audit",
        back_populates="driver",
        cascade="all, delete-orphan",
    )

    audit_schedules = relationship(
        "AuditSchedule",
        back_populates="driver",
        cascade="all, delete-orphan",
    )

    locations = relationship(
    "DriverLocation",
    back_populates="driver",
    cascade="all, delete-orphan",
)
