"""Synthetic 63-alert scenario from the handbook, page 3–4."""
from datetime import datetime, timedelta, timezone

from core.events import Event

T0 = datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc)


def make_63_alerts() -> list[Event]:
    """Build the 63-alert example.

    payments DB connection pool full → alerts from payments, orders,
    gateway, checkout, stock, users.
    """
    alerts: list[Event] = []

    # 40 payments alerts — same fingerprint ("Timeout after # ms for order #")
    for i in range(40):
        alerts.append(Event(
            service="payments",
            level="ERROR",
            message=f"Timeout after {3000 + i} ms for order {4500 + i}",
            time=T0 + timedelta(seconds=i),
        ))

    # 10 orders alerts — depend on payments
    for i in range(10):
        alerts.append(Event(
            service="orders",
            level="ERROR",
            message=f"Payments call failed, request {i:010x}",
            time=T0 + timedelta(seconds=40 + i),
        ))

    # 5 gateway alerts — depend on orders
    for i in range(5):
        alerts.append(Event(
            service="gateway",
            level="ERROR",
            message=f"Upstream orders failed, req {i}",
            time=T0 + timedelta(seconds=50 + i),
        ))

    # 3 checkout alerts — depend on orders
    for i in range(3):
        alerts.append(Event(
            service="checkout",
            level="ERROR",
            message=f"Checkout failed, order {i}",
            time=T0 + timedelta(seconds=55 + i),
        ))

    # 3 stock alerts — depend on payments? No — stock depends on database.
    # Stock is not in the dependency chain to payments. Keep these as
    # separate so the test proves they do NOT join.
    for i in range(3):
        alerts.append(Event(
            service="stock",
            level="WARN",
            message=f"Stock lookup slow, sku {i}",
            time=T0 + timedelta(seconds=58 + i),
        ))

    # 2 users alerts — depend on database
    for i in range(2):
        alerts.append(Event(
            service="users",
            level="WARN",
            message=f"User lookup slow, id {i}",
            time=T0 + timedelta(seconds=60 + i),
        ))

    assert len(alerts) == 63
    return alerts