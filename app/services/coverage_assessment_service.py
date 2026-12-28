
from datetime import datetime, timezone

from app.models.hos_event import HOSEvent
from app.models.source_coverage import SourceCoverage


def _normalize_source(source: str) -> str:
    return source.strip().casefold()


def _require_aware(value: datetime, field_name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(
            f"{field_name} must include timezone information."
        )


def assess_source_coverage(
    coverage_records: list[SourceCoverage],
    events: list[HOSEvent],
    as_of: datetime,
) -> dict:
    """
    Assess whether a verified source coverage window supports an audit.

    This function does not independently authenticate evidence.
    It trusts VERIFIED status only as a result of a future controlled
    verification workflow.

    Rule-specific historical completeness is deliberately not established
    by this function.
    """

    _require_aware(as_of, "as_of")
    as_of_utc = as_of.astimezone(timezone.utc)

    eligible_events = []

    for event in events:
        _require_aware(event.event_time, "event_time")

        event_time = event.event_time.astimezone(timezone.utc)

        if event_time <= as_of_utc:
            eligible_events.append(event)

    if not coverage_records:
        return {
            "coverage_status": "MISSING",
            "coverage_verified": False,
            "history_complete": False,
            "declared_records": 0,
            "verified_records": 0,
            "matched_source": None,
            "reason": "No source coverage records exist for this driver.",
        }

    declared_records = [
        record
        for record in coverage_records
        if record.verification_status == "DECLARED"
    ]

    verified_records = [
        record
        for record in coverage_records
        if record.verification_status == "VERIFIED"
        and record.verified_at is not None
    ]

    if not verified_records:
        return {
            "coverage_status": "DECLARED_ONLY",
            "coverage_verified": False,
            "history_complete": False,
            "declared_records": len(declared_records),
            "verified_records": 0,
            "matched_source": None,
            "reason": (
                "Coverage has been declared, but no coverage record "
                "has completed verification."
            ),
        }

    if not eligible_events:
        return {
            "coverage_status": "INDETERMINATE",
            "coverage_verified": False,
            "history_complete": False,
            "declared_records": len(declared_records),
            "verified_records": len(verified_records),
            "matched_source": None,
            "reason": "No HOS events are available at or before the audit endpoint.",
        }

    event_sources = {
        _normalize_source(event.source)
        for event in eligible_events
    }

    if len(event_sources) != 1:
        return {
            "coverage_status": "MIXED_EVENT_SOURCES",
            "coverage_verified": False,
            "history_complete": False,
            "declared_records": len(declared_records),
            "verified_records": len(verified_records),
            "matched_source": None,
            "reason": (
                "Events contain multiple sources. They cannot be "
                "combined into one verified coverage timeline."
            ),
        }

    event_source = next(iter(event_sources))

    matching_records = [
        record
        for record in verified_records
        if _normalize_source(record.source) == event_source
    ]

    if not matching_records:
        return {
            "coverage_status": "SOURCE_MISMATCH",
            "coverage_verified": False,
            "history_complete": False,
            "declared_records": len(declared_records),
            "verified_records": len(verified_records),
            "matched_source": None,
            "reason": (
                "No verified coverage record matches the HOS event source."
            ),
        }

    earliest_event = min(
        event.event_time.astimezone(timezone.utc)
        for event in eligible_events
    )

    covering_records = []

    for record in matching_records:
        _require_aware(record.coverage_start, "coverage_start")
        _require_aware(record.complete_through, "complete_through")
        _require_aware(record.verified_at, "verified_at")

        coverage_start = record.coverage_start.astimezone(timezone.utc)
        complete_through = record.complete_through.astimezone(timezone.utc)

        if (
            coverage_start <= earliest_event
            and complete_through >= as_of_utc
        ):
            covering_records.append(record)

    if not covering_records:
        return {
            "coverage_status": "WINDOW_INSUFFICIENT",
            "coverage_verified": False,
            "history_complete": False,
            "declared_records": len(declared_records),
            "verified_records": len(verified_records),
            "matched_source": event_source,
            "reason": (
                "No single verified coverage record spans the earliest "
                "eligible event through the audit endpoint."
            ),
        }

    return {
        "coverage_status": "VERIFIED_WINDOW",
        "coverage_verified": True,
        "history_complete": False,
        "declared_records": len(declared_records),
        "verified_records": len(verified_records),
        "matched_source": event_source,
        "reason": (
            "A verified coverage record matches the event source and "
            "covers the available event window. Rule-specific historical "
            "lookback and reset requirements are not yet established."
        ),
    }
