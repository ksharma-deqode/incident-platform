"""GET /incidents — list correlated incidents."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.auth import get_current_user

from app.db import IncidentRow, get_db
from app.schemas import IncidentOut

router = APIRouter(prefix="/incidents", tags=["incidents"])


@router.get("", response_model=list[IncidentOut])
def list_incidents(
    status: str | None = Query(default=None, description="Filter by status"),
    db: Session = Depends(get_db),
    _user: str = Depends(get_current_user),   # ← add this

) -> list[IncidentOut]:
    query = db.query(IncidentRow)
    if status:
        query = query.filter(IncidentRow.status == status)
    rows = query.order_by(IncidentRow.started_at.desc()).all()
    return [IncidentOut.model_validate(r) for r in rows]