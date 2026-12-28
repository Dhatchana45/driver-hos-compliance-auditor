from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class HOSEvent(Base):
    __tablename__ = "hos_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    driver_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("drivers.id", ondelete="CASCADE"),
        nullable=False
    )

    event_id: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    event_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    source: Mapped[str] = mapped_column(
        String(50), nullable=False, default="API"
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    driver = relationship("Driver", back_populates="hos_events")

    __table_args__ = (
        UniqueConstraint(
            "driver_id",
            "event_id",
            name="uq_driver_event_id"
        ),
        Index(
            "ix_hos_events_driver_event_time",
            "driver_id",
            "event_time"
        ),
    )
