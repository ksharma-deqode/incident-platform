import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import reset_tokens
from app.db import Base, IncidentRow, get_db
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
def _reset_tokens():
    reset_tokens()
    yield
    reset_tokens()


@pytest.fixture
def auth_headers(client):
    r = client.post("/auth/login", json={"username": "admin", "password": "admin123"})
    token = r.json()["token"]
    return {"Authorization": f"Bearer {token}"}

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


def _seed_incidents():
    db = TestingSession()
    t0 = datetime(2026, 1, 15, 14, 7, 22, tzinfo=timezone.utc)
    db.add_all([
        IncidentRow(
            title="payments incident",
            status="open",
            severity="error",
            first_service="payments",
            started_at=t0,
        ),
        IncidentRow(
            title="search incident",
            status="recovered",
            severity="warning",
            first_service="search",
            started_at=t0,
        ),
    ])
    db.commit()
    db.close()


def test_list_incidents_empty(client,auth_headers):
    response = client.get("/incidents", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == []


def test_list_incidents_returns_all(client,auth_headers):
    _seed_incidents()
    response = client.get("/incidents", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 2
    assert {i["first_service"] for i in body} == {"payments", "search"}


def test_list_incidents_filter_by_status(client,auth_headers):
    _seed_incidents()
    response = client.get("/incidents?status=open",headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["status"] == "open"
    assert body[0]["first_service"] == "payments"