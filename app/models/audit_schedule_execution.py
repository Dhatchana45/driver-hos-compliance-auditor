from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class AuditScheduleExecution(Base):
    __tablename__ = "audit_schedule_executions"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    schedule_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("audit_schedules.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    audit_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("audits.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    attempt_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="RUNNING",
        index=True,
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    scheduled_for: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    nullable=False,
    index=True,
)

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    schedule = relationship(
        "AuditSchedule",
        back_populates="executions",
    )

    audit = relationship("Audit")
