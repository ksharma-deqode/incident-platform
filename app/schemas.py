"""Pydantic request/response schemas for the API."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class EventIn(BaseModel):
    """Incoming event payload."""
    service: str = Field(..., min_length=1)
    level: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)
    time: datetime
    trace_id: str | None = None


class EventOut(BaseModel):
    """Stored event returned to the client."""
    id: int
    service: str
    level: str
    message: str
    time: datetime
    trace_id: str | None = None
    source: str
    fingerprint: str

    model_config = {"from_attributes": True}

class IncidentOut(BaseModel):
    """Stored incident returned to the client."""
    id: int
    title: str
    status: str
    severity: str
    first_service: str | None = None
    started_at: datetime
    ended_at: datetime | None = None

    model_config = {"from_attributes": True}

class CorrelateOut(BaseModel):
    """Result of running correlation."""
    incidents_created: int
    incidents: list[IncidentOut]

class IncidentEventOut(BaseModel):
    """One event joined to an incident, with the reason it was joined."""
    event_id: int
    service: str
    level: str
    message: str
    time: datetime
    reason: str

    model_config = {"from_attributes": True}


class IncidentDetailOut(IncidentOut):
    """Incident plus its joined events."""
    events: list[IncidentEventOut] = []

class NormalLevelOut(BaseModel):
    service: str
    metric_name: str
    hour_of_day: int
    p50: float
    p95: float
    p99: float
    mean: float
    count: int
    is_anomalous: bool | None = None
    
    model_config = {"from_attributes": True}


class DeploymentImpactOut(BaseModel):
    service: str
    version: str
    deployed_at: datetime
    before: float | None
    after: float | None
    likely_related: bool
    model_config = {"from_attributes": True}