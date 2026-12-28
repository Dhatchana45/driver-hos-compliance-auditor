from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class SourceCoverage(Base):
    __tablename__ = "source_coverage"

    __table_args__ = (
        CheckConstraint(
            "coverage_start <= complete_through",
            name="ck_source_coverage_valid_period",
        ),
        CheckConstraint(
            "verification_status IN ('DECLARED', 'VERIFIED', 'REJECTED')",
            name="ck_source_coverage_verification_status",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    driver_id: Mapped[int] = mapped_column(
        ForeignKey("drivers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    source: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    coverage_start: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    complete_through: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    verified_at: Mapped[datetime | None] = mapped_column(
    DateTime(timezone=True),
    nullable=True,
)

    verification_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="DECLARED",
    )

    verification_method: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    evidence_reference: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )