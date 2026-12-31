"""GET /trends — normal levels and deployment impact."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import DeploymentImpactRow, NormalLevelRow, get_db
from app.schemas import DeploymentImpactOut, NormalLevelOut
from core.trends import is_anomalous   

router = APIRouter(prefix="/trends", tags=["trends"])



@router.get("/normal-levels", response_model=list[NormalLevelOut])
def list_normal_levels(
    service: str | None = Query(default=None),
    metric: str | None = Query(default=None),
    value: float | None = Query(default=None),   
    db: Session = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> list[NormalLevelOut]:
    q = db.query(NormalLevelRow)
    if service:
        q = q.filter(NormalLevelRow.service == service)
    if metric:
        q = q.filter(NormalLevelRow.metric_name == metric)

    rows = q.all()
    out = []
    for r in rows:
        item = NormalLevelOut.model_validate(r)
        if value is not None:
            item.is_anomalous = is_anomalous(value, r.p95)
        out.append(item)
    return out


@router.get("/deployment-impact", response_model=list[DeploymentImpactOut])
def list_deployment_impact(
    service: str | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> list[DeploymentImpactOut]:
    q = db.query(DeploymentImpactRow)
    if service:
        q = q.filter(DeploymentImpactRow.service == service)
    return [DeploymentImpactOut.model_validate(r) for r in q.all()]