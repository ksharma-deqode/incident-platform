import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import reset_tokens
from app.db import (
    Base,
    DeploymentImpactRow,
    NormalLevelRow,
    get_db,
)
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


def _seed_normal_levels():
    db = TestingSession()
    db.add_all([
        NormalLevelRow(
            service="payments",
            metric_name="db_connections",
            hour_of_day=14,
            p50=50.0, p95=80.0, p99=95.0, mean=55.0, count=100,
        ),
        NormalLevelRow(
            service="orders",
            metric_name="latency_ms",
            hour_of_day=14,
            p50=100.0, p95=200.0, p99=250.0, mean=120.0, count=80,
        ),
    ])
    db.commit()
    db.close()


def _seed_deployment_impact():
    db = TestingSession()
    db.add_all([
        DeploymentImpactRow(
            service="payments",
            version="2.3",
            deployed_at=datetime(2026, 1, 15, 14, 2, 0, tzinfo=timezone.utc),
            before=0.01, after=0.05, likely_related=True,
        ),
        DeploymentImpactRow(
            service="search",
            version="1.9",
            deployed_at=datetime(2026, 1, 15, 14, 0, 0, tzinfo=timezone.utc),
            before=0.02, after=0.02, likely_related=False,
        ),
    ])
    db.commit()
    db.close()


def test_normal_levels_without_token_returns_401(client):
    r = client.get("/trends/normal-levels")
    assert r.status_code == 401


def test_deployment_impact_without_token_returns_401(client):
    r = client.get("/trends/deployment-impact")
    assert r.status_code == 401


def test_normal_levels_returns_all(client, auth_headers):
    _seed_normal_levels()
    r = client.get("/trends/normal-levels", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 2
    assert {row["service"] for row in body} == {"payments", "orders"}


def test_normal_levels_filter_by_service(client, auth_headers):
    _seed_normal_levels()
    r = client.get("/trends/normal-levels?service=payments", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 1
    assert body[0]["service"] == "payments"
    assert body[0]["metric_name"] == "db_connections"


def test_normal_levels_filter_by_metric(client, auth_headers):
    _seed_normal_levels()
    r = client.get("/trends/normal-levels?metric=latency_ms", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 1
    assert body[0]["service"] == "orders"


def test_deployment_impact_returns_all(client, auth_headers):
    _seed_deployment_impact()
    r = client.get("/trends/deployment-impact", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 2
    assert {row["service"] for row in body} == {"payments", "search"}


def test_deployment_impact_filter_by_service(client, auth_headers):
    _seed_deployment_impact()
    r = client.get("/trends/deployment-impact?service=payments", headers=auth_headers)
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 1
    assert body[0]["service"] == "payments"
    assert body[0]["likely_related"] is True

def test_normal_levels_with_value_flags_anomalous(client, auth_headers):
    _seed_normal_levels()
    r = client.get(
        "/trends/normal-levels?service=payments&metric=db_connections&value=95",
        headers=auth_headers,
    )
    assert r.status_code == 200
    body = r.json()
    assert len(body) == 1
    assert body[0]["is_anomalous"] is True


def test_normal_levels_without_value_returns_none(client, auth_headers):
    _seed_normal_levels()
    r = client.get("/trends/normal-levels?service=payments", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()[0]["is_anomalous"] is None