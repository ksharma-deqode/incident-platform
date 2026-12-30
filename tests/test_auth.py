import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import reset_tokens
from app.db import Base, get_db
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


def test_login_returns_token(client):
    r = client.post("/auth/login", json={"username": "admin", "password": "admin123"})
    assert r.status_code == 200
    assert r.json()["token"]
    assert r.json()["token_type"] == "bearer"


def test_login_wrong_password_returns_401(client):
    r = client.post("/auth/login", json={"username": "admin", "password": "wrong"})
    assert r.status_code == 401


def test_incidents_without_token_returns_401(client):
    r = client.get("/incidents")
    assert r.status_code == 401


def test_incidents_with_valid_token_returns_200(client):
    token = client.post("/auth/login", json={"username": "admin", "password": "admin123"}).json()["token"]
    r = client.get("/incidents", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json() == []