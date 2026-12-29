"""Time cleaning: convert every timestamp to UTC and flag wrong clocks."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

# Clocks more than this far off from received_time are flagged.
MAX_CLOCK_SKEW = timedelta(minutes=3)


def to_utc(dt: datetime) -> datetime:
    """Return a timezone-aware UTC datetime.

    Naive datetimes are assumed to be UTC.
    """
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def is_clock_wrong(event_time: datetime, received_time: datetime) -> bool:
    """True if the event clock is more than MAX_CLOCK_SKEW from received_time.

    A clock can be wrong in either direction (too early or too late).
    """
    event_utc = to_utc(event_time)
    received_utc = to_utc(received_time)
    return abs(received_utc - event_utc) > MAX_CLOCK_SKEW


def clean_event_time(
    event_time: datetime,
    received_time: datetime | None = None,
) -> tuple[datetime, bool]:
    """Return (utc_event_time, clock_looks_wrong).

    If received_time is None, the clock is assumed correct.
    """
    event_utc = to_utc(event_time)
    if received_time is None:
        return event_utc, False
    return event_utc, is_clock_wrong(event_time, received_time)