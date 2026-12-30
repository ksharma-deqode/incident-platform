import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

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
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = _override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def _post_event(client, service, level, message, time):
    return client.post("/events", json={
        "service": service,
        "level": level,
        "message": message,
        "time": time,
    })


def test_correlate_creates_one_incident(client):
    _post_event(client, "payments", "ERROR", "Timeout after 3021 ms for order 4512", "2026-01-15T14:07:22Z")
    _post_event(client, "payments", "ERROR", "Timeout after 5170 ms for order 4877", "2026-01-15T14:07:32Z")
    _post_event(client, "orders", "ERROR", "Payments call failed, request 9f8e7d6c5b", "2026-01-15T14:07:37Z")

    response = client.post("/incidents/correlate")
    assert response.status_code == 200
    body = response.json()
    assert body["incidents_created"] == 1
    assert len(body["incidents"]) == 1
    assert body["incidents"][0]["first_service"] == "payments"


def test_correlate_is_idempotent(client):
    _post_event(client, "payments", "ERROR", "Timeout after 3021 ms for order 4512", "2026-01-15T14:07:22Z")
    _post_event(client, "payments", "ERROR", "Timeout after 5170 ms for order 4877", "2026-01-15T14:07:32Z")

    r1 = client.post("/incidents/correlate")
    assert r1.json()["incidents_created"] == 1

    r2 = client.post("/incidents/correlate")
    assert r2.json()["incidents_created"] == 0

    # Still only one incident in the DB
    db = TestingSession()
    assert db.query(IncidentRow).count() == 1
    db.close()


def test_correlate_empty_returns_zero(client):
    response = client.post("/incidents/correlate")
    assert response.status_code == 200
    assert response.json() == {"incidents_created": 0, "incidents": []}