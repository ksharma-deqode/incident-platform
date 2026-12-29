from datetime import datetime, timedelta, timezone

from core.time_cleaner import clean_event_time, is_clock_wrong, to_utc


def test_to_utc_from_naive():
    dt = datetime(2026, 1, 15, 14, 7, 22)
    result = to_utc(dt)
    assert result.tzinfo == timezone.utc
    assert result == datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc)


def test_to_utc_from_offset():
    dt = datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone(timedelta(hours=5, minutes=30)))
    result = to_utc(dt)
    assert result == datetime(2026, 1, 15, 8, 37, 22, tzinfo=timezone.utc)


def test_clock_correct_within_skew():
    event = datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc)
    received = event + timedelta(minutes=2)
    assert is_clock_wrong(event, received) is False


def test_clock_wrong_too_early():
    event = datetime(2026, 1, 15, 14, 0, 0, tzinfo=timezone.utc)
    received = datetime(2026, 1, 15, 14, 10, 0, tzinfo=timezone.utc)
    assert is_clock_wrong(event, received) is True


def test_clock_wrong_too_late():
    event = datetime(2026, 1, 15, 14, 10, 0, tzinfo=timezone.utc)
    received = datetime(2026, 1, 15, 14, 0, 0, tzinfo=timezone.utc)
    assert is_clock_wrong(event, received) is True


def test_clean_event_time_without_received():
    event = datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc)
    utc, wrong = clean_event_time(event)
    assert utc == event
    assert wrong is False


def test_clean_event_time_flags_wrong_clock():
    event = datetime(2026, 1, 15, 14, 0, 0, tzinfo=timezone.utc)
    received = datetime(2026, 1, 15, 14, 10, 0, tzinfo=timezone.utc)
    utc, wrong = clean_event_time(event, received)
    assert utc == event
    assert wrong is True