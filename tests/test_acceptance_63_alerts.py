from core.correlation import correlate, find_first_failing_service

from tests.scenarios import make_63_alerts


def test_63_alerts_become_one_incident():
    alerts = make_63_alerts()
    groups = correlate(alerts)

    # All 63 alerts should join into ONE incident.
    assert len(groups) == 1, f"expected 1 incident, got {len(groups)}"

    group = groups[0]
    assert group.services == {
        "payments", "orders", "gateway", "checkout", "stock", "users"
    }
    assert find_first_failing_service(group.services) == "payments"


def test_63_alerts_first_service_is_payments():
    alerts = make_63_alerts()
    groups = correlate(alerts)
    assert len(groups) == 1
    assert find_first_failing_service(groups[0].services) == "payments"