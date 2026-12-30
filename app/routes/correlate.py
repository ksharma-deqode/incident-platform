"""POST /incidents/correlate — run correlation on stored events."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import EventRow, IncidentEventRow, IncidentRow, get_db
from app.schemas import CorrelateOut, IncidentOut
from core.correlation import correlate, find_first_failing_service
from core.events import Event
from core.severity import severity_rank
from core.time_cleaner import to_utc

router = APIRouter(prefix="/incidents", tags=["incidents"])


def _row_to_event(row: EventRow) -> Event:
    return Event(
        service=row.service,
        level=row.level,
        message=row.message,
        time=row.event_time,
        trace_id=row.trace_id,
        source=row.source,
    )


@router.post("/correlate", response_model=CorrelateOut)
def run_correlation(db: Session = Depends(get_db)) -> CorrelateOut:
    # Load all events not yet linked to an incident
    linked_event_ids = {
        r.event_id for r in db.query(IncidentEventRow.event_id).all()
    }
    rows = db.query(EventRow).all()
    unlinked = [r for r in rows if r.id not in linked_event_ids]

    if not unlinked:
        return CorrelateOut(incidents_created=0, incidents=[])

    events = [_row_to_event(r) for r in unlinked]
    groups = correlate(events)

    created: list[IncidentOut] = []

    for group in groups:
        services = group.services
        first = find_first_failing_service(services)
        severity = max(
            (e.level for e in group.events),
            key=lambda lv: severity_rank(lv),
        )
        started_at = to_utc(group.first_event_time)

        inc = IncidentRow(
            title=f"{first or 'unknown'} incident ({len(group.events)} events)",
            status="open",
            severity=severity,
            first_service=first,
            started_at=started_at,
        )
        db.add(inc)
        db.flush()  # get inc.id

        for ev in group.events:
            row = next(
                r for r in unlinked
                if r.service == ev.service
                and r.message == ev.message
                and to_utc(r.event_time) == to_utc(ev.time)
            )
            db.add(IncidentEventRow(
                incident_id=inc.id,
                event_id=row.id,
                reason="correlated",
            ))

        created.append(IncidentOut.model_validate(inc))

    db.commit()

    return CorrelateOut(incidents_created=len(created), incidents=created)