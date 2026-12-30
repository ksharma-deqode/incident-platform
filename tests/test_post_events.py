import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, EventRow, IncidentRow, IncidentEventRow, get_db  # noqa: F401
from app.main import app

# StaticPool makes all connections share ONE in-memory database.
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


def test_post_event_creates_row(client):
    assert "events" in Base.metadata.tables
    response = client.post("/events", json={
        "service": "payments",
        "level": "ERROR",
        "message": "Timeout after 3021 ms for order 4512",
        "time": "2026-01-15T14:07:22Z",
    })
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["service"] == "payments"
    assert body["id"] > 0
    assert body["fingerprint"] == "payments|timeout after # ms for order #"


def test_post_event_malformed_returns_422(client):
    response = client.post("/events", json={
        "service": "payments",
        "level": "ERROR",
    })
    assert response.status_code == 422