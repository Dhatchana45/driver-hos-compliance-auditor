
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.services.coverage_assessment_service import assess_source_coverage

START = datetime(2026, 12, 1, 0, 0, tzinfo=timezone.utc)
AS_OF = START + timedelta(days=10)

def make_event(source="ELD", hours=1):
    return SimpleNamespace(
        event_time=START + timedelta(hours=hours),
        source=source,
    )

def make_coverage(
    source="ELD",
    status="VERIFIED",
    start=START,
    complete_through=AS_OF,
    verified_at=START,
):
    return SimpleNamespace(
        source=source,
        verification_status=status,
        coverage_start=start,
        complete_through=complete_through,
        verified_at=verified_at,
    )

def test_missing_coverage_returns_missing():
    result = assess_source_coverage(
        coverage_records=[],
        events=[make_event()],
        as_of=AS_OF,
    )

    assert result["coverage_status"] == "MISSING"
    assert result["coverage_verified"] is False
    assert result["history_complete"] is False

def test_declared_coverage_is_not_verified():
    result = assess_source_coverage(
        coverage_records=[
            make_coverage(
                status="DECLARED",
                verified_at=None,
            )
        ],
        events=[make_event()],
        as_of=AS_OF,
    )

    assert result["coverage_status"] == "DECLARED_ONLY"
    assert result["coverage_verified"] is False

def test_source_mismatch_is_rejected():
    result = assess_source_coverage(
        coverage_records=[make_coverage(source="ELD")],
        events=[make_event(source="API")],
        as_of=AS_OF,
    )

    assert result["coverage_status"] == "SOURCE_MISMATCH"
    assert result["coverage_verified"] is False

def test_mixed_event_sources_are_not_combined():
    result = assess_source_coverage(
        coverage_records=[make_coverage()],
        events=[
            make_event(source="ELD"),
            make_event(source="API", hours=2),
        ],
        as_of=AS_OF,
    )

    assert result["coverage_status"] == "MIXED_EVENT_SOURCES"
    assert result["coverage_verified"] is False

def test_insufficient_coverage_window_is_rejected():
    result = assess_source_coverage(
        coverage_records=[
            make_coverage(
                start=START + timedelta(hours=2),
                complete_through=AS_OF,
            )
        ],
        events=[make_event(hours=1)],
        as_of=AS_OF,
    )

    assert result["coverage_status"] == "WINDOW_INSUFFICIENT"
    assert result["coverage_verified"] is False

def test_verified_matching_coverage_window_is_accepted():
    result = assess_source_coverage(
        coverage_records=[make_coverage()],
        events=[
            make_event(hours=1),
            make_event(hours=24),
        ],
        as_of=AS_OF,
    )

    assert result["coverage_status"] == "VERIFIED_WINDOW"
    assert result["coverage_verified"] is True

    # A verified window alone does not prove rule-specific history.
    assert result["history_complete"] is False

def test_naive_as_of_datetime_is_rejected():
    try:
        assess_source_coverage(
            coverage_records=[],
            events=[],
            as_of=datetime(2026, 12, 11),
        )
    except ValueError as exc:
        assert "timezone" in str(exc)
    else:
        raise AssertionError("Expected ValueError for naive as_of.")