import random

from core.correlation import correlate

from tests.scenarios import make_63_alerts


def _group_signature(groups):
    """Stable signature of the grouping, independent of list order."""
    return sorted(
        sorted(g.services) for g in groups
    )


def test_order_independence_63_alerts():
    alerts = make_63_alerts()
    baseline = _group_signature(correlate(alerts))

    rng = random.Random(42)
    for _ in range(5):
        shuffled = list(alerts)
        rng.shuffle(shuffled)
        assert _group_signature(correlate(shuffled)) == baseline


def test_order_independence_reversed():
    alerts = make_63_alerts()
    assert _group_signature(correlate(list(reversed(alerts)))) == \
           _group_signature(correlate(alerts))


def test_order_independence_small_case():
    from datetime import datetime, timedelta, timezone
    from core.events import Event

    t0 = datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc)
    events = [
        Event(service="payments", level="ERROR",
              message="Timeout after 3021 ms for order 4512",
              time=t0),
        Event(service="payments", level="ERROR",
              message="Timeout after 5170 ms for order 4877",
              time=t0 + timedelta(seconds=10)),
        Event(service="orders", level="ERROR",
              message="Payments call failed",
              time=t0 + timedelta(seconds=15)),
    ]
    a = _group_signature(correlate(events))
    b = _group_signature(correlate(list(reversed(events))))
    assert a == b == [["orders", "payments"]]