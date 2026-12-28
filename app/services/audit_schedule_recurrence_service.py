import calendar
from datetime import datetime, timezone


def calculate_next_due_at(
    current_due_at: datetime,
    frequency: str,
) -> datetime:
    if current_due_at.tzinfo is None or current_due_at.utcoffset() is None:
        raise ValueError("current_due_at must include timezone information.")

    current_due_at = current_due_at.astimezone(timezone.utc)

    if frequency == "DAILY":
        from datetime import timedelta
        return current_due_at + timedelta(days=1)

    if frequency == "WEEKLY":
        from datetime import timedelta
        return current_due_at + timedelta(days=7)

    if frequency == "MONTHLY":
        year = current_due_at.year
        month = current_due_at.month + 1

        if month > 12:
            year += 1
            month = 1

        last_day = calendar.monthrange(year, month)[1]
        day = min(current_due_at.day, last_day)

        return current_due_at.replace(
            year=year,
            month=month,
            day=day,
        )

    raise ValueError(f"Unsupported schedule frequency: {frequency}")
