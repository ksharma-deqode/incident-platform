"""GET /incidents — list correlated incidents and incident detail."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import EventRow, IncidentEventRow, IncidentRow, get_db
from app.schemas import IncidentDetailOut, IncidentEventOut, IncidentOut

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentOut])
def list_incidents(
    status: str | None = Query(default=None, description="Filter by status"),
    db: Session = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> list[IncidentOut]:
    query = db.query(IncidentRow)
    if status:
        query = query.filter(IncidentRow.status == status)
    rows = query.order_by(IncidentRow.started_at.desc()).all()
    return [IncidentOut.model_validate(r) for r in rows]


@router.get("/{incident_id}", response_model=IncidentDetailOut)
def get_incident(
    incident_id: int,
    db: Session = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> IncidentDetailOut:
    inc = db.query(IncidentRow).filter(IncidentRow.id == incident_id).first()
    if inc is None:
        raise HTTPException(status_code=404, detail="Incident not found")

    links = (
        db.query(IncidentEventRow, EventRow)
        .join(EventRow, IncidentEventRow.event_id == EventRow.id)
        .filter(IncidentEventRow.incident_id == incident_id)
        .all()
    )

    events = [
        IncidentEventOut(
            event_id=ev.id,
            service=ev.service,
            level=ev.level,
            message=ev.message,
            time=ev.event_time,
            reason=link.reason,
        )
        for link, ev in links
    ]

    base = IncidentOut.model_validate(inc).model_dump()
    return IncidentDetailOut(**base, events=events)