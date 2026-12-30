import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import reset_tokens
from app.db import Base, EventRow, IncidentEventRow, IncidentRow, get_db
from app.main import app

engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def _setup_db():
    Base.metadata.create_all(bind=engine)
    reset_tokens()
    yield
    Base.metadata.drop_all(bind=engine)
    reset_tokens()


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = _override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers(client):
    r = client.post(
        "/auth/login",
        json={"username": "admin", "password": "admin123"},
    )
    return {"Authorization": f"Bearer {r.json()['token']}"}


def _seed_incident_with_events():
    db = TestingSession()
    t0 = datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc)

    ev1 = EventRow(
        service="payments", level="ERROR",
        message="Timeout after 3021 ms for order 4512",
        event_time=t0,
        fingerprint="payments|timeout after # ms for order #",
    )
    ev2 = EventRow(
        service="orders", level="ERROR",
        message="Payments call failed",
        event_time=t0,
        fingerprint="orders|payments call failed",
    )
    inc = IncidentRow(
        title="payments incident", status="open", severity="error",
        first_service="payments", started_at=t0,
    )
    db.add_all([ev1, ev2, inc])
    db.commit()

    db.add_all([
        IncidentEventRow(incident_id=inc.id, event_id=ev1.id,
                         reason="same fingerprint: payments|timeout after # ms for order #"),
        IncidentEventRow(incident_id=inc.id, event_id=ev2.id,
                         reason="dependency: orders <-> payments"),
    ])
    db.commit()
    inc_id = inc.id
    db.close()
    return inc_id


def test_get_incident_detail(client, auth_headers):
    inc_id = _seed_incident_with_events()
    response = client.get(f"/incidents/{inc_id}", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == inc_id
    assert body["first_service"] == "payments"
    assert len(body["events"]) == 2
    assert {e["service"] for e in body["events"]} == {"payments", "orders"}
    assert any("same fingerprint" in e["reason"] for e in body["events"])
    assert any("dependency" in e["reason"] for e in body["events"])


def test_get_incident_not_found_returns_404(client, auth_headers):
    response = client.get("/incidents/9999", headers=auth_headers)
    assert response.status_code == 404