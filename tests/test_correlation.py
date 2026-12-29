from datetime import datetime, timedelta, timezone

from core.correlation import correlate
from core.events import Event


def _ev(service, message, time, trace_id=None):
    return Event(
        service=service,
        level="ERROR",
        message=message,
        time=time,
        trace_id=trace_id,
    )


T0 = datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc)


def test_same_fingerprint_joins():
    events = [
        _ev("payments", "Timeout after 3021 ms for order 4512", T0),
        _ev("payments", "Timeout after 5170 ms for order 4877", T0 + timedelta(seconds=10)),
        _ev("payments", "Timeout after 3300 ms for order 5012", T0 + timedelta(seconds=20)),
    ]
    groups = correlate(events)
    assert len(groups) == 1
    assert len(groups[0].events) == 3
    assert any("same fingerprint" in r for r in groups[0].reasons)


def test_same_trace_id_joins():
    events = [
        _ev("payments", "DB connection refused", T0, trace_id="abc123"),
        _ev("orders", "Payments call failed", T0 + timedelta(seconds=5), trace_id="abc123"),
    ]
    groups = correlate(events)
    assert len(groups) == 1
    assert any("same trace_id" in r for r in groups[0].reasons)


def test_same_service_within_window_joins():
    events = [
        _ev("payments", "error A", T0),
        _ev("payments", "error B", T0 + timedelta(minutes=2)),
    ]
    groups = correlate(events)
    assert len(groups) == 1
    assert any("same service within" in r for r in groups[0].reasons)


def test_same_service_outside_window_does_not_join():
    events = [
        _ev("payments", "error A", T0),
        _ev("payments", "error B", T0 + timedelta(minutes=10)),
    ]
    groups = correlate(events)
    assert len(groups) == 2


def test_dependency_joins():
    events = [
        _ev("payments", "DB connection refused", T0),
        _ev("orders", "Payments call failed", T0 + timedelta(seconds=30)),
    ]
    groups = correlate(events)
    assert len(groups) == 1
    assert any("dependency" in r for r in groups[0].reasons)


def test_unrelated_services_do_not_join():
    events = [
        _ev("payments", "DB connection refused", T0),
        _ev("search", "index slow", T0 + timedelta(seconds=30)),
    ]
    groups = correlate(events)
    assert len(groups) == 2


def test_order_independence():
    events = [
        _ev("payments", "Timeout after 3021 ms for order 4512", T0),
        _ev("payments", "Timeout after 5170 ms for order 4877", T0 + timedelta(seconds=10)),
        _ev("orders", "Payments call failed", T0 + timedelta(seconds=15)),
    ]
    g1 = correlate(events)
    g2 = correlate(list(reversed(events)))
    assert len(g1) == len(g2) == 1
    assert {e.service for e in g1[0].events} == {e.service for e in g2[0].events}

from core.correlation import find_first_failing_service


def test_first_failing_service_payments():
    # payments unhealthy, orders unhealthy (depends on payments)
    assert find_first_failing_service({"payments", "orders"}) == "payments"


def test_first_failing_service_ignores_dependents():
    # gateway depends on orders, orders depends on payments
    # all unhealthy → first failing is payments
    assert find_first_failing_service({"gateway", "orders", "payments"}) == "payments"


def test_first_failing_service_single():
    assert find_first_failing_service({"payments"}) == "payments"


def test_first_failing_service_database_first():
    # everything unhealthy → database has no dependencies → it's first
    assert find_first_failing_service(
        {"database", "payments", "orders", "gateway"}
    ) == "database"


def test_first_failing_service_none_when_no_candidate():
    # If every unhealthy service depends on another unhealthy service,
    # there is no clean "first" — return None.
    # (In practice the dependency map is a DAG, so this shouldn't happen,
    # but the function must handle it.)
    assert find_first_failing_service(set()) is None