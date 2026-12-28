
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Audit(Base):
    __tablename__ = "audits"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    driver_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("drivers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    audit_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    audit_ended_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    overall_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    total_rules_evaluated: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    total_violations: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    coverage_status: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        default="NOT_ASSESSED",
    )

    coverage_verified: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    history_complete: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    warnings: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    driver = relationship(
        "Driver",
        back_populates="audits",
    )

    violations = relationship(
        "Violation",
        back_populates="audit",
        cascade="all, delete-orphan",
    )

    rule_evaluations = relationship(
        "AuditRuleEvaluation",
        back_populates="audit",
        cascade="all, delete-orphan",
    )

    review = relationship(
        "AuditReview",
        back_populates="audit",
        uselist=False,
        cascade="all, delete-orphan",
    )

    evidence = relationship(
        "Evidence",
        back_populates="audit",
        cascade="all, delete-orphan",
    )

    schedule_executions = relationship(
    "AuditScheduleExecution",
    back_populates="audit",
)
