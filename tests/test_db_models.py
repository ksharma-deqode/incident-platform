from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import Base, EventRow, IncidentEventRow, IncidentRow


def _fresh_session():
    """Use an in-memory SQLite DB so tests don't touch incident.db."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def test_create_and_read_event():
    session = _fresh_session()
    ev = EventRow(
        service="payments",
        level="ERROR",
        message="Timeout after 3021 ms for order 4512",
        event_time=datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc),
        trace_id=None,
        fingerprint="payments|timeout after # ms for order #",
    )
    session.add(ev)
    session.commit()
    assert ev.id is not None

    fetched = session.query(EventRow).first()
    assert fetched.service == "payments"
    assert fetched.fingerprint.startswith("payments|")


def test_create_incident_with_join():
    session = _fresh_session()
    ev = EventRow(
        service="payments",
        level="ERROR",
        message="x",
        event_time=datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc),
        fingerprint="payments|x",
    )
    inc = IncidentRow(
        title="payments incident",
        status="open",
        severity="error",
        first_service="payments",
        started_at=datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc),
    )
    session.add_all([ev, inc])
    session.commit()

    link = IncidentEventRow(
        incident_id=inc.id,
        event_id=ev.id,
        reason="same fingerprint: payments|x",
    )
    session.add(link)
    session.commit()

    assert session.query(IncidentEventRow).count() == 1