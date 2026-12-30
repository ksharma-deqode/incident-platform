"""POST /events — receive and store alerts."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import EventRow, get_db
from app.schemas import EventIn, EventOut
from core.events import Event
from core.fingerprint import fingerprint
from core.time_cleaner import to_utc

router = APIRouter(prefix="/events", tags=["events"])


@router.post("", response_model=EventOut, status_code=201)
def create_event(payload: EventIn, db: Session = Depends(get_db)) -> EventOut:
    # Validate through the Stage 1 Event model (ensures UTC time, etc.)
    try:
        event = Event(
            service=payload.service,
            level=payload.level,
            message=payload.message,
            time=payload.time,
            trace_id=payload.trace_id,
        )
    except Exception as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    fp = fingerprint(event.service, event.message)
    row = EventRow(
        source=event.source,
        service=event.service,
        level=event.level,
        message=event.message,
        event_time=to_utc(event.time),
        trace_id=event.trace_id,
        fingerprint=fp,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    return EventOut(
        id=row.id,
        service=row.service,
        level=row.level,
        message=row.message,
        time=row.event_time,
        trace_id=row.trace_id,
        source=row.source,
        fingerprint=row.fingerprint,
    )